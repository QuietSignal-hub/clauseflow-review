"""Reviewer decisions on findings and completing a review (FR-09, FR-10, US-03, US-04)."""

from fastapi import HTTPException
from sqlalchemy.orm import Session

from .. import audit, policy
from ..db import utcnow
from ..orm import ClauseFinding, Review, ReviewerDecision, User
from ..schemas import CompleteIn, DecisionIn


def _ensure_open(review: Review) -> None:
    if review.status != "ready":
        raise HTTPException(409, f"This review is {review.status}; decisions are closed.")


def _ensure_may_decide(user: User, review: Review) -> None:
    reason = policy.decide_block_reason(user, review, review.document_version.contract)
    if reason:
        raise HTTPException(403, reason)


def decide(db: Session, user: User, finding: ClauseFinding, body: DecisionIn) -> ClauseFinding:
    review = finding.review
    _ensure_open(review)
    _ensure_may_decide(user, review)
    reason = (body.reason or "").strip() or None

    if body.action == "override":
        if not reason:
            raise HTTPException(422, "Enter a reason to override")
        if body.override_level is None:
            raise HTTPException(422, "Choose the corrected deviation level for the override.")
    if body.action == "escalate" and user.has_role("Counsel"):
        raise HTTPException(400, "Senior Counsel decides escalated items; accept or override instead.")

    decision = ReviewerDecision(
        finding=finding,
        decided_by=user.id,
        decider=user,
        action=body.action,
        reason=reason,
        override_level=body.override_level if body.action == "override" else None,
    )
    db.add(decision)
    contract = review.document_version.contract
    if body.action == "escalate":
        contract.status, contract.queue = "escalated", policy.QUEUE_SENIOR_COUNSEL
    db.flush()
    audit.record(
        db,
        event_type="finding.decision",
        entity_type="finding",
        entity_id=finding.id,
        user=user,
        payload={"review_id": review.id, "clause_code": finding.clause_code, "action": body.action,
                 "reason": reason, "ai_level": finding.deviation_level,
                 "override_level": decision.override_level},
    )
    db.commit()
    db.refresh(finding)
    return finding


def complete(db: Session, user: User, review: Review, body: CompleteIn) -> Review:
    _ensure_open(review)
    _ensure_may_decide(user, review)
    remaining = policy.undecided(review)
    if remaining:
        codes = ", ".join(sorted(f.clause_code for f in remaining))
        noun = "finding still needs" if len(remaining) == 1 else "findings still need"
        raise HTTPException(409, f"{len(remaining)} {noun} a decision ({codes}).")

    notes = (body.notes or "").strip() or None
    review.status, review.decided_at = "completed", utcnow()
    review.decided_by, review.decider = user.id, user
    review.outcome, review.outcome_notes = body.outcome, notes
    contract = review.document_version.contract
    contract.status = "approved" if body.outcome == "approve" else "negotiate"
    contract.outcome, contract.outcome_notes, contract.queue = body.outcome, notes, None
    final_score, final_tier = policy.final_risk(review)
    audit.record(
        db,
        event_type="review.completed",
        entity_type="review",
        entity_id=review.id,
        user=user,
        payload={"outcome": body.outcome, "notes": notes, "ai_risk_tier": review.risk_tier,
                 "final_risk_score": final_score, "final_risk_tier": final_tier},
    )
    db.commit()
    return review


def mark_opened(db: Session, user: User, review: Review) -> None:
    """First open by a Reviewer or Counsel starts the review-time clock (dashboard metric)."""
    if review.first_opened_at is None and review.status == "ready" and user.has_role("Reviewer", "Counsel"):
        review.first_opened_at = utcnow()
        audit.record(db, event_type="review.opened", entity_type="review", entity_id=review.id, user=user)
        db.commit()
