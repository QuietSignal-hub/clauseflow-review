"""Turn a --classify run into a CSV for hand-labeling deviation levels.

Usage: python -m eval.make_labeling_sheet eval/results/<run folder>
Writes <run folder>/labeling_sheet.csv with an empty gold_level column to fill in.
"""

import csv
import json
import sys
from pathlib import Path

FIELDS = ["title", "clause_code", "clause_name", "predicted_level", "quote", "gold_level", "notes"]


def make_sheet(run_dir: Path) -> Path:
    rows = [json.loads(line) for line in (run_dir / "predictions.jsonl").read_text().splitlines() if line.strip()]
    out = run_dir / "labeling_sheet.csv"
    with out.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for row in sorted(rows, key=lambda r: (r["title"], int(r["clause_code"][1:]))):
            writer.writerow({
                "title": row["title"],
                "clause_code": row["clause_code"],
                "clause_name": row["clause_name"],
                "predicted_level": row.get("predicted_level") or "",
                "quote": (row.get("predicted_text") or "")[:1500],
                "gold_level": "",
                "notes": "",
            })
    return out


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    print(f"Wrote {make_sheet(Path(sys.argv[1]))}")
