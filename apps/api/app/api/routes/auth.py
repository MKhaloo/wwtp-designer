from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.core.security import STUB_USERS, create_access_token, hash_password, verify_password
from app.models import User
from app.services.audit import audit
from app.schemas import ChangePasswordIn, LoginIn, TokenOut

router = APIRouter(prefix="/auth", tags=["auth"])


def _public_user(user: User) -> dict:
    return {
        "user_id": user.id,
        "username": user.username,
        "email": user.email,
        "role": user.role,
        "full_name": user.full_name,
        "must_change_password": user.must_change_password,
    }


@router.post("/login", response_model=TokenOut)
def login(body: LoginIn, db: Session = Depends(get_db)) -> TokenOut:
    username = body.username.strip().lower()
    user = db.query(User).filter(User.username == username).one_or_none()

    if user is not None:
        if not user.is_active or not verify_password(body.password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="نام کاربری یا رمز نادرست است",
            )
        user.last_login_at = datetime.now(timezone.utc)
        audit(db, {"id": user.id, "username": user.username}, "auth.login")
        db.commit()
        db.refresh(user)
        identity = _public_user(user)
    elif settings.app_env != "production":
        stub = STUB_USERS.get(username)
        if not stub or not verify_password(body.password, stub["hashed_password"]):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="نام کاربری یا رمز نادرست است",
            )
        identity = {
            "user_id": None,
            "username": stub["username"],
            "email": None,
            "role": stub["role"],
            "full_name": stub["full_name"],
            "must_change_password": False,
        }
    else:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="نام کاربری یا رمز نادرست است",
        )

    token = create_access_token(identity["username"], identity["role"], user.token_version if user is not None else 0)
    return TokenOut(
        access_token=token,
        user_id=identity["user_id"],
        username=identity["username"],
        email=identity["email"],
        role=identity["role"],
        full_name=identity["full_name"],
        must_change_password=identity["must_change_password"],
    )


@router.get("/me")
def current_profile(user: dict = Depends(get_current_user)) -> dict:
    return {
        "user_id": user.get("id"),
        "username": user["username"],
        "email": user.get("email"),
        "role": user["role"],
        "full_name": user["full_name"],
        "must_change_password": user.get("must_change_password", False),
    }


@router.post("/change-password")
def change_password(
    body: ChangePasswordIn,
    user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    if user.get("id") is None:
        raise HTTPException(status_code=400, detail="تغییر رمز برای حساب نمونه توسعه در دسترس نیست")
    record = db.get(User, user["id"])
    if record is None or not verify_password(body.current_password, record.hashed_password):
        raise HTTPException(status_code=400, detail="رمز فعلی صحیح نیست")
    if body.current_password == body.new_password:
        raise HTTPException(status_code=422, detail="رمز جدید باید با رمز فعلی متفاوت باشد")

    record.hashed_password = hash_password(body.new_password)
    record.must_change_password = False
    record.token_version += 1
    record.updated_at = datetime.now(timezone.utc)
    audit(db, user, "auth.password_changed")
    db.commit()
    new_token = create_access_token(record.username, record.role, record.token_version)
    return {"status": "ok", "must_change_password": False, "access_token": new_token, "token_type": "bearer"}
