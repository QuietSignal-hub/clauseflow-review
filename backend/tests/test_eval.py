"""The CUAD evaluation harness, run end to end on a tiny fixture in CUAD's format."""

import csv
import json

import pytest

from app.config import REPO_ROOT
from eval import make_labeling_sheet, run_classification, run_extraction
from eval.cuad import category_of, load_cuad
from eval.metrics import ClassificationReport, ClauseCounts, is_match
from eval.split import make_split

FIXTURE = REPO_ROOT / "eval" / "fixtures" / "mini_cuad.json"


def test_loader_reads_spans_by_category():
    contracts = {c.title: c for c in load_cuad(FIXTURE)}
    alpha = contracts["ALPHA COMPONENTS SUPPLY AGREEMENT"]
    assert alpha.gold(["Cap On Liability", "Uncapped Liability"])[0].startswith("In no event")
    assert alpha.gold(["Audit Rights"]) == []
    assert contracts["BETA LOGISTICS SERVICES AGREEMENT"].gold(["Renewal Term"])


def test_category_parsing_from_question_or_id():
    assert category_of({"question": 'related to "Governing Law" that should'}) == "Governing Law"
    assert category_of({"id": "TITLE__Termination For Convenience_3"}) == "Termination For Convenience"


@pytest.mark.parametrize(
    "predicted,gold,expected",
    [
        ("Governed by the laws of Delaware.", ["This Agreement is governed by the laws of the State of Delaware."], True),
        ("Delaware", ["This Agreement is governed by the laws of the State of Delaware."], False),  # covers < 50%
        ("This Agreement is governed by the laws of the State of Delaware. " + "Unrelated words here. " * 10,
         ["This Agreement is governed by the laws of the State of Delaware."], False),  # mostly outside the span
        ("anything", [], False),
    ],
)
def test_match_rule(predicted, gold, expected):
    assert is_match(predicted, gold) is expected


def test_counts_and_scores():
    counts = ClauseCounts()
    counts.add("a b c d", ["a b c d"])  # TP
    counts.add(None, ["x y"])  # FN
    counts.add("p q", [])  # FP on a negative
    counts.add(None, [])  # TN
    assert (counts.tp, counts.fp, counts.fn, counts.tn) == (1, 1, 1, 1)
    assert counts.precision == 0.5 and counts.recall == 0.5 and counts.f1 == 0.5
    assert counts.missing_accuracy == 0.5


def test_split_is_deterministic_and_filters_commercial_titles():
    contracts = load_cuad(FIXTURE)
    first, second = make_split(contracts, dev_n=1, test_n=5), make_split(contracts, dev_n=1, test_n=5)
    assert first == second
    selected = first["dev"] + first["test"]
    assert "GAMMA SOFTWARE LICENSE" not in selected and len(selected) == 2


def test_baseline_run_end_to_end(tmp_path):
    out = run_extraction.main(["--cuad", str(FIXTURE), "--engine", "baseline", "--split", "all",
                               "--classify", "--out", str(tmp_path / "run")])
    metrics = json.loads((out / "metrics.json").read_text())
    assert metrics["per_clause"]["C4"]["tp"] == 1  # Delaware governing law found and matched
    assert metrics["per_clause"]["C2"]["tp"] == 1
    assert metrics["overall"]["tp"] >= 4
    rows = [json.loads(line) for line in (out / "predictions.jsonl").read_text().splitlines()]
    assert len(rows) == 3 * 10
    assert "Overall (micro-average)" in (out / "metrics.md").read_text()

    sheet = make_labeling_sheet.make_sheet(out)
    with sheet.open() as f:
        labeled = list(csv.DictReader(f))
    for row in labeled:  # pretend a human agreed with every prediction, except one red flag it missed
        row["gold_level"] = row["predicted_level"]
    labeled[0]["gold_level"] = "D3" if labeled[0]["predicted_level"] != "D3" else "D0"
    labels = tmp_path / "labels.csv"
    with labels.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(labeled[0]))
        writer.writeheader()
        writer.writerows(labeled)
    markdown = run_classification.main(["--predictions", str(out / "predictions.jsonl"), "--labels", str(labels)])
    assert "Accuracy" in markdown and (out / "classification.md").exists()


def test_llm_run_requires_confirmation(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "bedrock")
    with pytest.raises(SystemExit) as stopped:
        run_extraction.main(["--cuad", str(FIXTURE), "--engine", "llm", "--split", "all"])
    assert stopped.value.code == 2


def test_classification_report_metrics():
    report = ClassificationReport(pairs=[("D3", "D3"), ("D3", "D2"), ("D1", "D1"), ("D0", "D3")])
    assert report.accuracy == 0.5
    assert report.recall_of("D3") == 0.5 and report.precision_of("D3") == 0.5
    assert report.confusion()["D3"]["D2"] == 1
