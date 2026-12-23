from datetime import datetime
from typing import Any, Literal
import re

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


PLANT_STANDARD_IDS = {"dwa_a131", "metcalf_eddy", "qasim"}


class ApiModel(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class TokenOut(ApiModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int | None = None
    username: str
    email: str | None = None
    role: str
    full_name: str
    must_change_password: bool = False


class LoginIn(ApiModel):
    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=200)


class ProjectCreate(ApiModel):
    name: str = Field(min_length=2, max_length=200)
    description: str = Field(default="", max_length=5000)
    capacity_m3_d: float = Field(default=10000, gt=0, le=10_000_000)
    bod_mg_l: float = Field(default=250, ge=0, le=100_000)
    cod_mg_l: float = Field(default=500, ge=0, le=200_000)
    tss_mg_l: float = Field(default=220, ge=0, le=200_000)
    tn_mg_l: float = Field(default=40, ge=0, le=20_000)
    tp_mg_l: float = Field(default=7, ge=0, le=10_000)
    temperature_c: float = Field(default=15, ge=-5, le=60)
    effluent_bod_mg_l: float = Field(default=20, ge=0, le=100_000)
    effluent_tss_mg_l: float = Field(default=20, ge=0, le=200_000)
    standard_id: str = "dwa_a131"
    peak_factor: float = Field(default=2.0, ge=1.0, le=10.0)
    q_min_factor: float = Field(default=0.4, gt=0, le=1.0)
    temperature_summer_c: float | None = Field(default=None, ge=-5, le=60)
    temperature_winter_c: float | None = Field(default=12.0, ge=-5, le=60)
    elevation_m: float = Field(default=0.0, ge=-500, le=8000)
    vss_mg_l: float | None = Field(default=180.0, ge=0, le=200_000)
    nh4_mg_l: float | None = Field(default=30.0, ge=0, le=20_000)
    alkalinity_mg_l: float | None = Field(default=200.0, ge=0, le=100_000)
    effluent_tn_mg_l: float | None = Field(default=10.0, ge=0, le=20_000)
    effluent_tp_mg_l: float | None = Field(default=1.0, ge=0, le=10_000)
    effluent_nh4_mg_l: float | None = Field(default=2.0, ge=0, le=20_000)
    unit_params: dict[str, dict[str, Any]] = Field(default_factory=dict)

    @field_validator("name", "description", mode="before")
    @classmethod
    def strip_text(cls, value: Any) -> Any:
        return value.strip() if isinstance(value, str) else value

    @field_validator("standard_id")
    @classmethod
    def supported_standard(cls, value: str) -> str:
        if value not in PLANT_STANDARD_IDS:
            raise ValueError("استاندارد طراحی تصفیه‌خانه پشتیبانی نمی‌شود")
        return value

    @model_validator(mode="after")
    def validate_engineering_relationships(self):
        if self.cod_mg_l < self.bod_mg_l:
            raise ValueError("COD ورودی نباید از BOD کمتر باشد")
        if self.effluent_bod_mg_l > self.bod_mg_l:
            raise ValueError("BOD هدف خروجی نباید از BOD ورودی بیشتر باشد")
        if self.effluent_tss_mg_l > self.tss_mg_l:
            raise ValueError("TSS هدف خروجی نباید از TSS ورودی بیشتر باشد")
        if self.effluent_tn_mg_l is not None and self.effluent_tn_mg_l > self.tn_mg_l:
            raise ValueError("TN هدف خروجی نباید از TN ورودی بیشتر باشد")
        if self.effluent_tp_mg_l is not None and self.effluent_tp_mg_l > self.tp_mg_l:
            raise ValueError("TP هدف خروجی نباید از TP ورودی بیشتر باشد")
        if (
            self.effluent_nh4_mg_l is not None
            and self.nh4_mg_l is not None
            and self.effluent_nh4_mg_l > self.nh4_mg_l
        ):
            raise ValueError("NH4 هدف خروجی نباید از NH4 ورودی بیشتر باشد")
        return self


class ProjectUpdate(ApiModel):
    name: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    capacity_m3_d: float | None = Field(default=None, gt=0, le=10_000_000)
    bod_mg_l: float | None = Field(default=None, ge=0, le=100_000)
    cod_mg_l: float | None = Field(default=None, ge=0, le=200_000)
    tss_mg_l: float | None = Field(default=None, ge=0, le=200_000)
    tn_mg_l: float | None = Field(default=None, ge=0, le=20_000)
    tp_mg_l: float | None = Field(default=None, ge=0, le=10_000)
    temperature_c: float | None = Field(default=None, ge=-5, le=60)
    effluent_bod_mg_l: float | None = Field(default=None, ge=0, le=100_000)
    effluent_tss_mg_l: float | None = Field(default=None, ge=0, le=200_000)
    standard_id: str | None = None
    peak_factor: float | None = Field(default=None, ge=1.0, le=10.0)
    q_min_factor: float | None = Field(default=None, gt=0, le=1.0)
    temperature_summer_c: float | None = Field(default=None, ge=-5, le=60)
    temperature_winter_c: float | None = Field(default=None, ge=-5, le=60)
    elevation_m: float | None = Field(default=None, ge=-500, le=8000)
    vss_mg_l: float | None = Field(default=None, ge=0, le=200_000)
    nh4_mg_l: float | None = Field(default=None, ge=0, le=20_000)
    alkalinity_mg_l: float | None = Field(default=None, ge=0, le=100_000)
    effluent_tn_mg_l: float | None = Field(default=None, ge=0, le=20_000)
    effluent_tp_mg_l: float | None = Field(default=None, ge=0, le=10_000)
    effluent_nh4_mg_l: float | None = Field(default=None, ge=0, le=20_000)
    unit_params: dict[str, dict[str, Any]] | None = None

    @field_validator("name", "description", mode="before")
    @classmethod
    def strip_optional_text(cls, value: Any) -> Any:
        return value.strip() if isinstance(value, str) else value

    @field_validator("standard_id")
    @classmethod
    def supported_optional_standard(cls, value: str | None) -> str | None:
        if value is not None and value not in PLANT_STANDARD_IDS:
            raise ValueError("استاندارد طراحی تصفیه‌خانه پشتیبانی نمی‌شود")
        return value


class ProjectOut(ProjectCreate):
    id: int
    owner_id: int | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True, extra="forbid")


class UnitParamsUpdate(ApiModel):
    unit_type: str | None = None
    node_id: str | None = Field(default=None, min_length=1, max_length=120)
    params: dict[str, Any]


class FlowsheetIn(ApiModel):
    nodes: list[dict[str, Any]] = Field(default_factory=list)
    edges: list[dict[str, Any]] = Field(default_factory=list)
    viewport: dict[str, Any] = Field(default_factory=dict)


class FlowsheetOut(FlowsheetIn):
    project_id: int
    updated_at: datetime | None = None


class NetworkIn(ApiModel):
    nodes: list[dict[str, Any]] = Field(default_factory=list)
    edges: list[dict[str, Any]] = Field(default_factory=list)
    viewport: dict[str, Any] = Field(default_factory=dict)


class NetworkOut(NetworkIn):
    project_id: int
    updated_at: datetime | None = None


class DesignRunOut(ApiModel):
    id: int
    project_id: int
    standard_id: str
    run_kind: str = "plant"
    status: str
    message: str
    input_snapshot: dict[str, Any] = Field(default_factory=dict)
    graph_snapshot: dict[str, Any] = Field(default_factory=dict)
    input_hash: str = ""
    unit_results: dict[str, Any]
    traces: list[dict[str, Any]]
    mass_balance: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime

    model_config = ConfigDict(from_attributes=True, extra="forbid")


class QuantityItemOut(ApiModel):
    id: int
    design_run_id: int | None = None
    code: str
    description: str
    unit: str
    quantity: float
    source_unit: str

    model_config = ConfigDict(from_attributes=True, extra="forbid")


class BoqLineOut(ApiModel):
    id: int
    design_run_id: int | None = None
    price_book_code: str
    description: str
    unit: str
    quantity: float
    unit_price: float
    total_price: float

    model_config = ConfigDict(from_attributes=True, extra="forbid")



class UserCreate(ApiModel):
    username: str = Field(min_length=3, max_length=100, pattern=r"^[A-Za-z0-9._-]+$")
    full_name: str = Field(min_length=2, max_length=160)
    email: str | None = Field(default=None, max_length=254)
    role: Literal["admin", "engineer", "viewer"] = "engineer"
    password: str = Field(min_length=12, max_length=200)

    @field_validator("username", mode="before")
    @classmethod
    def normalize_username(cls, value: Any) -> Any:
        return value.strip().lower() if isinstance(value, str) else value

    @field_validator("full_name", mode="before")
    @classmethod
    def clean_full_name(cls, value: Any) -> Any:
        return value.strip() if isinstance(value, str) else value

    @field_validator("email", mode="before")
    @classmethod
    def clean_email(cls, value: Any) -> Any:
        if isinstance(value, str):
            value = value.strip().lower()
            return value or None
        return value

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str | None) -> str | None:
        if value and not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value):
            raise ValueError("نشانی ایمیل معتبر نیست")
        return value

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if value.strip() != value or len(set(value)) < 5:
            raise ValueError("رمز عبور باید ترکیبی و بدون فاصله ابتدا یا انتها باشد")
        return value


class UserUpdate(ApiModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=160)
    email: str | None = Field(default=None, max_length=254)
    role: Literal["admin", "engineer", "viewer"] | None = None
    is_active: bool | None = None

    @field_validator("full_name", "email", mode="before")
    @classmethod
    def clean_optional_text(cls, value: Any) -> Any:
        if isinstance(value, str):
            value = value.strip()
            return value.lower() if "@" in value else value
        return value

    @field_validator("email")
    @classmethod
    def validate_optional_email(cls, value: str | None) -> str | None:
        if value and not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value):
            raise ValueError("نشانی ایمیل معتبر نیست")
        return value


class PasswordResetIn(ApiModel):
    new_password: str = Field(min_length=12, max_length=200)

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, value: str) -> str:
        if value.strip() != value or len(set(value)) < 5:
            raise ValueError("رمز عبور باید ترکیبی و بدون فاصله ابتدا یا انتها باشد")
        return value


class ChangePasswordIn(ApiModel):
    current_password: str = Field(min_length=1, max_length=200)
    new_password: str = Field(min_length=12, max_length=200)

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, value: str) -> str:
        if value.strip() != value or len(set(value)) < 5:
            raise ValueError("رمز عبور باید ترکیبی و بدون فاصله ابتدا یا انتها باشد")
        return value


class UserOut(ApiModel):
    id: int
    username: str
    email: str | None = None
    full_name: str
    role: str
    is_active: bool
    must_change_password: bool
    created_at: datetime
    updated_at: datetime
    last_login_at: datetime | None = None
    project_count: int = 0

    model_config = ConfigDict(from_attributes=True, extra="forbid")


class ProjectMemberOut(ApiModel):
    user_id: int
    username: str
    full_name: str
    role: Literal["editor", "viewer"]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True, extra="forbid")


class ProjectMemberUpdate(ApiModel):
    role: Literal["editor", "viewer"]
