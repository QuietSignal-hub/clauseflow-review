"""The LLM engine path, using the offline fake provider (no network, no cost)."""

import json

import pytest
from conftest import HIGH_RISK, SAMPLES

from app.config import REPO_ROOT
from app.db import Base, make_engine, make_session_factory
from app.engine import llm_engine, review_pages
from app.llm import FakeProvider, LLMError
from app.llm.cache import CachedProvider
from app.parsing import Page, parse_document
from app.playbook import load_playbook_file

PLAYBOOK = load_playbook_file(REPO_ROOT / "playbook" / "playbook_v1.yaml")
C1 = next(c for c in PLAYBOOK.clauses if c.code == "C1")
CANNED = json.loads((SAMPLES / "fake_responses.json").read_text())
PROMPTS = REPO_ROOT / "prompts"


def engine_with(responses: dict) -> tuple:
    provider = FakeProvider(responses)
    return provider, llm_engine(provider, PROMPTS)


def test_sample_contract_flags_c1_red_flag():
    provider, engine = engine_with(CANNED)
    pages = parse_document(HIGH_RISK, (SAMPLES / HIGH_RISK).read_bytes())
    result = review_pages(pages, PLAYBOOK.clauses, engine)
    c1 = next(f for f in result.findings if f.clause.code == "C1")
    assert (c1.deviation_level, c1.verified, c1.page_no) == ("D3", True, 2)
    assert result.risk_tier == "High"
    assert engine.prompt_versions == ["extract_v1", "classify_v1"]
    assert "classify:C1" in provider.calls


def test_hallucinated_quote_is_rejected_and_never_classified():
    provider, engine = engine_with(CANNED)
    pages = [Page(1, "12. LIABILITY. In no event shall either party's aggregate liability exceed $10 million.")]
    finding = review_pages(pages, [C1], engine).findings[0]
    assert finding.deviation_level == "DM"
    assert finding.needs_human_check and not finding.verified
    assert provider.calls == ["extract:C1"]


def test_no_keyword_hit_means_no_model_call():
    provider, engine = engine_with(CANNED)
    finding = review_pages([Page(1, "This NDA covers confidential information only.")], [C1], engine).findings[0]
    assert finding.deviation_level == "DM"
    assert provider.calls == []


def test_low_confidence_is_flagged_for_human_check():
    low = {"C1": {**CANNED["C1"], "extract": {**CANNED["C1"]["extract"], "confidence": 0.4}}}
    _, engine = engine_with(low)
    pages = parse_document(HIGH_RISK, (SAMPLES / HIGH_RISK).read_bytes())
    finding = review_pages(pages, [C1], engine).findings[0]
    assert finding.verified and finding.needs_human_check


def test_schema_mismatch_raises():
    bad = {"C1": {**CANNED["C1"], "classify": {"deviation_level": "D9", "rationale": "?"}}}
    _, engine = engine_with(bad)
    pages = parse_document(HIGH_RISK, (SAMPLES / HIGH_RISK).read_bytes())
    with pytest.raises(LLMError):
        review_pages(pages, [C1], engine)


def test_prompts_render_with_playbook_values():
    provider = FakeProvider(CANNED)
    engine = llm_engine(provider, PROMPTS)
    system, user = engine.classifier.prompt.render(
        clause_name=C1.name, preferred=C1.preferred, fallback=C1.fallback, red_flag=C1.red_flag,
        page_no=2, source_text="quoted text",
    )
    assert "Northfield is the BUYER" in system
    assert C1.red_flag.strip() in user and "page 2" in user


def test_cached_provider_reuses_answers(tmp_path):
    engine = make_engine(f"sqlite:///{tmp_path / 'cache.db'}")
    Base.metadata.create_all(engine)
    inner = FakeProvider(CANNED)
    cached = CachedProvider(inner, make_session_factory(engine))
    first = cached.complete_json("sys", "user", schema={"type": "object"}, task="extract:C1")
    second = cached.complete_json("sys", "user", schema={"type": "object"}, task="extract:C1")
    assert first == second
    assert inner.calls == ["extract:C1"] and cached.hits == 1
