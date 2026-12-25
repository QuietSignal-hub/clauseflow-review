"""The review pipeline (project document, Section 12.1). For each playbook clause:

    locate (BM25, no AI) -> extract -> verify (code) -> classify -> score (code)

Clauses are independent, so they run in parallel threads. If any clause fails (for example
the model provider is unreachable), the whole review fails rather than showing a partial,
misleading report.
"""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Literal

from ..parsing import Chunk, Page, chunk_pages
from ..playbook import PlaybookClause
from ..retrieval import rank_chunks
from ..scoring import risk_score, risk_tier, severity
from ..verify import locate_verbatim
from .types import ExtractionOutput, FindingResult, PipelineResult, ReviewEngine


@dataclass
class ExtractionAttempt:
    status: Literal["no_candidates", "not_found", "unverified", "verified"]
    output: ExtractionOutput | None = None
    page_no: int | None = None


def extract_clause(
    clause: PlaybookClause, pages: list[Page], chunks: list[Chunk], engine: ReviewEngine
) -> ExtractionAttempt:
    # 1. Locate: cheap keyword ranking. No hits -> skip the model entirely.
    candidates = rank_chunks(chunks, clause.keywords)
    if not candidates:
        return ExtractionAttempt("no_candidates")
    # 2. Extract.
    output = engine.extractor.extract(clause, candidates)
    if not output.found or not output.source_text.strip():
        return ExtractionAttempt("not_found", output)
    # 3. Verify: the quote must really exist in the document. The page number comes from
    #    our own search, never from the model's claim.
    page_no = locate_verbatim(output.source_text, pages)
    if page_no is None:
        return ExtractionAttempt("unverified", output)
    return ExtractionAttempt("verified", output, page_no)


def _missing(clause: PlaybookClause, rationale: str, *, needs_human_check: bool = False, **extra) -> FindingResult:
    if clause.when_missing == "compliant" and not needs_human_check:
        return FindingResult(
            clause=clause,
            deviation_level="D0",
            severity=severity("D0", clause.weight),
            rationale=f"{rationale} Its absence matches the preferred position: {clause.preferred.strip()}",
            **extra,
        )
    return FindingResult(
        clause=clause,
        deviation_level="DM",
        severity=severity("DM", clause.weight),
        rationale=rationale,
        negotiation_point=f"Ask the supplier to add a clause matching: {clause.preferred.strip()}",
        needs_human_check=needs_human_check,
        **extra,
    )


def review_clause(
    clause: PlaybookClause,
    pages: list[Page],
    chunks: list[Chunk],
    engine: ReviewEngine,
    low_confidence_threshold: float = 0.6,
) -> FindingResult:
    attempt = extract_clause(clause, pages, chunks, engine)
    if attempt.status == "no_candidates":
        return _missing(clause, "No passage in the contract matched this clause type.")
    if attempt.status == "not_found":
        return _missing(clause, "The clause was not found in the most relevant passages.")
    output = attempt.output
    assert output is not None
    if attempt.status == "unverified":
        return _missing(
            clause,
            "The extracted quote could not be found word for word in the contract, so it was rejected.",
            needs_human_check=True,
            source_text=output.source_text,
            confidence=output.confidence,
        )

    # 4. Classify against the playbook.
    assert attempt.page_no is not None
    result = engine.classifier.classify(clause, output.source_text, attempt.page_no)
    return FindingResult(
        clause=clause,
        deviation_level=result.deviation_level,
        severity=severity(result.deviation_level, clause.weight),
        rationale=result.rationale,
        negotiation_point=result.negotiation_point if result.deviation_level != "D0" else "",
        source_text=output.source_text,
        page_no=attempt.page_no,
        confidence=output.confidence,
        verified=True,
        needs_human_check=output.confidence < low_confidence_threshold,
    )


def review_pages(
    pages: list[Page],
    clauses: list[PlaybookClause],
    engine: ReviewEngine,
    *,
    workers: int = 4,
    low_confidence_threshold: float = 0.6,
) -> PipelineResult:
    chunks = chunk_pages(pages)
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        findings = list(
            pool.map(lambda c: review_clause(c, pages, chunks, engine, low_confidence_threshold), clauses)
        )
    # 5. Score deterministically in code (ADR-04).
    items = [(f.deviation_level, f.clause.weight) for f in findings]
    return PipelineResult(findings=findings, risk_score=risk_score(items), risk_tier=risk_tier(items))
