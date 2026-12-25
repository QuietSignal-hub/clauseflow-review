"""The clause playbook: loaded from YAML, stored and versioned in the database.

ADR-03: the playbook is data, not code. Legal edits positions in the app (or YAML for the
first version); every review records the playbook version it used.
"""

import uuid
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import orm


class PlaybookClause(BaseModel):
    """One clause rule, independent of where it came from (YAML file or database row)."""

    id: uuid.UUID | None = None
    code: str
    name: str
    weight: int = Field(ge=1, le=5)
    cuad_categories: list[str] = []
    definition: str
    keywords: list[str]
    preferred: str
    fallback: str
    red_flag: str
    when_missing: Literal["flag", "compliant"] = "flag"


class Playbook(BaseModel):
    version: str
    clauses: list[PlaybookClause]


def load_playbook_file(path: Path) -> Playbook:
    with path.open() as f:
        return Playbook.model_validate(yaml.safe_load(f))


def to_spec(row: orm.PlaybookClause) -> PlaybookClause:
    return PlaybookClause(
        id=row.id,
        code=row.clause_code,
        name=row.clause_name,
        weight=row.weight,
        cuad_categories=list(row.cuad_categories or []),
        definition=row.definition,
        keywords=list(row.keywords or []),
        preferred=row.preferred_position,
        fallback=row.fallback_position,
        red_flag=row.red_flag,
        when_missing=row.when_missing,  # type: ignore[arg-type]
    )


def to_row(spec: PlaybookClause, sort_order: int) -> orm.PlaybookClause:
    return orm.PlaybookClause(
        sort_order=sort_order,
        clause_code=spec.code,
        clause_name=spec.name.strip(),
        weight=spec.weight,
        definition=spec.definition.strip(),
        keywords=[k.strip() for k in spec.keywords if k.strip()],
        cuad_categories=[c.strip() for c in spec.cuad_categories if c.strip()],
        preferred_position=spec.preferred.strip(),
        fallback_position=spec.fallback.strip(),
        red_flag=spec.red_flag.strip(),
        when_missing=spec.when_missing,
    )


def current_version(db: Session) -> orm.PlaybookVersion | None:
    return db.scalar(select(orm.PlaybookVersion).where(orm.PlaybookVersion.is_current.is_(True)))


def seed_from_file(db: Session, path: Path) -> None:
    """First start: load playbook v1.0 from YAML. Does nothing if any version exists."""
    if db.scalar(select(orm.PlaybookVersion.id).limit(1)) is not None:
        return
    playbook = load_playbook_file(path)
    version = orm.PlaybookVersion(
        version_label=playbook.version,
        notes=f"Initial playbook, seeded from {path.name}.",
        is_current=True,
        clauses=[to_row(c, i) for i, c in enumerate(playbook.clauses)],
    )
    db.add(version)
    db.commit()
