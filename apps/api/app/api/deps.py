from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import STUB_USERS, decode_token
from app.models import User

security = HTTPBearer(auto_error=False)


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    db: Session = Depends(get_db),
) -> dict:
    if credentials is None:
        if settings.allow_anonymous_dev:
            return {
                "id": None,
                "username": "engineer",
                "role": "engineer",
                "full_name": "مهندس فرایند",
                "is_active": True,
                "is_dev": True,
                "must_change_password": False,
            }
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_token(credentials.credentials)
    username = str((payload or {}).get("sub") or "").strip().lower()
    if not username:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    user = db.query(User).filter(User.username == username).one_or_none()
    if user is not None:
        if int((payload or {}).get("ver", 0)) != user.token_version:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="نشست شما باطل شده است؛ دوباره وارد شوید")
        if not user.is_active:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="این حساب کاربری غیرفعال است")
        if user.must_change_password and request.url.path not in (settings.api_prefix + "/auth/me", settings.api_prefix + "/auth/change-password"):
            raise HTTPException(status_code=403, detail="ابتدا رمز عبور اولیه خود را تغییر دهید")
        return {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "role": user.role,
            "full_name": user.full_name,
            "is_active": user.is_active,
            "is_dev": False,
            "must_change_password": user.must_change_password,
        }

    if settings.app_env != "production":
        stub = STUB_USERS.get(username)
        if stub and (payload or {}).get("role") == stub["role"]:
            return {
                "id": None,
                "username": stub["username"],
                "role": stub["role"],
                "full_name": stub["full_name"],
                "is_active": True,
                "is_dev": True,
                "must_change_password": False,
            }

    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="حساب کاربری معتبر نیست")


def require_admin(user: dict = Depends(get_current_user)) -> dict:
    if user.get("role") != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="دسترسی مدیر سامانه لازم است")
    return user
