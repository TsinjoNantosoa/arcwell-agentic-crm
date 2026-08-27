import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt

try:
    from argon2 import PasswordHasher
    from argon2.exceptions import VerifyMismatchError
except ImportError:  # Local Windows policy fallback; Linux/Docker uses Argon2id.
    PasswordHasher = None  # type: ignore[assignment,misc]
    VerifyMismatchError = ValueError  # type: ignore[misc,assignment]

from app.core.config import get_settings

hasher = PasswordHasher() if PasswordHasher is not None else None


def hash_password(password: str) -> str:
    if hasher is not None:
        return hasher.hash(password)
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return f"scrypt${salt.hex()}${digest.hex()}"


def verify_password(password: str, password_hash: str) -> bool:
    if password_hash.startswith("scrypt$"):
        _, salt_hex, digest_hex = password_hash.split("$", 2)
        candidate = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt_hex), n=2**14, r=8, p=1)
        return secrets.compare_digest(candidate.hex(), digest_hex)
    if hasher is None:
        return False
    try:
        return hasher.verify(password_hash, password)
    except VerifyMismatchError:
        return False


def create_access_token(user_id: str, organization_id: str, role: str) -> tuple[str, int]:
    settings = get_settings()
    expires = timedelta(minutes=settings.access_token_minutes)
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": user_id,
        "org": organization_id,
        "role": role,
        "type": "access",
        "iat": now,
        "exp": now + expires,
        "jti": secrets.token_urlsafe(16),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm), int(expires.total_seconds())


def decode_access_token(token: str) -> dict[str, Any]:
    settings = get_settings()
    payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    if payload.get("type") != "access":
        raise jwt.InvalidTokenError("Invalid token type")
    return payload


def generate_refresh_token() -> tuple[str, str]:
    raw = secrets.token_urlsafe(48)
    return raw, fingerprint_token(raw)


def fingerprint_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()
