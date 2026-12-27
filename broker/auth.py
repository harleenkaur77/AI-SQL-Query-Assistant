import secrets
import hashlib

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, InvalidHashError


password_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    """Securely hash a user's password."""
    return password_hasher.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    """Verify a password against its stored hash."""

    try:
        return password_hasher.verify(hashed_password, password)

    except (VerifyMismatchError, InvalidHashError):
        return False


def generate_session_token() -> str:
    """Generate a secure random session token."""
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """Hash a session token before storing it."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()