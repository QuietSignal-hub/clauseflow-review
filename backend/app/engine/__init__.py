"""Builds the review engine named by LLM_PROVIDER."""

from sqlalchemy.orm import sessionmaker

from ..config import Settings
from ..llm import build_provider
from ..llm.cache import CachedProvider
from .baseline import BASELINE_VERSION, BaselineClassifier, BaselineExtractor
from .llm_engine import llm_engine
from .pipeline import extract_clause, review_clause, review_pages
from .types import ReviewEngine


def baseline_engine() -> ReviewEngine:
    return ReviewEngine(
        name="baseline",
        model_version=BASELINE_VERSION,
        prompt_versions=[],
        extractor=BaselineExtractor(),
        classifier=BaselineClassifier(),
    )


def build_review_engine(settings: Settings, session_factory: sessionmaker | None = None) -> ReviewEngine:
    if settings.llm_provider == "baseline":
        return baseline_engine()
    provider = build_provider(settings)
    if settings.llm_cache_enabled and session_factory is not None and settings.llm_provider != "fake":
        provider = CachedProvider(provider, session_factory)
    return llm_engine(provider, settings.prompts_dir)


__all__ = [
    "ReviewEngine",
    "baseline_engine",
    "build_review_engine",
    "extract_clause",
    "llm_engine",
    "review_clause",
    "review_pages",
]
