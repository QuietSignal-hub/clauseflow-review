"""API request and response shapes. Mirrors docs/design/api-contract.md exactly."""

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

DeviationLevelT = Literal["D0", "D1", "D2", "D3", "DM"]
RiskTierT = Literal["Low", "Medium", "High"]


class UserOut(BaseModel):
    id: uuid.UUID
    email: str
    display_name: str
    roles: list[str]


class EntraConfig(BaseModel):
    tenant_id: str
    client_id: str
    api_scope: str


class ConfigOut(BaseModel):
    app_version: str
    auth_mode: Literal["demo", "entra"]
    llm_provider: str
    engine_label: str
    entra: EntraConfig | None
    max_upload_mb: int
    max_pages: int
    contract_types: list[str]
    categories: list[str]


class ReviewBrief(BaseModel):
    id: uuid.UUID
    status: str
    risk_tier: RiskTierT | None
    risk_score: int | None
    error: str | None


class DocumentVersionOut(BaseModel):
    id: uuid.UUID
    version_no: int
    filename: str
    page_count: int
    size_bytes: int
    sha256: str
    uploaded_at: datetime
    uploaded_by: UserOut
    review: ReviewBrief | None


class ContractSummary(BaseModel):
    id: uuid.UUID
    supplier_name: str
    contract_type: str
    estimated_value: float | None
    category: str
    status: str
    queue: str | None
    risk_tier: RiskTierT | None
    risk_score: int | None
    latest_version_no: int
    latest_review_id: uuid.UUID | None
    outcome: str | None
    uploaded_by: UserOut
    created_at: datetime
    updated_at: datetime


class ContractDetail(ContractSummary):
    outcome_notes: str | None
    versions: list[DocumentVersionOut]


class PlaybookRule(BaseModel):
    preferred: str
    fallback: str
    red_flag: str


class DecisionOut(BaseModel):
    id: uuid.UUID
    action: Literal["accept", "override", "escalate"]
    reason: str | None
    override_level: DeviationLevelT | None
    decided_by: UserOut
    decided_at: datetime


class FindingOut(BaseModel):
    id: uuid.UUID
    clause_code: str
    clause_name: str
    weight: int
    deviation_level: DeviationLevelT
    severity: int
    rationale: str
    negotiation_point: str
    source_text: str | None
    page_no: int | None
    confidence: float | None
    verified: bool
    needs_human_check: bool
    playbook_rule: PlaybookRule
    decision_state: Literal["pending", "accepted", "overridden", "escalated"]
    effective_level: DeviationLevelT
    decisions: list[DecisionOut]


class ReviewPermissions(BaseModel):
    can_decide: bool
    can_complete: bool
    can_export: bool


class ReviewOut(BaseModel):
    id: uuid.UUID
    contract_id: uuid.UUID
    document_version_id: uuid.UUID
    version_no: int
    supplier_name: str
    contract_type: str
    contract_status: str
    status: Literal["processing", "ready", "failed", "completed"]
    error: str | None
    risk_score: int | None
    risk_tier: RiskTierT | None
    final_risk_score: int | None
    final_risk_tier: RiskTierT | None
    engine: str
    model_version: str
    prompt_versions: list[str]
    playbook_version: str
    page_count: int
    started_at: datetime
    completed_at: datetime | None
    first_opened_at: datetime | None
    decided_at: datetime | None
    outcome: Literal["approve", "negotiate"] | None
    outcome_notes: str | None
    decided_by: UserOut | None
    has_previous_version: bool
    permissions: ReviewPermissions
    findings: list[FindingOut]


class PageOut(BaseModel):
    page_no: int
    text: str


class PagesOut(BaseModel):
    pages: list[PageOut]


class CompareRow(BaseModel):
    clause_code: str
    clause_name: str
    previous_level: DeviationLevelT | None
    current_level: DeviationLevelT
    change: Literal["improved", "worsened", "unchanged"]


class CompareOut(BaseModel):
    previous_review_id: uuid.UUID
    previous_version_no: int
    rows: list[CompareRow]


class DecisionIn(BaseModel):
    action: Literal["accept", "override", "escalate"]
    reason: str | None = Field(default=None, max_length=2000)
    override_level: DeviationLevelT | None = None


class CompleteIn(BaseModel):
    outcome: Literal["approve", "negotiate"]
    notes: str | None = Field(default=None, max_length=4000)


class PlaybookClauseIn(BaseModel):
    code: str = Field(min_length=1, max_length=10)
    name: str = Field(min_length=1, max_length=200)
    weight: int = Field(ge=1, le=5)
    definition: str = Field(min_length=1)
    keywords: list[str] = Field(min_length=1)
    cuad_categories: list[str] = []
    preferred: str = Field(min_length=1)
    fallback: str = Field(min_length=1)
    red_flag: str = Field(min_length=1)
    when_missing: Literal["flag", "compliant"] | None = None  # None = keep the current version's setting


class PlaybookClauseOut(BaseModel):
    id: uuid.UUID
    code: str
    name: str
    weight: int
    definition: str
    keywords: list[str]
    cuad_categories: list[str]
    preferred: str
    fallback: str
    red_flag: str
    when_missing: Literal["flag", "compliant"]


class PlaybookOut(BaseModel):
    id: uuid.UUID
    version_label: str
    notes: str
    published_at: datetime
    published_by: UserOut | None
    is_current: bool
    clauses: list[PlaybookClauseOut]


class PlaybookVersionSummary(BaseModel):
    id: uuid.UUID
    version_label: str
    notes: str
    published_at: datetime
    published_by: UserOut | None
    is_current: bool
    clause_count: int
    review_count: int


class PublishPlaybookIn(BaseModel):
    version_label: str = Field(min_length=1, max_length=50)
    notes: str = Field(default="", max_length=2000)
    clauses: list[PlaybookClauseIn] = Field(min_length=1)


class AuditEventOut(BaseModel):
    id: uuid.UUID
    occurred_at: datetime
    user: UserOut | None
    entity_type: str
    entity_id: uuid.UUID
    event_type: str
    payload: dict[str, Any]


class DashboardTotals(BaseModel):
    contracts: int
    awaiting_review: int
    escalated: int
    completed: int


class TierCount(BaseModel):
    tier: RiskTierT
    count: int


class StatusCount(BaseModel):
    status: str
    count: int


class ClauseCount(BaseModel):
    clause_code: str
    clause_name: str
    count: int


class WeekCount(BaseModel):
    week_start: str
    count: int


class DashboardOut(BaseModel):
    totals: DashboardTotals
    by_tier: list[TierCount]
    by_status: list[StatusCount]
    top_deviations: list[ClauseCount]
    avg_review_minutes: float | None
    ai_agreement_rate: float | None
    reviews_by_week: list[WeekCount]
