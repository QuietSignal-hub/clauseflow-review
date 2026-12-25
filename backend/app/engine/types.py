"""Shared shapes for the review engines and pipeline."""

from dataclasses import dataclass
from typing import Literal, Protocol

from pydantic import BaseModel, field_validator

from ..parsing import Chunk
from ..playbook import PlaybookClause
from ..scoring import DeviationLevel, RiskTier


class ExtractionOutput(BaseModel):
    """What an extractor returns for one clause (project document, Section 12.2)."""

    found: bool
    source_text: str = ""
    confidence: float = 0.0

    @field_validator("confidence")
    @classmethod
    def _clamp(cls, value: float) -> float:
        if 1 < value <= 100:  # tolerate "85" meaning 85%
            value = value / 100
        return max(0.0, min(1.0, value))


class ClassificationOutput(BaseModel):
    """What a classifier returns for one clause (Section 12.3)."""

    deviation_level: Literal["D0", "D1", "D2", "D3"]
    rationale: str
    negotiation_point: str = ""


class Extractor(Protocol):
    def extract(self, clause: PlaybookClause, candidates: list[Chunk]) -> ExtractionOutput: ...


class Classifier(Protocol):
    def classify(self, clause: PlaybookClause, source_text: str, page_no: int) -> ClassificationOutput: ...


@dataclass
class ReviewEngine:
    name: Literal["llm", "baseline"]
    model_version: str
    prompt_versions: list[str]
    extractor: Extractor
    classifier: Classifier


@dataclass
class FindingResult:
    clause: PlaybookClause
    deviation_level: DeviationLevel
    severity: int
    rationale: str
    negotiation_point: str = ""
    source_text: str | None = None
    page_no: int | None = None
    confidence: float | None = None
    verified: bool = False
    needs_human_check: bool = False


@dataclass
class PipelineResult:
    findings: list[FindingResult]
    risk_score: int
    risk_tier: RiskTier
