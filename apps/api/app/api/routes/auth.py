from fastapi import APIRouter, HTTPException, status

from app.core.config import settings
from app.core.security import STUB_USERS, create_access_token, verify_password
from app.schemas import LoginIn, TokenOut

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenOut)
def login(body: LoginIn) -> TokenOut:
    if settings.app_env == "production":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="احراز هویت سازمانی برای محیط تولید پیکربندی نشده است",
        )
    user = STUB_USERS.get(body.username)
    if not user or not verify_password(body.password, user["hashed_password"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="نام کاربری یا رمز نادرست است")
    token = create_access_token(user["username"], user["role"])
    return TokenOut(
        access_token=token,
        username=user["username"],
        role=user["role"],
        full_name=user["full_name"],
    )
