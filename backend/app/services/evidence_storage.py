"""Secure storage abstraction with AES-256-GCM authenticated encryption at rest.

Supports both local partitioned filesystem storage (development/tests) and
S3-compatible durable object storage (production deployments without ephemeral disk).
"""

import base64
import os
import posixpath
from pathlib import Path

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

from app.core.config import settings

# Salt for PBKDF2 key derivation when explicit key is not configured in environment
_VAULT_KDF_SALT = b"vyuh_vault_storage_kdf_salt_v1_fixed"


class EvidenceStorageError(Exception):
    """Base exception for evidence storage operations."""


class EvidenceDecryptionError(EvidenceStorageError):
    """Raised when ciphertext authentication or decryption fails."""


class EvidenceNotFoundError(EvidenceStorageError):
    """Raised when the requested storage artifact does not exist."""


class EvidenceStorageManager:
    """Manages encrypted at-rest storage for evidence artifacts."""

    def __init__(
        self,
        base_dir: str | None = None,
        encryption_key: str | None = None,
        backend: str | None = None,
    ):
        self.backend = (backend or settings.EVIDENCE_STORAGE_BACKEND).strip().lower()
        self.base_dir = Path(base_dir or settings.EVIDENCE_STORAGE_PATH).resolve()
        self._raw_key = self._resolve_key(encryption_key or settings.EVIDENCE_ENCRYPTION_KEY)
        if self.backend == "local":
            self.base_dir.mkdir(parents=True, exist_ok=True)
        elif self.backend != "s3":
            raise EvidenceStorageError(f"Unsupported evidence storage backend: {self.backend}")

    def _resolve_key(self, configured_key: str) -> bytes:
        """Resolves or derives a 32-byte (256-bit) AES key.

        Never logs keys or secrets.
        """
        if configured_key and configured_key.strip():
            try:
                decoded = base64.b64decode(configured_key.strip())
                if len(decoded) == 32:
                    return decoded
            except Exception:
                pass
            raw_bytes = configured_key.strip().encode("utf-8")
            if len(raw_bytes) == 32:
                return raw_bytes

        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=_VAULT_KDF_SALT,
            iterations=100_000,
        )
        return kdf.derive(settings.SECRET_KEY.encode("utf-8"))

    def _get_safe_path(self, relative_path: str) -> Path:
        """Resolves relative storage path and guarantees it resides strictly within base_dir."""
        cleaned = os.path.normpath(relative_path).lstrip("/\\")
        resolved = (self.base_dir / cleaned).resolve()
        if not resolved.is_relative_to(self.base_dir):
            raise EvidenceStorageError("Path traversal detected in evidence storage path")
        return resolved

    def _get_safe_s3_key(self, relative_path: str) -> str:
        """Validates relative key for S3-compatible object storage against traversal."""
        cleaned = posixpath.normpath(relative_path.replace("\\", "/")).lstrip("/")
        if cleaned.startswith("..") or "/../" in f"/{cleaned}" or cleaned == ".":
            raise EvidenceStorageError("Path traversal detected in evidence object key")
        prefix = settings.EVIDENCE_S3_PREFIX.strip("/")
        return f"{prefix}/{cleaned}" if prefix else cleaned

    def _s3_client(self):
        """Constructs an S3 client lazily for durable object storage."""
        try:
            import boto3
        except ImportError as exc:
            raise EvidenceStorageError(
                "boto3 is required when EVIDENCE_STORAGE_BACKEND=s3"
            ) from exc

        kwargs: dict[str, object] = {"region_name": settings.EVIDENCE_S3_REGION}
        if settings.EVIDENCE_S3_ENDPOINT_URL.strip():
            kwargs["endpoint_url"] = settings.EVIDENCE_S3_ENDPOINT_URL.strip()
        if settings.EVIDENCE_S3_ACCESS_KEY_ID.strip():
            kwargs["aws_access_key_id"] = settings.EVIDENCE_S3_ACCESS_KEY_ID.strip()
            kwargs["aws_secret_access_key"] = settings.EVIDENCE_S3_SECRET_ACCESS_KEY.strip()
        return boto3.client("s3", **kwargs)

    def encrypt_bytes(self, plaintext: bytes) -> bytes:
        """Encrypts raw evidence bytes using authenticated AES-256-GCM.

        Returns 12-byte random nonce + ciphertext with appended 16-byte authentication tag.
        """
        nonce = os.urandom(12)
        aesgcm = AESGCM(self._raw_key)
        ciphertext = aesgcm.encrypt(nonce, plaintext, None)
        return nonce + ciphertext

    def decrypt_bytes(self, encrypted_data: bytes) -> bytes:
        """Decrypts and authenticates AES-256-GCM encrypted evidence data.

        Raises EvidenceDecryptionError if data is corrupted or tampered with.
        """
        if len(encrypted_data) < 28:
            raise EvidenceDecryptionError("Encrypted payload is too short to be valid AES-GCM data")

        nonce = encrypted_data[:12]
        ciphertext = encrypted_data[12:]
        aesgcm = AESGCM(self._raw_key)
        try:
            return aesgcm.decrypt(nonce, ciphertext, None)
        except Exception as e:
            raise EvidenceDecryptionError(
                "Decryption failed: authentication tag mismatch or corrupted data"
            ) from e

    def save_evidence(self, raw_bytes: bytes, evidence_reference: str) -> str:
        """Encrypts and persists evidence bytes to configured storage backend.

        Returns safe relative path/key for database reference.
        """
        encrypted = self.encrypt_bytes(raw_bytes)
        partition = evidence_reference.replace("-", "").lower()[:4]
        relative_key = f"{partition}/{evidence_reference}.enc"

        if self.backend == "s3":
            s3_key = self._get_safe_s3_key(relative_key)
            try:
                client = self._s3_client()
                client.put_object(
                    Bucket=settings.EVIDENCE_S3_BUCKET,
                    Key=s3_key,
                    Body=encrypted,
                    ContentType="application/octet-stream",
                )
            except EvidenceStorageError:
                raise
            except Exception as exc:
                raise EvidenceStorageError("Failed to persist encrypted evidence to object storage") from exc
            return relative_key

        partition_dir = self.base_dir / partition
        partition_dir.mkdir(parents=True, exist_ok=True)
        target_file = partition_dir / f"{evidence_reference}.enc"
        temp_file = partition_dir / f".{evidence_reference}.tmp"

        try:
            with open(temp_file, "wb") as f:
                f.write(encrypted)
            os.chmod(temp_file, 0o600)
            os.replace(temp_file, target_file)
        finally:
            if temp_file.exists():
                try:
                    temp_file.unlink()
                except OSError:
                    pass

        return str(target_file.relative_to(self.base_dir))

    def read_evidence(self, relative_path: str) -> bytes:
        """Reads and decrypts stored evidence bytes. Returns raw original bytes."""
        if self.backend == "s3":
            s3_key = self._get_safe_s3_key(relative_path)
            try:
                client = self._s3_client()
                obj = client.get_object(Bucket=settings.EVIDENCE_S3_BUCKET, Key=s3_key)
                encrypted_data = obj["Body"].read()
            except Exception as exc:
                raise EvidenceNotFoundError(
                    f"Evidence object not found in storage: {relative_path}"
                ) from exc
            return self.decrypt_bytes(encrypted_data)

        safe_path = self._get_safe_path(relative_path)
        if not safe_path.is_file():
            raise EvidenceNotFoundError(f"Evidence file not found on disk: {relative_path}")

        with open(safe_path, "rb") as f:
            encrypted_data = f.read()

        return self.decrypt_bytes(encrypted_data)

    def file_exists(self, relative_path: str) -> bool:
        """Checks if the stored encrypted artifact exists in the configured backend."""
        if self.backend == "s3":
            try:
                s3_key = self._get_safe_s3_key(relative_path)
                client = self._s3_client()
                client.head_object(Bucket=settings.EVIDENCE_S3_BUCKET, Key=s3_key)
                return True
            except Exception:
                return False

        try:
            safe_path = self._get_safe_path(relative_path)
            return safe_path.is_file()
        except EvidenceStorageError:
            return False

    def delete_evidence(self, relative_path: str) -> bool:
        """Removes the encrypted evidence artifact from storage."""
        if self.backend == "s3":
            try:
                s3_key = self._get_safe_s3_key(relative_path)
                client = self._s3_client()
                client.delete_object(Bucket=settings.EVIDENCE_S3_BUCKET, Key=s3_key)
                return True
            except Exception:
                return False

        safe_path = self._get_safe_path(relative_path)
        if safe_path.is_file():
            safe_path.unlink()
            return True
        return False


# Singleton storage instance
evidence_storage = EvidenceStorageManager()
