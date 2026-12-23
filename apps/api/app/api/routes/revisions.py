import hashlib
import json
from copy import deepcopy
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_admin
from app.api.routes.projects import _get_project, _project_snapshot
from app.core.database import get_db
from app.models import AuditEvent, DesignRun, Flowsheet, NetworkGraph, Project, ProjectRevision, utcnow
from app.schemas import ProjectCreate
from app.services.audit import audit, event_payload

router = APIRouter(tags=["design governance"])


class CheckpointIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)


class DecisionIn(BaseModel):
    decision: Literal["approved", "changes_requested"]
    note: str = Field(min_length=3, max_length=4000)


def graph_snapshot(graph) -> dict | None:
    if graph is None:
        return None
    nodes = deepcopy(graph.nodes or [])
    for node in nodes:
        data = node.get("data") or {}
        for key in ("design", "params", "qto_drivers", "needs_recalc"):
            data.pop(key, None)
        node["data"] = data
        for key in ("selected", "dragging", "measured", "width", "height"):
            node.pop(key, None)
    edges = deepcopy(graph.edges or [])
    for edge in edges:
        edge.pop("selected", None)
    return {"nodes": nodes, "edges": edges, "viewport": deepcopy(graph.viewport or {})}


def snapshot(project: Project) -> dict:
    return {"schema_version": 1, "basis": _project_snapshot(project),
            "flowsheet": graph_snapshot(project.flowsheet), "network": graph_snapshot(project.network)}


def digest(value: dict) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode()).hexdigest()


def revision_payload(r: ProjectRevision, current_hash: str | None = None, include_snapshot: bool = False) -> dict:
    result = {"id": r.id, "project_id": r.project_id, "title": r.title, "actor": r.actor_name,
              "created_at": r.created_at, "content_hash": r.content_hash, "status": r.status,
              "source_revision_id": r.source_revision_id, "submitted_at": r.submitted_at,
              "reviewed_at": r.reviewed_at, "reviewer": r.reviewer_name, "review_note": r.review_note,
              "is_current": r.content_hash == current_hash}
    if include_snapshot:
        result["snapshot"] = r.snapshot
    return result


def checkpoint(db: Session, project: Project, actor: dict, title: str, source: int | None = None) -> ProjectRevision:
    value = snapshot(project)
    r = ProjectRevision(project_id=project.id, actor_id=actor.get("id"), actor_name=actor["username"],
                        title=title.strip(), snapshot=value, content_hash=digest(value),
                        source_revision_id=source, status="draft")
    db.add(r)
    db.flush()
    return r


def find_revision(db: Session, project_id: int, revision_id: int) -> ProjectRevision:
    r = db.query(ProjectRevision).filter_by(project_id=project_id, id=revision_id).one_or_none()
    if r is None:
        raise HTTPException(404, "نسخه یافت نشد")
    return r


@router.get("/projects/{project_id}/revisions")
def list_revisions(project_id: int, before: int | None = None, limit: int = Query(50, ge=1, le=100),
                   db: Session = Depends(get_db), actor=Depends(get_current_user)):
    project = _get_project(db, project_id, actor)
    current = digest(snapshot(project))
    query = db.query(ProjectRevision).filter_by(project_id=project_id)
    if before is not None:
        query = query.filter(ProjectRevision.id < before)
    return [revision_payload(r, current) for r in query.order_by(ProjectRevision.id.desc()).limit(limit)]


@router.get("/projects/{project_id}/revisions/{revision_id}")
def get_revision(project_id: int, revision_id: int, db: Session = Depends(get_db), actor=Depends(get_current_user)):
    project = _get_project(db, project_id, actor)
    return revision_payload(find_revision(db, project_id, revision_id), digest(snapshot(project)), True)


@router.post("/projects/{project_id}/revisions", status_code=201)
def create_revision(project_id: int, body: CheckpointIn, db: Session = Depends(get_db), actor=Depends(get_current_user)):
    project = _get_project(db, project_id, actor, write=True)
    if not body.title.strip():
        raise HTTPException(422, "عنوان نسخه الزامی است")
    r = checkpoint(db, project, actor, body.title)
    audit(db, actor, "revision.created", project_id, revision_id=r.id)
    db.commit()
    return revision_payload(r, r.content_hash)


@router.post("/projects/{project_id}/revisions/{revision_id}/restore")
def restore_revision(project_id: int, revision_id: int, db: Session = Depends(get_db), actor=Depends(get_current_user)):
    project = _get_project(db, project_id, actor, write=True)
    source = find_revision(db, project_id, revision_id)
    value = source.snapshot
    if value.get("schema_version") != 1 or digest(value) != source.content_hash:
        raise HTTPException(409, "نسخه ناسازگار یا نامعتبر است")
    basis = ProjectCreate.model_validate(value["basis"]).model_dump()
    backup = checkpoint(db, project, actor, "پشتیبان پیش از بازیابی", source.id)
    for key, val in basis.items():
        setattr(project, key, deepcopy(val))
    for relationship, model in (("flowsheet", Flowsheet), ("network", NetworkGraph)):
        graph = getattr(project, relationship)
        saved = value[relationship]
        if saved is None:
            # Preserve the graph row while restoring an empty design.
            saved = {"nodes": [], "edges": [], "viewport": {}}
        if graph is None:
            graph = model(project_id=project.id)
            setattr(project, relationship, graph)
            db.add(graph)
        graph.nodes = deepcopy(saved["nodes"])
        graph.edges = deepcopy(saved["edges"])
        graph.viewport = deepcopy(saved["viewport"])
    project.run_floor_id = db.query(func.max(DesignRun.id)).filter_by(project_id=project_id).scalar() or 0
    project.updated_at = utcnow()
    db.flush()
    restored = checkpoint(db, project, actor, f"بازیابی نسخه #{source.id}", source.id)
    audit(db, actor, "revision.restored", project_id, source_id=source.id, backup_id=backup.id, revision_id=restored.id)
    db.commit()
    return revision_payload(restored, restored.content_hash)


@router.post("/projects/{project_id}/revisions/{revision_id}/submit")
def submit_revision(project_id: int, revision_id: int, db: Session = Depends(get_db), actor=Depends(get_current_user)):
    project = _get_project(db, project_id, actor, write=True)
    r = find_revision(db, project_id, revision_id)
    if actor.get("id") is None:
        raise HTTPException(403, "حساب سازمانی لازم است")
    if r.status != "draft":
        raise HTTPException(409, "فقط نسخه پیش‌نویس قابل ارسال است")
    r.status = "in_review"
    r.submitted_by = actor["id"]
    r.submitted_at = utcnow()
    audit(db, actor, "revision.submitted", project_id, revision_id=r.id)
    db.commit()
    return revision_payload(r, digest(snapshot(project)))


@router.post("/projects/{project_id}/revisions/{revision_id}/decision")
def review_revision(project_id: int, revision_id: int, body: DecisionIn,
                    db: Session = Depends(get_db), actor=Depends(require_admin)):
    project = _get_project(db, project_id, actor, write=True)
    r = find_revision(db, project_id, revision_id)
    if r.status != "in_review":
        raise HTTPException(409, "نسخه در انتظار بازبینی نیست")
    if actor.get("id") is None or actor["id"] in (r.actor_id, r.submitted_by):
        raise HTTPException(403, "بازبین باید مدیر دیگری غیر از سازنده و ارسال‌کننده باشد")
    if not body.note.strip():
        raise HTTPException(422, "توضیح بازبینی الزامی است")
    r.status = body.decision
    r.reviewed_by = actor["id"]
    r.reviewer_name = actor["username"]
    r.reviewed_at = utcnow()
    r.review_note = body.note.strip()
    audit(db, actor, "revision." + body.decision, project_id, revision_id=r.id)
    db.commit()
    return revision_payload(r, digest(snapshot(project)))


@router.get("/projects/{project_id}/audit")
def project_audit(project_id: int, before: int | None = None, limit: int = Query(100, ge=1, le=200),
                  db: Session = Depends(get_db), actor=Depends(get_current_user)):
    _get_project(db, project_id, actor)
    query = db.query(AuditEvent).filter_by(project_id=project_id)
    if before is not None:
        query = query.filter(AuditEvent.id < before)
    return [event_payload(e) for e in query.order_by(AuditEvent.id.desc()).limit(limit)]


@router.get("/admin/audit")
def admin_audit(before: int | None = None, limit: int = Query(100, ge=1, le=200),
                db: Session = Depends(get_db), actor=Depends(require_admin)):
    query = db.query(AuditEvent)
    if before is not None:
        query = query.filter(AuditEvent.id < before)
    return [event_payload(e) for e in query.order_by(AuditEvent.id.desc()).limit(limit)]
