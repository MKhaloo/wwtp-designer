import hashlib
import hmac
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


def verify_password(plain: str, hashed: str) -> bool:
    return hmac.compare_digest(_hash(plain), hashed)


def create_access_token(subject: str, role: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    return jwt.encode(
        {"sub": subject, "role": role, "exp": expire},
        settings.secret_key,
        algorithm=ALGORITHM,
    )


def decode_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, settings.secret_key, algorithms=[ALGORITHM])
    except JWTError:
        return None
