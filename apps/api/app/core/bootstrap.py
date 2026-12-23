"""Production bootstrap for the first administrator.

The bootstrap account is created once from Render environment variables. Its
password is never copied back from the environment after creation, so password
resets performed in the admin UI remain persistent across restarts.
"""
from sqlalchemy import func

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models import Project, User


def ensure_bootstrap_admin() -> None:
    if settings.app_env != "production":
        return

    username = settings.admin_username.strip().lower()
    password = settings.admin_password.get_secret_value()
    if not username or not password:
        raise RuntimeError("ADMIN_USERNAME and ADMIN_PASSWORD are required to bootstrap the production administrator")

    with SessionLocal() as db:
        admin = db.query(User).filter(func.lower(User.username) == username).one_or_none()
        if admin is None:
            admin = User(
                username=username,
                full_name=settings.admin_full_name.strip() or "مدیر سامانه",
                role="admin",
                hashed_password=hash_password(password),
                is_active=True,
                must_change_password=False,
            )
            db.add(admin)
            db.flush()
        else:
            # The environment-configured bootstrap identity always retains
            # administrator access and cannot accidentally lock itself out.
            admin.role = "admin"
            admin.is_active = True
            if not admin.full_name:
                admin.full_name = settings.admin_full_name.strip() or "مدیر سامانه"

        # Existing single-admin projects remain visible and become owned by
        # the bootstrap administrator without changing their engineering data.
        db.query(Project).filter(Project.owner_id.is_(None)).update(
            {Project.owner_id: admin.id}, synchronize_session=False
        )
        db.commit()
