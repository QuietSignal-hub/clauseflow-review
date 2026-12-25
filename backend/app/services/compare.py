"""Compare a revised version's review with the previous version's (FR-15)."""

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..orm import DocumentVersion, Review
from ..schemas import CompareOut, CompareRow
from ..scoring import severity


def clause_sort_key(code: str) -> tuple[int, str]:
    digits = code[1:]
    return (int(digits) if digits.isdigit() else 999, code)


def previous_review(db: Session, review: Review) -> Review | None:
    version = review.document_version
    earlier = db.scalars(
        select(DocumentVersion)
        .where(DocumentVersion.contract_id == version.contract_id, DocumentVersion.version_no < version.version_no)
        .order_by(DocumentVersion.version_no.desc())
    )
    for candidate in earlier:
        for r in candidate.reviews:
            if r.status in ("ready", "completed"):
                return r
    return None


def compare(db: Session, review: Review) -> CompareOut:
    previous = previous_review(db, review)
    if previous is None:
        raise HTTPException(404, "There is no earlier reviewed version to compare with.")
    before = {f.clause_code: f for f in previous.findings}
    rows = []
    for finding in sorted(review.findings, key=lambda f: clause_sort_key(f.clause_code)):
        old = before.get(finding.clause_code)
        change = "unchanged"
        if old is not None:
            now_sev = severity(finding.deviation_level, finding.weight)  # type: ignore[arg-type]
            old_sev = severity(old.deviation_level, old.weight)  # type: ignore[arg-type]
            change = "improved" if now_sev < old_sev else "worsened" if now_sev > old_sev else "unchanged"
        rows.append(
            CompareRow(
                clause_code=finding.clause_code,
                clause_name=finding.clause_name,
                previous_level=old.deviation_level if old else None,  # type: ignore[arg-type]
                current_level=finding.deviation_level,  # type: ignore[arg-type]
                change=change,  # type: ignore[arg-type]
            )
        )
    return CompareOut(
        previous_review_id=previous.id, previous_version_no=previous.document_version.version_no, rows=rows
    )
