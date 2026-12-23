from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


DEFAULT_DEV_SECRET = "dev-secret-change-me"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "WWTP Designer API"
    app_env: Literal["development", "test", "production"] = "development"
    api_prefix: str = "/api"
    secret_key: str = DEFAULT_DEV_SECRET
    allow_anonymous_dev: bool = True
    access_token_expire_minutes: int = 60 * 12
    database_url: str = "sqlite:///./wwtp.db"
    cors_origins: str = "http://localhost:5173,http://localhost:18080"

    @model_validator(mode="after")
    def validate_security_posture(self):
        if self.app_env == "production" and self.allow_anonymous_dev:
            raise ValueError("ALLOW_ANONYMOUS_DEV is permitted only in development")
        if self.app_env == "production":
            if self.secret_key == DEFAULT_DEV_SECRET:
                raise ValueError("SECRET_KEY must be changed in production")
            if len(self.secret_key) < 32:
                raise ValueError("SECRET_KEY must contain at least 32 characters in production")
        return self


settings = Settings()
