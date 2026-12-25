import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import presenters
from ..auth import require_roles
from ..deps import current_user, get_db
from ..orm import AuditEvent, User
from ..policy import AUDIT_ROLES
from ..schemas import AuditEventOut, DashboardOut
from ..services import analytics

router = APIRouter(prefix="/api", tags=["insights"])


@router.get("/audit", response_model=list[AuditEventOut])
def audit_log(
    entity_type: str | None = None,
    entity_id: uuid.UUID | None = None,
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> list[AuditEventOut]:
    require_roles(user, *AUDIT_ROLES, message="Only Senior Counsel and Admins can read the audit log.")
    stmt = select(AuditEvent).order_by(AuditEvent.occurred_at.desc()).limit(limit)
    if entity_type:
        stmt = stmt.where(AuditEvent.entity_type == entity_type)
    if entity_id:
        stmt = stmt.where(AuditEvent.entity_id == entity_id)
    return [presenters.audit_out(e) for e in db.scalars(stmt)]


@router.get("/dashboard", response_model=DashboardOut)
def dashboard(db: Session = Depends(get_db), user: User = Depends(current_user)) -> DashboardOut:
    return analytics.dashboard(db)
