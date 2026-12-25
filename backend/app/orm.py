"""Database tables (project document, Section 11, plus pages and the LLM cache).

Design notes
- reviews store playbook_version_id, model_version and prompt_versions, so any past
  result can be explained exactly as it was produced.
- audit_events is append-only: blocked here at the ORM level and by a database
  trigger created in the migration.
- document_versions keeps every negotiated draft (FR-15) without losing history.
"""

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    JSON,
    Boolean,
    Float,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    event,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base, UTCDateTime, utcnow


def new_id() -> uuid.UUID:
    return uuid.uuid4()


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=new_id)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(200))
    role: Mapped[str] = mapped_column(String(200), default="")  # comma-separated roles
    external_id: Mapped[str | None] = mapped_column(String(200), unique=True, nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)

    @property
    def roles(self) -> list[str]:
        return [r for r in self.role.split(",") if r]

    def has_role(self, *roles: str) -> bool:
        return any(r in self.roles for r in roles)


class PlaybookVersion(Base):
    __tablename__ = "playbook_versions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=new_id)
    version_label: Mapped[str] = mapped_column(String(50), unique=True)
    notes: Mapped[str] = mapped_column(Text, default="")
    published_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    published_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    is_current: Mapped[bool] = mapped_column(Boolean, default=False)

    clauses: Mapped[list["PlaybookClause"]] = relationship(
        back_populates="playbook_version", order_by="PlaybookClause.sort_order", cascade="all, delete-orphan"
    )
    publisher: Mapped[User | None] = relationship()


class PlaybookClause(Base):
    __tablename__ = "playbook_clauses"
    __table_args__ = (UniqueConstraint("playbook_version_id", "clause_code"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=new_id)
    playbook_version_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("playbook_versions.id"), index=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    clause_code: Mapped[str] = mapped_column(String(10))
    clause_name: Mapped[str] = mapped_column(String(200))
    weight: Mapped[int] = mapped_column(Integer)
    definition: Mapped[str] = mapped_column(Text)
    keywords: Mapped[list] = mapped_column(JSON, default=list)
    cuad_categories: Mapped[list] = mapped_column(JSON, default=list)
    preferred_position: Mapped[str] = mapped_column(Text)
    fallback_position: Mapped[str] = mapped_column(Text)
    red_flag: Mapped[str] = mapped_column(Text)
    when_missing: Mapped[str] = mapped_column(String(20), default="flag")

    playbook_version: Mapped[PlaybookVersion] = relationship(back_populates="clauses")


class Contract(Base):
    __tablename__ = "contracts"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=new_id)
    uploaded_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    supplier_name: Mapped[str] = mapped_column(String(200), index=True)
    contract_type: Mapped[str] = mapped_column(String(50))
    estimated_value: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    category: Mapped[str] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(20), index=True)
    queue: Mapped[str | None] = mapped_column(String(30), nullable=True)
    risk_tier: Mapped[str | None] = mapped_column(String(10), nullable=True)
    risk_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    outcome: Mapped[str | None] = mapped_column(String(20), nullable=True)
    outcome_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, onupdate=utcnow)

    uploader: Mapped[User] = relationship()
    versions: Mapped[list["DocumentVersion"]] = relationship(
        back_populates="contract", order_by="desc(DocumentVersion.version_no)", cascade="all, delete-orphan"
    )


class DocumentVersion(Base):
    __tablename__ = "document_versions"
    __table_args__ = (UniqueConstraint("contract_id", "version_no"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=new_id)
    contract_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("contracts.id"), index=True)
    version_no: Mapped[int] = mapped_column(Integer)
    filename: Mapped[str] = mapped_column(String(300))
    content_type: Mapped[str] = mapped_column(String(100), default="application/octet-stream")
    blob_path: Mapped[str] = mapped_column(String(500))
    sha256: Mapped[str] = mapped_column(String(64))
    size_bytes: Mapped[int] = mapped_column(Integer)
    page_count: Mapped[int] = mapped_column(Integer, default=0)
    uploaded_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    uploaded_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)

    contract: Mapped[Contract] = relationship(back_populates="versions")
    uploader: Mapped[User] = relationship()
    pages: Mapped[list["DocumentPage"]] = relationship(
        back_populates="document_version", order_by="DocumentPage.page_no", cascade="all, delete-orphan"
    )
    reviews: Mapped[list["Review"]] = relationship(
        back_populates="document_version", order_by="desc(Review.started_at)"
    )


class DocumentPage(Base):
    __tablename__ = "document_pages"
    __table_args__ = (UniqueConstraint("document_version_id", "page_no"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=new_id)
    document_version_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("document_versions.id"), index=True)
    page_no: Mapped[int] = mapped_column(Integer)
    text: Mapped[str] = mapped_column(Text)

    document_version: Mapped[DocumentVersion] = relationship(back_populates="pages")


class Review(Base):
    __tablename__ = "reviews"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=new_id)
    document_version_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("document_versions.id"), index=True)
    playbook_version_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("playbook_versions.id"), index=True)
    status: Mapped[str] = mapped_column(String(20), index=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    risk_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    risk_tier: Mapped[str | None] = mapped_column(String(10), nullable=True)
    engine: Mapped[str] = mapped_column(String(20))
    model_version: Mapped[str] = mapped_column(String(200))
    prompt_versions: Mapped[str] = mapped_column(String(200), default="")  # comma-separated
    started_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    first_opened_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    decided_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    outcome: Mapped[str | None] = mapped_column(String(20), nullable=True)
    outcome_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    document_version: Mapped[DocumentVersion] = relationship(back_populates="reviews")
    playbook_version: Mapped[PlaybookVersion] = relationship()
    decider: Mapped[User | None] = relationship()
    findings: Mapped[list["ClauseFinding"]] = relationship(back_populates="review", cascade="all, delete-orphan")


class ClauseFinding(Base):
    __tablename__ = "clause_findings"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=new_id)
    review_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("reviews.id"), index=True)
    playbook_clause_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("playbook_clauses.id"))
    clause_code: Mapped[str] = mapped_column(String(10))
    clause_name: Mapped[str] = mapped_column(String(200))
    weight: Mapped[int] = mapped_column(Integer)
    deviation_level: Mapped[str] = mapped_column(String(2))
    severity: Mapped[int] = mapped_column(Integer)
    rationale: Mapped[str] = mapped_column(Text)
    negotiation_point: Mapped[str] = mapped_column(Text, default="")
    source_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    page_no: Mapped[int | None] = mapped_column(Integer, nullable=True)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    needs_human_check: Mapped[bool] = mapped_column(Boolean, default=False)

    review: Mapped[Review] = relationship(back_populates="findings")
    playbook_clause: Mapped[PlaybookClause] = relationship()
    decisions: Mapped[list["ReviewerDecision"]] = relationship(
        back_populates="finding", order_by="ReviewerDecision.decided_at", cascade="all, delete-orphan"
    )


class ReviewerDecision(Base):
    __tablename__ = "reviewer_decisions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=new_id)
    clause_finding_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("clause_findings.id"), index=True)
    decided_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(String(20))
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    override_level: Mapped[str | None] = mapped_column(String(2), nullable=True)
    decided_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)

    finding: Mapped[ClauseFinding] = relationship(back_populates="decisions")
    decider: Mapped[User] = relationship()


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=new_id)
    user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    entity_type: Mapped[str] = mapped_column(String(30), index=True)
    entity_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    event_type: Mapped[str] = mapped_column(String(50))
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    occurred_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, index=True)

    user: Mapped[User | None] = relationship()


class LlmCache(Base):
    """Cached model replies keyed by a hash of (model, prompt, schema): re-runs cost nothing."""

    __tablename__ = "llm_cache"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    model: Mapped[str] = mapped_column(String(200))
    response: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)


class AppendOnlyError(RuntimeError):
    pass


@event.listens_for(AuditEvent, "before_update")
def _no_audit_update(*_args):
    raise AppendOnlyError("audit_events is append-only")


@event.listens_for(AuditEvent, "before_delete")
def _no_audit_delete(*_args):
    raise AppendOnlyError("audit_events is append-only")
