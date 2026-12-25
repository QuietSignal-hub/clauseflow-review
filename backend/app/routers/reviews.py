import uuid
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from .. import presenters
from ..auth import require_roles
from ..deps import current_user, get_db
from ..orm import ClauseFinding, Review, User
from ..policy import REVIEW_VIEW_ROLES
from ..schemas import CompareOut, CompleteIn, DecisionIn, FindingOut, PageOut, PagesOut, ReviewOut
from ..services import compare as compare_service
from ..services import decisions, exports
from . import get_or_404

router = APIRouter(prefix="/api", tags=["reviews"])

_VIEW_MESSAGE = "Only Reviewers, Senior Counsel and Admins can open detailed reviews."


def _review_out(db: Session, review: Review, user: User) -> ReviewOut:
    has_previous = compare_service.previous_review(db, review) is not None
    return presenters.review_out(review, user, has_previous)


@router.get("/reviews/{review_id}", response_model=ReviewOut)
def get_review(review_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(current_user)) -> ReviewOut:
    require_roles(user, *REVIEW_VIEW_ROLES, message=_VIEW_MESSAGE)
    review = get_or_404(db, Review, review_id, "Review")
    decisions.mark_opened(db, user, review)
    return _review_out(db, review, user)


@router.get("/reviews/{review_id}/pages", response_model=PagesOut)
def get_pages(review_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(current_user)) -> PagesOut:
    require_roles(user, *REVIEW_VIEW_ROLES, message=_VIEW_MESSAGE)
    review = get_or_404(db, Review, review_id, "Review")
    return PagesOut(pages=[PageOut(page_no=p.page_no, text=p.text) for p in review.document_version.pages])


@router.get("/reviews/{review_id}/compare", response_model=CompareOut)
def compare(review_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(current_user)) -> CompareOut:
    require_roles(user, *REVIEW_VIEW_ROLES, message=_VIEW_MESSAGE)
    return compare_service.compare(db, get_or_404(db, Review, review_id, "Review"))


@router.post("/findings/{finding_id}/decision", response_model=FindingOut)
def decide(
    finding_id: uuid.UUID, body: DecisionIn, db: Session = Depends(get_db), user: User = Depends(current_user)
) -> FindingOut:
    finding = get_or_404(db, ClauseFinding, finding_id, "Finding")
    return presenters.finding_out(decisions.decide(db, user, finding, body))


@router.post("/reviews/{review_id}/complete", response_model=ReviewOut)
def complete(
    review_id: uuid.UUID, body: CompleteIn, db: Session = Depends(get_db), user: User = Depends(current_user)
) -> ReviewOut:
    review = decisions.complete(db, user, get_or_404(db, Review, review_id, "Review"), body)
    return _review_out(db, review, user)


@router.get("/reviews/{review_id}/export")
def export(
    review_id: uuid.UUID,
    format: Literal["md", "pdf"] = "md",
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> Response:
    require_roles(user, *REVIEW_VIEW_ROLES, message=_VIEW_MESSAGE)
    review = get_or_404(db, Review, review_id, "Review")
    if review.status not in ("ready", "completed"):
        raise HTTPException(409, f"This review is {review.status}; there is nothing to export yet.")
    if format == "pdf":
        content, media_type = exports.to_pdf(review), "application/pdf"
    else:
        content, media_type = exports.to_markdown(review).encode(), "text/markdown; charset=utf-8"
    filename = exports.export_filename(review, format)
    return Response(content, media_type=media_type, headers={"Content-Disposition": f'attachment; filename="{filename}"'})
