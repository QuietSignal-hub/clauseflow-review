"""Database rows -> API response objects (shapes in docs/design/api-contract.md)."""

from . import policy, schemas
from .orm import AuditEvent, ClauseFinding, Contract, DocumentVersion, PlaybookVersion, Review, User


def user_out(user: User) -> schemas.UserOut:
    return schemas.UserOut(id=user.id, email=user.email, display_name=user.display_name, roles=user.roles)


def _latest_review(version: DocumentVersion) -> Review | None:
    return version.reviews[0] if version.reviews else None


def contract_summary(contract: Contract) -> schemas.ContractSummary:
    latest = contract.versions[0] if contract.versions else None
    review = _latest_review(latest) if latest else None
    return schemas.ContractSummary(
        id=contract.id,
        supplier_name=contract.supplier_name,
        contract_type=contract.contract_type,
        estimated_value=float(contract.estimated_value) if contract.estimated_value is not None else None,
        category=contract.category,
        status=contract.status,
        queue=contract.queue,
        risk_tier=contract.risk_tier,  # type: ignore[arg-type]
        risk_score=contract.risk_score,
        latest_version_no=latest.version_no if latest else 0,
        latest_review_id=review.id if review else None,
        outcome=contract.outcome,
        uploaded_by=user_out(contract.uploader),
        created_at=contract.created_at,
        updated_at=contract.updated_at,
    )


def contract_detail(contract: Contract) -> schemas.ContractDetail:
    versions = []
    for version in contract.versions:
        review = _latest_review(version)
        versions.append(
            schemas.DocumentVersionOut(
                id=version.id,
                version_no=version.version_no,
                filename=version.filename,
                page_count=version.page_count,
                size_bytes=version.size_bytes,
                sha256=version.sha256,
                uploaded_at=version.uploaded_at,
                uploaded_by=user_out(version.uploader),
                review=schemas.ReviewBrief(
                    id=review.id,
                    status=review.status,
                    risk_tier=review.risk_tier,  # type: ignore[arg-type]
                    risk_score=review.risk_score,
                    error=review.error,
                )
                if review
                else None,
            )
        )
    return schemas.ContractDetail(
        **contract_summary(contract).model_dump(), outcome_notes=contract.outcome_notes, versions=versions
    )


def finding_out(finding: ClauseFinding) -> schemas.FindingOut:
    rule = finding.playbook_clause
    return schemas.FindingOut(
        id=finding.id,
        clause_code=finding.clause_code,
        clause_name=finding.clause_name,
        weight=finding.weight,
        deviation_level=finding.deviation_level,  # type: ignore[arg-type]
        severity=finding.severity,
        rationale=finding.rationale,
        negotiation_point=finding.negotiation_point or "",
        source_text=finding.source_text,
        page_no=finding.page_no,
        confidence=finding.confidence,
        verified=finding.verified,
        needs_human_check=finding.needs_human_check,
        playbook_rule=schemas.PlaybookRule(
            preferred=rule.preferred_position, fallback=rule.fallback_position, red_flag=rule.red_flag
        ),
        decision_state=policy.decision_state(finding),  # type: ignore[arg-type]
        effective_level=policy.effective_level(finding),  # type: ignore[arg-type]
        decisions=[
            schemas.DecisionOut(
                id=d.id,
                action=d.action,  # type: ignore[arg-type]
                reason=d.reason,
                override_level=d.override_level,  # type: ignore[arg-type]
                decided_by=user_out(d.decider),
                decided_at=d.decided_at,
            )
            for d in finding.decisions
        ],
    )


def sorted_findings(review: Review) -> list[ClauseFinding]:
    return sorted(review.findings, key=lambda f: (-f.severity, -f.weight, f.clause_code))


def review_out(review: Review, user: User, has_previous_version: bool) -> schemas.ReviewOut:
    version = review.document_version
    contract = version.contract
    final_score, final_tier = policy.final_risk(review)
    may_decide = review.status == "ready" and policy.decide_block_reason(user, review, contract) is None
    return schemas.ReviewOut(
        id=review.id,
        contract_id=contract.id,
        document_version_id=version.id,
        version_no=version.version_no,
        supplier_name=contract.supplier_name,
        contract_type=contract.contract_type,
        contract_status=contract.status,
        status=review.status,  # type: ignore[arg-type]
        error=review.error,
        risk_score=review.risk_score,
        risk_tier=review.risk_tier,  # type: ignore[arg-type]
        final_risk_score=final_score,
        final_risk_tier=final_tier,  # type: ignore[arg-type]
        engine=review.engine,
        model_version=review.model_version,
        prompt_versions=[p for p in review.prompt_versions.split(",") if p],
        playbook_version=review.playbook_version.version_label,
        page_count=version.page_count,
        started_at=review.started_at,
        completed_at=review.completed_at,
        first_opened_at=review.first_opened_at,
        decided_at=review.decided_at,
        outcome=review.outcome,  # type: ignore[arg-type]
        outcome_notes=review.outcome_notes,
        decided_by=user_out(review.decider) if review.decider else None,
        has_previous_version=has_previous_version,
        permissions=schemas.ReviewPermissions(
            can_decide=may_decide,
            can_complete=may_decide and not policy.undecided(review),
            can_export=user.has_role(*policy.REVIEW_VIEW_ROLES) and review.status in ("ready", "completed"),
        ),
        findings=[finding_out(f) for f in sorted_findings(review)],
    )


def playbook_out(version: PlaybookVersion) -> schemas.PlaybookOut:
    return schemas.PlaybookOut(
        id=version.id,
        version_label=version.version_label,
        notes=version.notes,
        published_at=version.published_at,
        published_by=user_out(version.publisher) if version.publisher else None,
        is_current=version.is_current,
        clauses=[
            schemas.PlaybookClauseOut(
                id=c.id,
                code=c.clause_code,
                name=c.clause_name,
                weight=c.weight,
                definition=c.definition,
                keywords=list(c.keywords or []),
                cuad_categories=list(c.cuad_categories or []),
                preferred=c.preferred_position,
                fallback=c.fallback_position,
                red_flag=c.red_flag,
                when_missing=c.when_missing,  # type: ignore[arg-type]
            )
            for c in version.clauses
        ],
    )


def playbook_summary(version: PlaybookVersion, review_count: int) -> schemas.PlaybookVersionSummary:
    return schemas.PlaybookVersionSummary(
        id=version.id,
        version_label=version.version_label,
        notes=version.notes,
        published_at=version.published_at,
        published_by=user_out(version.publisher) if version.publisher else None,
        is_current=version.is_current,
        clause_count=len(version.clauses),
        review_count=review_count,
    )


def audit_out(event: AuditEvent) -> schemas.AuditEventOut:
    return schemas.AuditEventOut(
        id=event.id,
        occurred_at=event.occurred_at,
        user=user_out(event.user) if event.user else None,
        entity_type=event.entity_type,
        entity_id=event.entity_id,
        event_type=event.event_type,
        payload=event.payload or {},
    )
