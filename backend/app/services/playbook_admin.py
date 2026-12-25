"""Publishing and listing playbook versions (FR-11, US-05)."""

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import audit, playbook
from ..orm import PlaybookVersion, Review, User
from ..schemas import PublishPlaybookIn


def list_versions(db: Session) -> list[tuple[PlaybookVersion, int]]:
    counts = dict(db.execute(select(Review.playbook_version_id, func.count()).group_by(Review.playbook_version_id)).all())
    versions = db.scalars(select(PlaybookVersion).order_by(PlaybookVersion.published_at.desc()))
    return [(v, counts.get(v.id, 0)) for v in versions]


def _changed_codes(current: PlaybookVersion | None, specs: list[playbook.PlaybookClause]) -> dict[str, list[str]]:
    if current is None:
        return {"added": [s.code for s in specs], "removed": [], "changed": []}
    before = {c.clause_code: playbook.to_spec(c).model_dump(exclude={"id"}) for c in current.clauses}
    after = {s.code: s.model_dump(exclude={"id"}) for s in specs}
    return {
        "added": sorted(set(after) - set(before)),
        "removed": sorted(set(before) - set(after)),
        "changed": sorted(code for code in set(after) & set(before) if after[code] != before[code]),
    }


def publish(db: Session, user: User, body: PublishPlaybookIn) -> PlaybookVersion:
    label = body.version_label.strip()
    if db.scalar(select(PlaybookVersion.id).where(PlaybookVersion.version_label == label)) is not None:
        raise HTTPException(409, f"Playbook version '{label}' already exists. Choose a new version label.")
    codes = [c.code.strip().upper() for c in body.clauses]
    duplicates = sorted({c for c in codes if codes.count(c) > 1})
    if duplicates:
        raise HTTPException(422, f"Duplicate clause codes: {', '.join(duplicates)}.")

    current = playbook.current_version(db)
    inherited = {c.clause_code: c.when_missing for c in current.clauses} if current else {}
    specs = [
        playbook.PlaybookClause(
            code=code,
            name=c.name,
            weight=c.weight,
            definition=c.definition,
            keywords=c.keywords,
            cuad_categories=c.cuad_categories,
            preferred=c.preferred,
            fallback=c.fallback,
            red_flag=c.red_flag,
            when_missing=c.when_missing or inherited.get(code, "flag"),
        )
        for code, c in zip(codes, body.clauses)
    ]
    changes = _changed_codes(current, specs)

    version = PlaybookVersion(
        version_label=label,
        notes=body.notes.strip(),
        published_by=user.id,
        publisher=user,
        is_current=True,
        clauses=[playbook.to_row(s, i) for i, s in enumerate(specs)],
    )
    if current is not None:
        current.is_current = False
    db.add(version)
    db.flush()
    audit.record(
        db,
        event_type="playbook.published",
        entity_type="playbook",
        entity_id=version.id,
        user=user,
        payload={"version_label": label, "previous_version": current.version_label if current else None,
                 "notes": version.notes, **changes},
    )
    db.commit()
    return version
