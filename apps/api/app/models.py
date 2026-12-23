from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    run_floor_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    capacity_m3_d: Mapped[float] = mapped_column(Float, default=10000.0)
    bod_mg_l: Mapped[float] = mapped_column(Float, default=250.0)
    cod_mg_l: Mapped[float] = mapped_column(Float, default=500.0)
    tss_mg_l: Mapped[float] = mapped_column(Float, default=220.0)
    tn_mg_l: Mapped[float] = mapped_column(Float, default=40.0)
    tp_mg_l: Mapped[float] = mapped_column(Float, default=7.0)
    temperature_c: Mapped[float] = mapped_column(Float, default=15.0)
    effluent_bod_mg_l: Mapped[float] = mapped_column(Float, default=20.0)
    effluent_tss_mg_l: Mapped[float] = mapped_column(Float, default=20.0)
    standard_id: Mapped[str] = mapped_column(String(50), default="dwa_a131")

    # Enriched intake (JSON-friendly extras)
    peak_factor: Mapped[float] = mapped_column(Float, default=2.0)
    q_min_factor: Mapped[float] = mapped_column(Float, default=0.4)
    temperature_summer_c: Mapped[float | None] = mapped_column(Float, nullable=True)
    temperature_winter_c: Mapped[float | None] = mapped_column(Float, nullable=True)
    elevation_m: Mapped[float] = mapped_column(Float, default=0.0)
    vss_mg_l: Mapped[float | None] = mapped_column(Float, nullable=True)
    nh4_mg_l: Mapped[float | None] = mapped_column(Float, nullable=True)
    alkalinity_mg_l: Mapped[float | None] = mapped_column(Float, nullable=True)
    effluent_tn_mg_l: Mapped[float | None] = mapped_column(Float, nullable=True)
    effluent_tp_mg_l: Mapped[float | None] = mapped_column(Float, nullable=True)
    effluent_nh4_mg_l: Mapped[float | None] = mapped_column(Float, nullable=True)
    unit_params: Mapped[dict] = mapped_column(JSON, default=dict)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

    owner: Mapped["User | None"] = relationship(back_populates="owned_projects", foreign_keys=[owner_id])
    memberships: Mapped[list["ProjectMember"]] = relationship(back_populates="project", cascade="all, delete-orphan")
    flowsheet: Mapped["Flowsheet | None"] = relationship(back_populates="project", uselist=False)
    network: Mapped["NetworkGraph | None"] = relationship(back_populates="project", uselist=False)
    design_runs: Mapped[list["DesignRun"]] = relationship(back_populates="project")
    quantity_items: Mapped[list["QuantityItem"]] = relationship(back_populates="project")
    boq_lines: Mapped[list["BoqLine"]] = relationship(back_populates="project")


class Flowsheet(Base):
    __tablename__ = "flowsheets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), unique=True)
    nodes: Mapped[dict | list] = mapped_column(JSON, default=list)
    edges: Mapped[dict | list] = mapped_column(JSON, default=list)
    viewport: Mapped[dict] = mapped_column(JSON, default=dict)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

    project: Mapped[Project] = relationship(back_populates="flowsheet")


class NetworkGraph(Base):
    __tablename__ = "network_graphs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), unique=True)
    nodes: Mapped[dict | list] = mapped_column(JSON, default=list)
    edges: Mapped[dict | list] = mapped_column(JSON, default=list)
    viewport: Mapped[dict] = mapped_column(JSON, default=dict)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

    project: Mapped[Project] = relationship(back_populates="network")


class DesignRun(Base):
    __tablename__ = "design_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"))
    standard_id: Mapped[str] = mapped_column(String(50))
    run_kind: Mapped[str] = mapped_column(String(20), default="plant")
    status: Mapped[str] = mapped_column(String(30), default="ok")
    message: Mapped[str] = mapped_column(Text, default="")
    input_snapshot: Mapped[dict] = mapped_column(JSON, default=dict)
    graph_snapshot: Mapped[dict] = mapped_column(JSON, default=dict)
    input_hash: Mapped[str] = mapped_column(String(64), default="")
    unit_results: Mapped[dict] = mapped_column(JSON, default=dict)
    traces: Mapped[list] = mapped_column(JSON, default=list)
    mass_balance: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    project: Mapped[Project] = relationship(back_populates="design_runs")


class QuantityItem(Base):
    __tablename__ = "quantity_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"))
    design_run_id: Mapped[int | None] = mapped_column(ForeignKey("design_runs.id"), nullable=True)
    code: Mapped[str] = mapped_column(String(50))
    description: Mapped[str] = mapped_column(String(300))
    unit: Mapped[str] = mapped_column(String(20))
    quantity: Mapped[float] = mapped_column(Float)
    source_unit: Mapped[str] = mapped_column(String(50), default="")

    project: Mapped[Project] = relationship(back_populates="quantity_items")


class BoqLine(Base):
    __tablename__ = "boq_lines"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"))
    design_run_id: Mapped[int | None] = mapped_column(ForeignKey("design_runs.id"), nullable=True)
    price_book_code: Mapped[str] = mapped_column(String(50))
    description: Mapped[str] = mapped_column(String(300))
    unit: Mapped[str] = mapped_column(String(20))
    quantity: Mapped[float] = mapped_column(Float)
    unit_price: Mapped[float] = mapped_column(Float)
    total_price: Mapped[float] = mapped_column(Float)

    project: Mapped[Project] = relationship(back_populates="boq_lines")


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        UniqueConstraint("username", name="uq_users_username"),
        UniqueConstraint("email", name="uq_users_email"),
        Index("ix_users_role_active", "role", "is_active"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str | None] = mapped_column(String(254), nullable=True)
    full_name: Mapped[str] = mapped_column(String(160), nullable=False)
    role: Mapped[str] = mapped_column(String(20), default="engineer", nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    must_change_password: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    token_version: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    owned_projects: Mapped[list["Project"]] = relationship(
        back_populates="owner", foreign_keys="Project.owner_id"
    )
    memberships: Mapped[list["ProjectMember"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class ProjectMember(Base):
    __tablename__ = "project_members"
    __table_args__ = (
        UniqueConstraint("project_id", "user_id", name="uq_project_members_project_user"),
        Index("ix_project_members_user_role", "user_id", "role"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    role: Mapped[str] = mapped_column(String(20), default="viewer", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    project: Mapped["Project"] = relationship(back_populates="memberships")
    user: Mapped["User"] = relationship(back_populates="memberships")


class ProjectRevision(Base):
    __tablename__ = "project_revisions"
    __table_args__ = (Index("ix_project_revisions_project_id", "project_id", "id"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), nullable=False)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    actor_name: Mapped[str] = mapped_column(String(100))
    title: Mapped[str] = mapped_column(String(200))
    snapshot: Mapped[dict] = mapped_column(JSON)
    content_hash: Mapped[str] = mapped_column(String(64))
    source_revision_id: Mapped[int | None] = mapped_column(ForeignKey("project_revisions.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(24), default="draft")
    submitted_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    reviewed_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    reviewer_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    review_note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class AuditEvent(Base):
    __tablename__ = "audit_events"
    __table_args__ = (Index("ix_audit_events_project_id", "project_id", "id"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.id"), nullable=True)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    actor_name: Mapped[str] = mapped_column(String(100))
    action: Mapped[str] = mapped_column(String(80))
    details: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
