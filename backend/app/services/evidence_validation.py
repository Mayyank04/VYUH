"""Forensic evidence validation, magic byte verification, and opaque reference generator."""

import hashlib
import os
import re
import secrets
from dataclasses import dataclass
from typing import Any

from app.core.config import settings
from app.models.enums import EvidenceCategory


class EvidenceValidationError(Exception):
    """Raised when an evidence file fails security or format validation."""


@dataclass(frozen=True)
class ValidatedEvidenceFile:
    """Encapsulates validated evidence file attributes ready for cryptographic preservation."""

    original_filename: str
    sanitized_filename: str
    file_extension: str
    detected_mime_type: str
    file_size_bytes: int
    sha256_hash: str
    raw_bytes: bytes


# Allowed extensions mapped to expected MIME types and magic byte signatures
ALLOWED_FORMATS: dict[str, dict[str, Any]] = {
    ".png": {
        "mime": "image/png",
        "category": EvidenceCategory.SCREENSHOT,
        "magic": [b"\x89PNG\r\n\x1a\n"],
    },
    ".jpg": {
        "mime": "image/jpeg",
        "category": EvidenceCategory.SCREENSHOT,
        "magic": [b"\xff\xd8\xff"],
    },
    ".jpeg": {
        "mime": "image/jpeg",
        "category": EvidenceCategory.SCREENSHOT,
        "magic": [b"\xff\xd8\xff"],
    },
    ".webp": {
        "mime": "image/webp",
        "category": EvidenceCategory.SCREENSHOT,
        "custom_check": lambda b: len(b) >= 12 and b[:4] == b"RIFF" and b[8:12] == b"WEBP",
    },
    ".pdf": {
        "mime": "application/pdf",
        "category": EvidenceCategory.DOCUMENT,
        "magic": [b"%PDF-"],
    },
    ".txt": {
        "mime": "text/plain",
        "category": EvidenceCategory.DOCUMENT,
        "text_check": True,
    },
    ".csv": {
        "mime": "text/csv",
        "category": EvidenceCategory.DOCUMENT,
        "text_check": True,
    },
    ".eml": {
        "mime": "message/rfc822",
        "category": EvidenceCategory.EMAIL,
        "eml_check": True,
    },
}

# Explicitly blocked extensions (executables, scripts, HTML, archives, SVG)
DANGEROUS_EXTENSIONS: set[str] = {
    ".exe", ".bat", ".cmd", ".com", ".msi", ".dll", ".so", ".dylib", ".bin",
    ".sh", ".bash", ".ps1", ".vbs", ".js", ".mjs", ".ts", ".py", ".php",
    ".phtml", ".pl", ".rb", ".cgi", ".jar", ".war", ".apk", ".elf",
    ".html", ".htm", ".xhtml", ".shtml", ".svg", ".xml",
    ".zip", ".tar", ".gz", ".bz2", ".xz", ".7z", ".rar",
}

# Known dangerous magic byte signatures
DANGEROUS_MAGIC_PREFIXES: list[bytes] = [
    b"MZ",                     # DOS / Windows PE executable
    b"\x7fELF",                 # Linux ELF executable
    b"\xfe\xed\xfa\xce",         # Mach-O 32-bit
    b"\xfe\xed\xfa\xcf",         # Mach-O 64-bit
    b"\xce\xfa\xed\xfe",         # Mach-O reverse
    b"\xcf\xfa\xed\xfe",         # Mach-O reverse 64-bit
    b"\xca\xfe\xba\xbe",         # Java class or Mach-O fat binary
    b"PK\x03\x04",              # ZIP archive / APK / JAR / Office XML
    b"Rar!\x1a\x07",            # RAR archive
    b"\x1f\x8b\x08",            # GZIP compressed
    b"7z\xbc\xaf\x27\x1c",      # 7-Zip archive
    b"BZh",                     # Bzip2 archive
    b"<!DOCTYPE html",          # HTML
    b"<html",                   # HTML tag
    b"<?xml",                   # XML / SVG
    b"<svg",                    # SVG image (stored XSS vector)
]


class EvidenceValidator:
    """Performs deep multi-layer validation of uploaded forensic evidence files."""

    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """Sanitizes user-supplied filename, stripping dangerous path separators and control chars."""
        if not filename or not filename.strip():
            return "unnamed_evidence"

        # Extract only base filename without path
        base = os.path.basename(filename.strip().replace("\\", "/"))

        # Remove control characters, null bytes, and non-printable unicode
        cleaned = re.sub(r"[\x00-\x1f\x7f-\x9f]", "", base)

        # Replace dangerous characters with underscores
        cleaned = re.sub(r'[<>:"/\\|?*]', "_", cleaned)

        # Strip leading/trailing dots or spaces to prevent hidden files or extension bypass
        cleaned = cleaned.strip(". ")

        if not cleaned:
            return "unnamed_evidence"

        # Truncate to maximum 200 characters while preserving extension
        if len(cleaned) > 200:
            name, ext = os.path.splitext(cleaned)
            cleaned = name[: 200 - len(ext)] + ext

        return cleaned

    @classmethod
    def validate_file(
        cls,
        raw_bytes: bytes,
        filename: str,
        declared_mime: str | None = None,
    ) -> ValidatedEvidenceFile:
        """Validates file bytes, extension, magic signatures, and size.

        Returns ValidatedEvidenceFile on success or raises EvidenceValidationError.
        """
        # 1. Non-empty check
        if not raw_bytes or len(raw_bytes) == 0:
            raise EvidenceValidationError("Evidence file cannot be empty (0 bytes received).")

        # 2. File size ceiling
        file_size = len(raw_bytes)
        if file_size > settings.EVIDENCE_MAX_FILE_SIZE_BYTES:
            max_mb = settings.EVIDENCE_MAX_FILE_SIZE_BYTES / (1024 * 1024)
            raise EvidenceValidationError(
                f"File size ({file_size / (1024 * 1024):.2f} MB) exceeds maximum permitted limit ({max_mb:.0f} MB)."
            )

        # 3. Filename & Extension inspection
        sanitized_name = cls.sanitize_filename(filename)
        _, ext = os.path.splitext(sanitized_name.lower())

        if not ext:
            raise EvidenceValidationError("File must have a valid file extension.")

        # Check explicit dangerous blocklist
        if ext in DANGEROUS_EXTENSIONS:
            raise EvidenceValidationError(
                f"File extension '{ext}' is explicitly prohibited for security and malware safety."
            )

        # Check allowed formats
        if ext not in ALLOWED_FORMATS:
            allowed_list = ", ".join(sorted(ALLOWED_FORMATS.keys()))
            raise EvidenceValidationError(
                f"File extension '{ext}' is not supported. Supported evidence formats: {allowed_list}"
            )

        # 4. Check for prohibited dangerous binary headers (ELF, Mach-O, MZ, ZIP, SVG)
        header_sample = raw_bytes[:1024].lstrip()
        for dangerous_magic in DANGEROUS_MAGIC_PREFIXES:
            if header_sample.startswith(dangerous_magic):
                raise EvidenceValidationError(
                    "File content signature matches a prohibited executable, archive, or active script format."
                )

        format_spec = ALLOWED_FORMATS[ext]
        detected_mime = format_spec["mime"]

        # 5. Magic Byte / Content Signature Verification
        if "magic" in format_spec:
            matched = any(raw_bytes.startswith(magic) for magic in format_spec["magic"])
            if not matched:
                raise EvidenceValidationError(
                    f"File content does not match the claimed format '{ext}' (magic byte mismatch)."
                )

        elif "custom_check" in format_spec:
            if not format_spec["custom_check"](raw_bytes):
                raise EvidenceValidationError(
                    f"WebP file header structure is invalid or corrupted for extension '{ext}'."
                )

        elif format_spec.get("text_check"):
            cls._validate_text_content(raw_bytes, ext)

        elif format_spec.get("eml_check"):
            cls._validate_eml_content(raw_bytes)

        # 6. Calculate cryptographic SHA-256 fingerprint over exact raw bytes
        sha256_hash = hashlib.sha256(raw_bytes).hexdigest()

        return ValidatedEvidenceFile(
            original_filename=filename[:255],
            sanitized_filename=sanitized_name,
            file_extension=ext,
            detected_mime_type=detected_mime,
            file_size_bytes=file_size,
            sha256_hash=sha256_hash,
            raw_bytes=raw_bytes,
        )

    @staticmethod
    def _validate_text_content(raw_bytes: bytes, ext: str) -> None:
        """Validates that text or CSV evidence is valid UTF-8 and contains no binary or script payloads."""
        try:
            decoded = raw_bytes.decode("utf-8")
        except UnicodeDecodeError as e:
            raise EvidenceValidationError(f"File with extension '{ext}' is not valid UTF-8 encoded text.") from e

        # Check for null bytes or excessive non-printable control characters
        if "\x00" in decoded:
            raise EvidenceValidationError("Text file contains null bytes (binary content masquerading as text).")

        # Scan for HTML script tags or active markup that could trigger stored XSS if rendered
        lower_sample = decoded[:2048].lower()
        if "<script" in lower_sample or "<iframe" in lower_sample or "javascript:" in lower_sample:
            raise EvidenceValidationError("Text evidence cannot contain embedded HTML script or iframe tags.")

    @staticmethod
    def _validate_eml_content(raw_bytes: bytes) -> None:
        """Validates that .eml file conforms to basic RFC 822/2822 email message format."""
        try:
            # EML files start with email headers (e.g., From:, Received:, Subject:, Date:, Message-ID:)
            decoded = raw_bytes[:4096].decode("utf-8", errors="ignore")
        except Exception as e:
            raise EvidenceValidationError("EML email evidence file could not be parsed as text headers.") from e

        # Verify presence of standard RFC 822 email header lines
        header_patterns = [r"^from:", r"^to:", r"^subject:", r"^date:", r"^received:", r"^message-id:"]
        lines = [line.strip().lower() for line in decoded.splitlines()[:50]]
        has_email_header = any(
            any(re.match(pat, line) for pat in header_patterns) for line in lines
        )

        if not has_email_header:
            raise EvidenceValidationError(
                "Uploaded .eml file does not exhibit RFC 822/2822 email headers (e.g. From, Subject, Date)."
            )


class EvidenceReferenceGenerator:
    """Generates collision-resistant, human-friendly evidence reference IDs: EV-YYYY-XXXXXX."""

    _ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"  # Excludes 0, 1, O, I for clarity

    @classmethod
    def generate_reference(cls, year: int | None = None) -> str:
        """Generates a reference code in the format EV-2026-X8K9M2."""
        if year is None:
            from datetime import UTC, datetime
            year = datetime.now(UTC).year

        suffix = "".join(secrets.choice(cls._ALPHABET) for _ in range(6))
        return f"EV-{year}-{suffix}"
