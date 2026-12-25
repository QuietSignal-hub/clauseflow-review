"""Append-only audit trail (FR-10): every AI output and every human decision."""

import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy.orm import Session

from .orm import AuditEvent, User


def _jsonable(value):
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if isinstance(value, (uuid.UUID, Decimal)):
        return str(value)
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return value


def record(
    db: Session,
    *,
    event_type: str,
    entity_type: str,
    entity_id: uuid.UUID,
    user: User | None = None,
    payload: dict | None = None,
) -> AuditEvent:
    """Adds an audit event to the session; it is saved with the caller's commit."""
    event = AuditEvent(
        user_id=user.id if user else None,
        entity_type=entity_type,
        entity_id=entity_id,
        event_type=event_type,
        payload=_jsonable(payload or {}),
    )
    db.add(event)
    return event
