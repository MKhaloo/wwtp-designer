from sqlalchemy.orm import Session
from app.models import AuditEvent


def audit(db: Session, actor: dict, action: str, project_id: int | None = None, **details) -> None:
    """Append a business event in the same transaction as its change.
    Callers supply only explicitly selected, non-secret metadata.
    """
    db.add(AuditEvent(project_id=project_id, actor_id=actor.get("id"),
                      actor_name=actor.get("username") or "unknown",
                      action=action, details=details))


def event_payload(event: AuditEvent) -> dict:
    return {"id": event.id, "project_id": event.project_id, "actor": event.actor_name,
            "action": event.action, "details": event.details, "created_at": event.created_at}
