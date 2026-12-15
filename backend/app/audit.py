"""Audit trail writer. Never stores secrets or record values."""

from uuid import UUID

from sqlalchemy.orm import Session

from app.governance_models import AuditEvent

_SENSITIVE = ("password", "token", "secret", "authorization", "authorisation")


def sanitise(details: dict[str, object] | None) -> dict[str, object]:
    def clean_value(value: object, depth: int = 0) -> object:
        if depth > 3:
            return "[truncated]"
        if isinstance(value, dict):
            return {
                str(key)[:80]: clean_value(item, depth + 1)
                for key, item in list(value.items())[:20]
                if not any(part in str(key).lower() for part in _SENSITIVE)
            }
        if isinstance(value, (list, tuple)):
            return [clean_value(item, depth + 1) for item in value[:20]]
        if isinstance(value, (int, float, bool, type(None))):
            return value
        return str(value)[:300]

    return {
        str(key)[:80]: clean_value(value)
        for key, value in (details or {}).items()
        if not any(part in str(key).lower() for part in _SENSITIVE)
    }


def record_audit(
    session: Session,
    *,
    actor: str,
    action: str,
    resource_type: str,
    resource_id: str | None = None,
    outcome: str = "success",
    user_id: UUID | None = None,
    details: dict[str, object] | None = None,
) -> AuditEvent:
    """Add an audit event to the session; the caller commits."""
    event = AuditEvent(
        user_id=user_id,
        actor=actor[:320],
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        outcome=outcome,
        details=sanitise(details),
    )
    session.add(event)
    return event
