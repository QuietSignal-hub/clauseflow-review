"""Rules baseline: helpers, every clause rule, and the three sample contracts end to end."""

import pytest
from conftest import HIGH_RISK, LOW_RISK, MEDIUM_RISK, SAMPLES

from app.config import REPO_ROOT
from app.engine import baseline_engine, review_pages
from app.engine.baseline import RULES, BaselineClassifier, BaselineExtractor, amounts, durations, sentence_spans
from app.parsing import Chunk, parse_document
from app.playbook import load_playbook_file

PLAYBOOK = load_playbook_file(REPO_ROOT / "playbook" / "playbook_v1.yaml")
CLAUSES = {c.code: c for c in PLAYBOOK.clauses}


@pytest.mark.parametrize(
    "text,unit,expected",
    [
        ("three (3) months", "month", [3]),
        ("twelve (12) months", "month", [12]),
        ("for 24 months from delivery", "month", [24]),
        ("twenty-four months", "month", [24]),
        ("a 1-year renewal term", "year", [1]),
        ("sixty (60) days' prior written notice", "day", [60]),
        ("thirty calendar days", "day", [30]),
        ("the months ahead", "month", []),
    ],
)
def test_durations(text, unit, expected):
    assert durations(text, unit) == expected


@pytest.mark.parametrize(
    "text,expected",
    [
        ("One Million Dollars ($1,000,000)", [1_000_000, 1_000_000]),
        ("$5 million per occurrence", [5_000_000]),
        ("at least $3,000,000", [3_000_000]),
        ("no amounts here", []),
    ],
)
def test_amounts(text, expected):
    assert amounts(text) == expected


def test_sentence_spans_are_verbatim_slices():
    text = "1. TERM\n1.1 The term is one year. 1.2 It renews.\n\nShort.\n2.1 Another full sentence here."
    for start, end in sentence_spans(text):
        assert text[start:end].strip() == text[start:end]
    assert any("The term is one year." in text[a:b] for a, b in sentence_spans(text))


CASES = [
    ("C1", "In no event shall supplier's aggregate liability exceed fees paid in the three (3) months before the claim.", "D3"),
    ("C1", "Each party's aggregate liability shall not exceed the fees paid in the twelve (12) months preceding the claim.", "D0"),
    ("C1", "Supplier's liability shall not exceed the fees paid in the twelve (12) months preceding the claim.", "D2"),
    ("C1", "Either party's liability shall not exceed the total fees payable under this Agreement.", "D1"),
    ("C1", "Buyer's liability under this Agreement is unlimited.", "D3"),
    ("C2", "Buyer may terminate this Agreement for convenience upon thirty (30) days' notice.", "D0"),
    ("C2", "Customer may terminate this Agreement for convenience upon ninety (90) days' notice.", "D1"),
    ("C2", "Supplier may terminate this Agreement for convenience upon thirty (30) days' notice.", "D3"),
    ("C2", "Either party may terminate this Agreement for material breach.", "D2"),
    ("C3", "This Agreement will not renew automatically; renewal requires the mutual written agreement of the parties.", "D0"),
    ("C3", "This Agreement shall automatically renew for successive one (1) year terms unless notice is given at least sixty (60) days before expiry.", "D1"),
    ("C3", "This Agreement shall automatically renew for successive two (2) year terms unless notice is given at least sixty (60) days before expiry.", "D3"),
    ("C3", "This Agreement shall automatically renew for successive one (1) year terms unless notice is given at least fifteen (15) days before expiry.", "D3"),
    ("C4", "This Agreement is governed by the laws of the Commonwealth of Massachusetts.", "D0"),
    ("C4", "This Agreement is governed by the laws of the State of New York.", "D1"),
    ("C4", "This Agreement is governed by the laws of England and Wales.", "D3"),
    ("C5", "All deliverables shall be owned exclusively by Buyer.", "D0"),
    ("C5", "Supplier retains all rights in the work product and grants Customer a perpetual, royalty-free license.", "D1"),
    ("C5", "Supplier shall own all deliverables and work product.", "D3"),
    ("C6", "Supplier warrants the products for twenty-four (24) months.", "D0"),
    ("C6", "Supplier warrants the products for twelve (12) months.", "D1"),
    ("C6", "Supplier warrants the products for six (6) months.", "D3"),
    ("C6", "The products are provided as is and supplier disclaims all warranties.", "D3"),
    ("C7", "Supplier may not assign this Agreement without Buyer's consent. Buyer may assign this Agreement to its affiliates.", "D0"),
    ("C7", "Neither party may assign this Agreement without the prior written consent of the other party.", "D1"),
    ("C7", "Supplier may assign this Agreement to any affiliate without Buyer's consent.", "D3"),
    ("C8", "Buyer may audit Supplier's records once per year upon reasonable notice.", "D0"),
    ("C8", "Customer may audit Supplier's records no more than once per calendar year upon thirty (30) days' notice.", "D1"),
    ("C8", "Supplier may audit Buyer's records annually.", "D3"),
    ("C9", "Supplier shall maintain insurance of not less than $5,000,000 per occurrence.", "D0"),
    ("C9", "Supplier shall maintain insurance of at least $3,000,000.", "D1"),
    ("C9", "Supplier shall maintain insurance of One Million Dollars ($1,000,000).", "D3"),
    ("C10", "Supplier shall pay Buyer liquidated damages of 1% per day, not to exceed 10% of the order value.", "D0"),
    ("C10", "Each party shall pay liquidated damages for late performance, capped at 10% of annual fees.", "D1"),
    ("C10", "Buyer shall pay liquidated damages of $5,000 per day of delay.", "D3"),
]


@pytest.mark.parametrize("code,text,expected", CASES)
def test_rules(code, text, expected):
    result = BaselineClassifier().classify(CLAUSES[code], text, 1)
    assert result.deviation_level == expected, result.rationale
    assert result.rationale.startswith("Rules baseline:")
    assert (result.negotiation_point == "") == (expected == "D0")


def test_every_playbook_clause_has_a_rule():
    assert set(RULES) == set(CLAUSES)


def test_unknown_clause_needs_judgment():
    clause = CLAUSES["C1"].model_copy(update={"code": "C99"})
    assert BaselineClassifier().classify(clause, "anything at all here", 1).deviation_level == "D2"


def test_extractor_returns_best_sentence_verbatim():
    chunk = Chunk(1, "1.1 Unrelated text about delivery schedules and logistics.\n9.1 In no event shall aggregate liability exceed the fees paid.")
    out = BaselineExtractor().extract(CLAUSES["C1"], [chunk])
    assert out.found and out.source_text.startswith("9.1 In no event")
    assert out.source_text in chunk.text


@pytest.mark.parametrize(
    "sample,score,tier,levels",
    [
        (HIGH_RISK, 82, "High", {"C1": "D3", "C2": "DM", "C3": "D3", "C4": "D1", "C5": "DM", "C6": "D3",
                                  "C7": "D3", "C8": "DM", "C9": "D3", "C10": "D0"}),
        (LOW_RISK, 0, "Low", {f"C{i}": "D0" for i in range(1, 11)}),
        (MEDIUM_RISK, 38, "Medium", {**{f"C{i}": "D1" for i in range(1, 11)}, "C1": "D2"}),
    ],
)
def test_sample_contracts(sample, score, tier, levels):
    pages = parse_document(sample, (SAMPLES / sample).read_bytes())
    result = review_pages(pages, PLAYBOOK.clauses, baseline_engine())
    assert {f.clause.code: f.deviation_level for f in result.findings} == levels
    assert (result.risk_score, result.risk_tier) == (score, tier)
    # Every quote the baseline returns is verified against the document.
    assert all(f.verified for f in result.findings if f.source_text)


@pytest.mark.parametrize("fmt", ["pdf", "docx"])
@pytest.mark.parametrize("sample", [HIGH_RISK, LOW_RISK, MEDIUM_RISK])
def test_pdf_and_docx_copies_score_like_the_txt(sample, fmt):
    copy = SAMPLES / fmt / sample.replace(".txt", f".{fmt}")
    if not copy.exists():
        pytest.skip("run scripts/make_sample_files.py to create PDF/DOCX samples")
    original = review_pages(parse_document(sample, (SAMPLES / sample).read_bytes()), PLAYBOOK.clauses, baseline_engine())
    converted = review_pages(parse_document(copy.name, copy.read_bytes()), PLAYBOOK.clauses, baseline_engine())
    assert (converted.risk_score, converted.risk_tier) == (original.risk_score, original.risk_tier)


def test_missing_liquidated_damages_is_compliant():
    pages = parse_document(HIGH_RISK, (SAMPLES / HIGH_RISK).read_bytes())
    c10 = next(f for f in review_pages(pages, PLAYBOOK.clauses, baseline_engine()).findings if f.clause.code == "C10")
    assert c10.deviation_level == "D0"
    assert "absence matches the preferred position" in c10.rationale.lower()
