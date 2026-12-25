"""Score deviation classification against hand labels.

CUAD has no playbook labels, so classification is checked against your own labels:
  1. Run extraction with --classify on the test split.
  2. python -m eval.make_labeling_sheet <run folder>  -> labeling_sheet.csv
  3. Fill in gold_level (D0, D1, D2, D3 or DM) for each row; save as eval/labels/deviation_labels.csv
  4. python -m eval.run_classification --predictions <run folder>/predictions.jsonl --labels eval/labels/deviation_labels.csv

Red-flag recall matters most: a missed D3 is the costliest error.
"""

import argparse
import csv
import json
from pathlib import Path

from .metrics import LEVELS, ClassificationReport, fmt


def score(predictions_path: Path, labels_path: Path) -> tuple[ClassificationReport, list[str]]:
    predictions = {}
    with predictions_path.open() as f:
        for line in f:
            row = json.loads(line)
            predictions[(row["title"], row["clause_code"])] = row
    report, warnings = ClassificationReport(), []
    with labels_path.open(newline="") as f:
        for label in csv.DictReader(f):
            gold = (label.get("gold_level") or "").strip().upper()
            if not gold:
                continue
            if gold not in LEVELS:
                warnings.append(f"Skipped {label['title']} {label['clause_code']}: unknown level '{gold}'.")
                continue
            prediction = predictions.get((label["title"], label["clause_code"]))
            if prediction is None:
                warnings.append(f"No prediction for {label['title']} {label['clause_code']}.")
                continue
            if prediction.get("predicted_level") is None:
                raise SystemExit("These predictions have no levels: re-run extraction with --classify.")
            report.pairs.append((gold, prediction["predicted_level"]))
    return report, warnings


def report_markdown(report: ClassificationReport) -> str:
    lines = [
        f"### Classification results ({len(report.pairs)} hand-labeled clauses)",
        "",
        f"- Accuracy: **{fmt(report.accuracy)}**",
        f"- Red-flag (D3) recall: **{fmt(report.recall_of('D3'))}** · precision: {fmt(report.precision_of('D3'))}",
        f"- Missing (DM) recall: {fmt(report.recall_of('DM'))}",
        "",
        "Confusion matrix (rows = hand label, columns = engine):",
        "",
        "| Gold \\ Predicted | " + " | ".join(LEVELS) + " |",
        "|---" * (len(LEVELS) + 1) + "|",
    ]
    for gold, row in report.confusion().items():
        lines.append(f"| {gold} | " + " | ".join(str(row[p]) for p in LEVELS) + " |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> str:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--predictions", required=True, type=Path)
    parser.add_argument("--labels", required=True, type=Path)
    args = parser.parse_args(argv)
    report, warnings = score(args.predictions, args.labels)
    for warning in warnings:
        print("warning:", warning)
    markdown = report_markdown(report)
    (args.predictions.parent / "classification.md").write_text(markdown)
    print(markdown)
    return markdown


if __name__ == "__main__":
    main()
