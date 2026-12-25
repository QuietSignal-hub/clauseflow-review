"""Running the AI review for a document version, in the background (FR-03 to FR-07, FR-10)."""

import logging
import threading
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import audit, playbook, policy
from ..context import AppContext
from ..db import utcnow
from ..engine import review_pages
from ..ocr import ocr_pdf
from ..orm import ClauseFinding, DocumentPage, DocumentVersion, Review, User
from ..parsing import Page

log = logging.getLogger(__name__)


def start_review(db: Session, ctx: AppContext, version: DocumentVersion, user: User | None) -> Review:
    """Creates the review row (status processing). The caller commits, then schedules run_review."""
    current = playbook.current_version(db)
    if current is None:
        raise RuntimeError("No playbook version exists.")
    contract = version.contract
    contract.status, contract.queue = "processing", None
    contract.risk_tier = contract.risk_score = None
    contract.outcome = contract.outcome_notes = None

    review = Review(
        document_version=version,
        playbook_version=current,
        status="processing",
        engine="pending",
        model_version="pending",
    )
    try:
        engine = ctx.review_engine
        review.engine, review.model_version = engine.name, engine.model_version
        review.prompt_versions = ",".join(engine.prompt_versions)
    except Exception as exc:  # e.g. provider misconfigured: record it; run_review reports the failure
        review.error = f"Review engine could not start: {exc}"
    db.add(review)
    db.flush()
    audit.record(
        db,
        event_type="review.started",
        entity_type="review",
        entity_id=review.id,
        user=user,
        payload={"contract_id": contract.id, "version_no": version.version_no,
                 "playbook_version": current.version_label, "engine": review.engine,
                 "model_version": review.model_version},
    )
    return review


def _load_pages(db: Session, ctx: AppContext, version: DocumentVersion) -> list[Page]:
    pages = [Page(p.page_no, p.text) for p in version.pages]
    if pages:
        return pages
    # Scanned PDF accepted at upload because OCR is configured: run OCR now.
    data = ctx.storage.load(version.blob_path)
    pages = ocr_pdf(data, ctx.settings.azure_docintel_endpoint, ctx.settings.azure_docintel_key)
    if len(pages) > ctx.settings.max_pages:
        raise ValueError(f"The document has {len(pages)} pages; the limit is {ctx.settings.max_pages}.")
    if not any(p.text.strip() for p in pages):
        raise ValueError("OCR found no text in the document.")
    version.pages = [DocumentPage(page_no=p.page_no, text=p.text) for p in pages]
    version.page_count = len(pages)
    db.flush()
    return pages


def run_review(ctx: AppContext, review_id: uuid.UUID) -> None:
    """Background job: extract, verify, classify and score every playbook clause."""
    with ctx.session() as db:
        review = db.get(Review, review_id)
        if review is None or review.status != "processing":
            return
        version = review.document_version
        contract = version.contract
        try:
            if review.error:
                raise RuntimeError(review.error)
            engine = ctx.review_engine
            pages = _load_pages(db, ctx, version)
            clause_rows = review.playbook_version.clauses
            result = review_pages(
                pages,
                [playbook.to_spec(c) for c in clause_rows],
                engine,
                workers=ctx.settings.review_workers,
                low_confidence_threshold=ctx.settings.low_confidence_threshold,
            )
            rows_by_id = {c.id: c for c in clause_rows}
            for f in result.findings:
                assert f.clause.id is not None
                finding = ClauseFinding(
                    playbook_clause=rows_by_id[f.clause.id],
                    clause_code=f.clause.code,
                    clause_name=f.clause.name,
                    weight=f.clause.weight,
                    deviation_level=f.deviation_level,
                    severity=f.severity,
                    rationale=f.rationale,
                    negotiation_point=f.negotiation_point,
                    source_text=f.source_text,
                    page_no=f.page_no,
                    confidence=f.confidence,
                    verified=f.verified,
                    needs_human_check=f.needs_human_check,
                )
                review.findings.append(finding)
                db.flush()
                audit.record(
                    db,
                    event_type="review.ai_finding",
                    entity_type="finding",
                    entity_id=finding.id,
                    payload={"review_id": review.id, "clause_code": f.clause.code, "deviation_level": f.deviation_level,
                             "confidence": f.confidence, "verified": f.verified,
                             "needs_human_check": f.needs_human_check, "page_no": f.page_no,
                             "model_version": review.model_version, "prompt_versions": review.prompt_versions},
                )
            review.risk_score, review.risk_tier = result.risk_score, result.risk_tier
            review.status, review.completed_at = "ready", utcnow()
            contract.risk_score, contract.risk_tier = result.risk_score, result.risk_tier
            contract.status, contract.queue = policy.route_after_ai(result.risk_tier)
            audit.record(
                db,
                event_type="review.ready",
                entity_type="review",
                entity_id=review.id,
                payload={"risk_score": result.risk_score, "risk_tier": result.risk_tier, "queue": contract.queue},
            )
            db.commit()
        except Exception as exc:
            log.exception("Review %s failed", review_id)
            db.rollback()
            review = db.get(Review, review_id)
            if review is None:
                return
            contract = review.document_version.contract
            review.status, review.error, review.completed_at = "failed", str(exc)[:2000], utcnow()
            contract.status, contract.queue = "failed", None
            audit.record(db, event_type="review.failed", entity_type="review", entity_id=review.id,
                         payload={"error": str(exc)[:500]})
            db.commit()


def resume_interrupted(ctx: AppContext) -> None:
    """Re-run reviews left in 'processing' by a restart (Azure scales the app to zero when idle)."""
    with ctx.session() as db:
        ids = list(db.scalars(select(Review.id).where(Review.status == "processing")))
    if not ids:
        return

    def _work() -> None:
        for review_id in ids:
            run_review(ctx, review_id)

    threading.Thread(target=_work, name="resume-reviews", daemon=True).start()
