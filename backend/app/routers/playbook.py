import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import playbook, presenters
from ..auth import require_roles
from ..deps import current_user, get_db
from ..orm import PlaybookVersion, User
from ..policy import PLAYBOOK_PUBLISH_ROLES
from ..schemas import PlaybookOut, PlaybookVersionSummary, PublishPlaybookIn
from ..services import playbook_admin
from . import get_or_404

router = APIRouter(prefix="/api/playbook", tags=["playbook"])


@router.get("", response_model=PlaybookOut)
def current(db: Session = Depends(get_db), user: User = Depends(current_user)) -> PlaybookOut:
    version = playbook.current_version(db)
    if version is None:
        raise HTTPException(404, "No playbook has been published yet.")
    return presenters.playbook_out(version)


@router.get("/versions", response_model=list[PlaybookVersionSummary])
def versions(db: Session = Depends(get_db), user: User = Depends(current_user)) -> list[PlaybookVersionSummary]:
    return [presenters.playbook_summary(v, n) for v, n in playbook_admin.list_versions(db)]


@router.get("/versions/{version_id}", response_model=PlaybookOut)
def version(version_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(current_user)) -> PlaybookOut:
    return presenters.playbook_out(get_or_404(db, PlaybookVersion, version_id, "Playbook version"))


@router.post("/versions", status_code=201, response_model=PlaybookOut)
def publish(body: PublishPlaybookIn, db: Session = Depends(get_db), user: User = Depends(current_user)) -> PlaybookOut:
    require_roles(user, *PLAYBOOK_PUBLISH_ROLES, message="Only Senior Counsel and Admins can publish the playbook.")
    return presenters.playbook_out(playbook_admin.publish(db, user, body))
