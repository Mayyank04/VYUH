"""Cryptographic and password security services for VYUH."""

import hashlib
import secrets

from argon2 import PasswordHasher, Type
from argon2.exceptions import VerifyMismatchError
from email_validator import EmailNotValidError, validate_email

from app.core.config import settings

# Initialize Argon2id hasher with configured security parameters
ph = PasswordHasher(
    time_cost=settings.ARGON2_TIME_COST,
    memory_cost=settings.ARGON2_MEMORY_COST,
    parallelism=settings.ARGON2_PARALLELISM,
    type=Type.ID,
)


def hash_password(password: str) -> str:
    """Hashes a plaintext password using Argon2id with unique salt."""
    return ph.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifies a plaintext password against an Argon2id hash in constant time."""
    try:
        return ph.verify(hashed_password, plain_password)
    except (VerifyMismatchError, Exception):
        return False


def validate_password_strength(password: str) -> tuple[bool, str | None]:
    """Validates that a password satisfies length and safety requirements without arbitrary complexity rules."""
    if len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if len(password) > 128:
        return False, "Password exceeds maximum permitted length (128 characters)."
    return True, None


def normalize_email_address(email: str) -> str:
    """Validates and normalizes an email address according to RFC standards."""
    try:
        validated = validate_email(email.strip(), check_deliverability=False)
        return validated.normalized.lower()
    except EmailNotValidError as exc:
        raise ValueError(f"Invalid email address format: {exc}") from exc


def generate_session_token() -> str:
    """Generates a cryptographically secure, high-entropy 256-bit URL-safe session token."""
    return secrets.token_urlsafe(32)


def hash_session_token(token: str) -> str:
    """Computes a SHA-256 hash of the raw session token for database persistence."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def generate_csrf_token() -> str:
    """Generates a cryptographically secure anti-CSRF token."""
    return secrets.token_urlsafe(32)
