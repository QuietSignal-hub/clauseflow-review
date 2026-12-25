"""Dashboard metrics (FR-14). Power BI reads the same data through SQL views (see migrations)."""

from collections import Counter
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import policy
from ..orm import ClauseFinding, Contract, Review
from ..schemas import ClauseCount, DashboardOut, DashboardTotals, StatusCount, TierCount, WeekCount
from .compare import clause_sort_key

STATUS_ORDER = ["processing", "in_review", "escalated", "negotiate", "approved", "failed"]


def dashboard(db: Session) -> DashboardOut:
    contracts = list(db.scalars(select(Contract)))
    statuses = Counter(c.status for c in contracts)
    tiers = Counter(c.risk_tier for c in contracts if c.risk_tier)

    # Most frequent deviations, using each contract's latest finished review and reviewer-adjusted levels.
    deviation_counts: Counter = Counter()
    names: dict[str, str] = {}
    for contract in contracts:
        if not contract.versions or not contract.versions[0].reviews:
            continue
        review = contract.versions[0].reviews[0]
        if review.status not in ("ready", "completed"):
            continue
        for f in review.findings:
            names[f.clause_code] = f.clause_name
            if policy.effective_level(f) in ("D2", "D3", "DM"):
                deviation_counts[f.clause_code] += 1
    top = sorted(deviation_counts.items(), key=lambda kv: (-kv[1], clause_sort_key(kv[0])))[:10]

    completed = list(db.scalars(select(Review).where(Review.status == "completed")))
    durations = [
        (r.decided_at - r.first_opened_at).total_seconds() / 60
        for r in completed
        if r.first_opened_at and r.decided_at and r.decided_at >= r.first_opened_at
    ]

    accepted = overridden = 0
    for finding in db.scalars(select(ClauseFinding).where(ClauseFinding.decisions.any())):
        state = policy.decision_state(finding)
        accepted += state == "accepted"
        overridden += state == "overridden"

    weeks: Counter = Counter()
    for started_at in db.scalars(select(Review.started_at)):
        monday = (started_at - timedelta(days=started_at.weekday())).date()
        weeks[monday.isoformat()] += 1

    return DashboardOut(
        totals=DashboardTotals(
            contracts=len(contracts),
            awaiting_review=statuses["in_review"] + statuses["escalated"],
            escalated=statuses["escalated"],
            completed=statuses["approved"] + statuses["negotiate"],
        ),
        by_tier=[TierCount(tier=t, count=tiers[t]) for t in ("Low", "Medium", "High")],
        by_status=[StatusCount(status=s, count=statuses[s]) for s in STATUS_ORDER if statuses[s]],
        top_deviations=[ClauseCount(clause_code=c, clause_name=names[c], count=n) for c, n in top],
        avg_review_minutes=round(sum(durations) / len(durations), 1) if durations else None,
        ai_agreement_rate=round(accepted / (accepted + overridden), 3) if accepted + overridden else None,
        reviews_by_week=[WeekCount(week_start=w, count=n) for w, n in sorted(weeks.items())[-12:]],
    )
