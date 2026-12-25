"""Business rules about who may do what, and how decisions roll up.

Kept in one module so the rules are easy to find, test, and explain:
- Routing (US-04): AI tier High -> escalated to Senior Counsel; otherwise the contract
  manager queue. A reviewer's "escalate" also hands the contract to counsel.
- Decisions (FR-09): Reviewers decide Low/Medium contracts that are not escalated; Senior
  Counsel can decide anything.
"""

from .orm import ClauseFinding, Contract, ReviewerDecision, Review, User
from .scoring import risk_score, risk_tier

UPLOAD_ROLES = ("Requester", "Reviewer", "Admin")
REVIEW_VIEW_ROLES = ("Reviewer", "Counsel", "Admin")
PLAYBOOK_PUBLISH_ROLES = ("Counsel", "Admin")
AUDIT_ROLES = ("Counsel", "Admin")

QUEUE_CONTRACT_MANAGER = "contract_manager"
QUEUE_SENIOR_COUNSEL = "senior_counsel"


def route_after_ai(tier: str) -> tuple[str, str]:
    """(contract status, queue) once the AI review is ready."""
    if tier == "High":
        return "escalated", QUEUE_SENIOR_COUNSEL
    return "in_review", QUEUE_CONTRACT_MANAGER


def decide_block_reason(user: User, review: Review, contract: Contract) -> str | None:
    """Why this user may not decide on this review's findings, or None if they may."""
    if user.has_role("Counsel"):
        return None
    if user.has_role("Reviewer"):
        if review.risk_tier == "High":
            return "High-risk contracts are decided by Senior Counsel."
        if contract.status == "escalated":
            return "This contract was escalated to Senior Counsel."
        return None
    return "Only Reviewers and Senior Counsel can decide on findings."


def latest_decision(finding: ClauseFinding) -> ReviewerDecision | None:
    return finding.decisions[-1] if finding.decisions else None


def decision_state(finding: ClauseFinding) -> str:
    decision = latest_decision(finding)
    if decision is None:
        return "pending"
    return {"accept": "accepted", "override": "overridden", "escalate": "escalated"}[decision.action]


def effective_level(finding: ClauseFinding) -> str:
    decision = latest_decision(finding)
    if decision is not None and decision.action == "override" and decision.override_level:
        return decision.override_level
    return finding.deviation_level


def final_risk(review: Review) -> tuple[int | None, str | None]:
    """Risk recomputed from reviewer-adjusted levels. The AI's own score is never changed."""
    if review.status not in ("ready", "completed") or not review.findings:
        return None, None
    items = [(effective_level(f), f.weight) for f in review.findings]
    return risk_score(items), risk_tier(items)  # type: ignore[arg-type]


def undecided(review: Review) -> list[ClauseFinding]:
    return [f for f in review.findings if decision_state(f) not in ("accepted", "overridden")]
