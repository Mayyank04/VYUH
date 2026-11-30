"""Secure storage abstraction with AES-256-GCM authenticated encryption at rest."""

import base64
import os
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
    """Raised when the requested storage artifact does not exist on disk."""


class EvidenceStorageManager:
    """Manages encrypted at-rest storage for evidence artifacts."""

    def __init__(self, base_dir: str | None = None, encryption_key: str | None = None):
        self.base_dir = Path(base_dir or settings.EVIDENCE_STORAGE_PATH).resolve()
        self._raw_key = self._resolve_key(encryption_key or settings.EVIDENCE_ENCRYPTION_KEY)
        self.base_dir.mkdir(parents=True, exist_ok=True)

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
            # If hex or raw string of 32 bytes
            raw_bytes = configured_key.strip().encode("utf-8")
            if len(raw_bytes) == 32:
                return raw_bytes

        # Derive deterministically using PBKDF2-HMAC-SHA256 from application SECRET_KEY
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=_VAULT_KDF_SALT,
            iterations=100_000,
        )
        return kdf.derive(settings.SECRET_KEY.encode("utf-8"))

    def _get_safe_path(self, relative_path: str) -> Path:
        """Resolves relative storage path and guarantees it resides strictly within base_dir."""
        # Clean relative path
        cleaned = os.path.normpath(relative_path).lstrip("/\\")
        resolved = (self.base_dir / cleaned).resolve()
        if not str(resolved).startswith(str(self.base_dir)):
            raise EvidenceStorageError("Path traversal detected in evidence storage path")
        return resolved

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
            raise EvidenceDecryptionError("Decryption failed: authentication tag mismatch or corrupted data") from e

    def save_evidence(self, raw_bytes: bytes, evidence_reference: str) -> str:
        """Encrypts and atomically writes evidence bytes to a private partitioned path.

        Returns safe relative path for database reference.
        """
        encrypted = self.encrypt_bytes(raw_bytes)

        # Partition by first 4 characters of reference to avoid single-directory file limits
        partition = evidence_reference.replace("-", "").lower()[:4]
        partition_dir = self.base_dir / partition
        partition_dir.mkdir(parents=True, exist_ok=True)

        target_file = partition_dir / f"{evidence_reference}.enc"
        temp_file = partition_dir / f".{evidence_reference}.tmp"

        try:
            with open(temp_file, "wb") as f:
                f.write(encrypted)
            # Restrict permissions: read/write owner only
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
        """Reads and decrypts stored evidence bytes.

        Returns raw original bytes.
        """
        safe_path = self._get_safe_path(relative_path)
        if not safe_path.is_file():
            raise EvidenceNotFoundError(f"Evidence file not found on disk: {relative_path}")

        with open(safe_path, "rb") as f:
            encrypted_data = f.read()

        return self.decrypt_bytes(encrypted_data)

    def file_exists(self, relative_path: str) -> bool:
        """Checks if the stored encrypted artifact exists on disk."""
        try:
            safe_path = self._get_safe_path(relative_path)
            return safe_path.is_file()
        except EvidenceStorageError:
            return False

    def delete_evidence(self, relative_path: str) -> bool:
        """Removes the encrypted evidence file from disk."""
        safe_path = self._get_safe_path(relative_path)
        if safe_path.is_file():
            safe_path.unlink()
            return True
        return False


# Singleton storage instance
evidence_storage = EvidenceStorageManager()
