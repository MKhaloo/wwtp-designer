import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt

from app.core.config import settings

ALGORITHM = "HS256"


def _hash(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


# Stub users for v0.1 (replace with DB users later)
STUB_USERS = {
    "engineer": {
        "username": "engineer",
        "full_name": "مهندس فرایند",
        "role": "engineer",
        "hashed_password": _hash("engineer"),
    },
    "admin": {
        "username": "admin",
        "full_name": "مدیر سامانه",
        "role": "admin",
        "hashed_password": _hash("admin"),
    },
}


def hash_password(password: str) -> str:
    """Hash a password with a per-user salt and PBKDF2-HMAC-SHA256."""
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), 310_000
    ).hex()
    return f"pbkdf2_sha256$310000${salt}${digest}"


def verify_password(plain: str, hashed: str) -> bool:
    if hashed.startswith("pbkdf2_sha256$"):
        try:
            algorithm, iterations, salt, expected = hashed.split("$", 3)
            if algorithm != "pbkdf2_sha256":
                return False
            digest = hashlib.pbkdf2_hmac(
                "sha256",
                plain.encode("utf-8"),
                bytes.fromhex(salt),
                int(iterations),
            ).hex()
            return hmac.compare_digest(digest, expected)
        except (ValueError, TypeError):
            return False
    # Legacy SHA-256 hashes are retained only for local development stubs.
    return hmac.compare_digest(_hash(plain), hashed)


def create_access_token(subject: str, role: str, token_version: int = 0) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    return jwt.encode(
        {"sub": subject, "role": role, "ver": token_version, "exp": expire},
        settings.secret_key,
        algorithm=ALGORITHM,
    )


def decode_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, settings.secret_key, algorithms=[ALGORITHM])
    except JWTError:
        return None
