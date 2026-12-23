from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.core.database import get_db
from app.core.security import hash_password
from app.services.audit import audit
from app.models import Project, ProjectMember, User
from app.schemas import (
    PasswordResetIn,
    ProjectMemberUpdate,
    UserCreate,
    UserOut,
    UserUpdate,
)

router = APIRouter(prefix="/admin", tags=["administration"], dependencies=[Depends(require_admin)])


def _user_payload(user: User, project_count: int = 0) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "is_active": user.is_active,
        "must_change_password": user.must_change_password,
        "created_at": user.created_at,
        "updated_at": user.updated_at,
        "last_login_at": user.last_login_at,
        "project_count": project_count,
    }


@router.get("/users", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db)) -> list[dict]:
    users = db.query(User).order_by(User.created_at.desc(), User.id.desc()).all()
    result = []
    for user in users:
        owned = db.query(func.count(Project.id)).filter(Project.owner_id == user.id).scalar() or 0
        shared = db.query(func.count(ProjectMember.id)).filter(ProjectMember.user_id == user.id).scalar() or 0
        result.append(_user_payload(user, owned + shared))
    return result


@router.post("/users", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(body: UserCreate, db: Session = Depends(get_db), actor=Depends(require_admin)) -> dict:
    username = body.username.strip().lower()
    if db.query(User.id).filter(func.lower(User.username) == username).first():
        raise HTTPException(status_code=409, detail="این نام کاربری قبلاً ثبت شده است")
    if body.email and db.query(User.id).filter(func.lower(User.email) == body.email.lower()).first():
        raise HTTPException(status_code=409, detail="این ایمیل قبلاً ثبت شده است")

    user = User(
        username=username,
        email=body.email,
        full_name=body.full_name.strip(),
        role=body.role,
        hashed_password=hash_password(body.password),
        is_active=True,
        must_change_password=True,
    )
    db.add(user)
    try:
        db.flush()
        audit(db, actor, "user.created", target_user_id=user.id, role=user.role)
        db.commit()
        db.refresh(user)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="نام کاربری یا ایمیل تکراری است") from exc
    return _user_payload(user)


@router.patch("/users/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    body: UserUpdate,
    actor: dict = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="کاربر یافت نشد")

    patch = body.model_dump(exclude_unset=True)
    for required_field in ("full_name", "role", "is_active"):
        if required_field in patch and patch[required_field] is None:
            raise HTTPException(status_code=422, detail="فیلد نقش، وضعیت یا نام کامل نمی‌تواند خالی باشد")
    if user.id == actor.get("id"):
        if patch.get("is_active") is False or patch.get("role") not in (None, "admin"):
            raise HTTPException(status_code=400, detail="نمی‌توانید دسترسی مدیریتی حساب خود را حذف کنید")

    if patch.get("email"):
        duplicate = db.query(User.id).filter(
            func.lower(User.email) == patch["email"].lower(),
            User.id != user_id,
        ).first()
        if duplicate:
            raise HTTPException(status_code=409, detail="این ایمیل برای کاربر دیگری ثبت شده است")

    losing_admin = (
        user.role == "admin"
        and user.is_active
        and (patch.get("role") not in (None, "admin") or patch.get("is_active") is False)
    )
    if losing_admin:
        active_admins = db.query(func.count(User.id)).filter(
            User.role == "admin", User.is_active.is_(True)
        ).scalar() or 0
        if active_admins <= 1:
            raise HTTPException(status_code=400, detail="حداقل یک مدیر فعال باید در سامانه باقی بماند")

    for key, value in patch.items():
        setattr(user, key, value)
    user.updated_at = datetime.now(timezone.utc)
    audit(db, actor, "user.updated", target_user_id=user.id, fields=sorted(patch))
    db.commit()
    db.refresh(user)
    owned = db.query(func.count(Project.id)).filter(Project.owner_id == user.id).scalar() or 0
    shared = db.query(func.count(ProjectMember.id)).filter(ProjectMember.user_id == user.id).scalar() or 0
    return _user_payload(user, owned + shared)


@router.post("/users/{user_id}/reset-password")
def reset_password(
    user_id: int,
    body: PasswordResetIn,
    db: Session = Depends(get_db),
    actor=Depends(require_admin),
) -> dict:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="کاربر یافت نشد")
    user.hashed_password = hash_password(body.new_password)
    user.must_change_password = True
    user.token_version += 1
    user.updated_at = datetime.now(timezone.utc)
    audit(db, actor, "user.password_reset", target_user_id=user.id)
    db.commit()
    return {"status": "ok", "must_change_password": True}


@router.get("/projects")
def list_admin_projects(db: Session = Depends(get_db)) -> list[dict]:
    projects = db.query(Project).order_by(Project.updated_at.desc(), Project.id.desc()).all()
    return [
        {
            "id": project.id,
            "name": project.name,
            "capacity_m3_d": project.capacity_m3_d,
            "standard_id": project.standard_id,
            "owner_id": project.owner_id,
            "owner_username": project.owner.username if project.owner else None,
            "member_count": len(project.memberships),
            "updated_at": project.updated_at,
        }
        for project in projects
    ]


@router.get("/projects/{project_id}/members")
def list_project_members(project_id: int, db: Session = Depends(get_db)) -> list[dict]:
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="پروژه یافت نشد")
    return [
        {
            "user_id": member.user_id,
            "username": member.user.username,
            "full_name": member.user.full_name,
            "role": member.role,
            "created_at": member.created_at,
        }
        for member in project.memberships
    ]


@router.put("/projects/{project_id}/members/{user_id}")
def set_project_member(
    project_id: int,
    user_id: int,
    body: ProjectMemberUpdate,
    db: Session = Depends(get_db),
    actor=Depends(require_admin),
) -> dict:
    project = db.get(Project, project_id)
    user = db.get(User, user_id)
    if project is None or user is None:
        raise HTTPException(status_code=404, detail="پروژه یا کاربر یافت نشد")
    if not user.is_active:
        raise HTTPException(status_code=400, detail="برای کاربر غیرفعال نمی‌توان دسترسی تعریف کرد")
    if project.owner_id == user_id:
        raise HTTPException(status_code=400, detail="مالک پروژه از قبل دسترسی کامل دارد")
    member = db.query(ProjectMember).filter(
        ProjectMember.project_id == project_id,
        ProjectMember.user_id == user_id,
    ).one_or_none()
    if member is None:
        member = ProjectMember(project_id=project_id, user_id=user_id, role=body.role)
        db.add(member)
    else:
        member.role = body.role
    audit(db, actor, "project.member_granted", project_id, target_user_id=user_id, role=body.role)
    db.commit()
    return {
        "project_id": project_id,
        "user_id": user_id,
        "username": user.username,
        "full_name": user.full_name,
        "role": member.role,
    }


@router.delete("/projects/{project_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_project_member(
    project_id: int,
    user_id: int,
    db: Session = Depends(get_db),
    actor=Depends(require_admin),
) -> None:
    member = db.query(ProjectMember).filter(
        ProjectMember.project_id == project_id,
        ProjectMember.user_id == user_id,
    ).one_or_none()
    if member is None:
        raise HTTPException(status_code=404, detail="دسترسی پروژه یافت نشد")
    db.delete(member)
    audit(db, actor, "project.member_removed", project_id, target_user_id=user_id)
    db.commit()
