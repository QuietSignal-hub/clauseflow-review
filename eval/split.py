"""A fixed, reproducible dev/test split of commercial supply-type contracts.

The first run writes eval/splits/cuad_split_v1.json; later runs reuse it, so the held-out
test set never changes (never tune prompts on it).
"""

import hashlib
import json
from pathlib import Path

from . import REPO_ROOT
from .cuad import CuadContract

SPLIT_FILE = REPO_ROOT / "eval" / "splits" / "cuad_split_v1.json"
COMMERCIAL_HINTS = ("supply", "service", "distribut", "manufactur", "outsourc", "maintenance", "consult",
                    "purchase", "vendor", "reseller", "logistic", "transport", "development")


def make_split(contracts: list[CuadContract], dev_n: int = 30, test_n: int = 50, seed: str = "clauseflow-v1") -> dict:
    eligible = [c.title for c in contracts if any(h in c.title.lower() for h in COMMERCIAL_HINTS)]
    ordered = sorted(eligible, key=lambda t: hashlib.sha256(f"{seed}:{t}".encode()).hexdigest())
    return {"seed": seed, "dev": ordered[:dev_n], "test": ordered[dev_n : dev_n + test_n]}


def load_or_create_split(contracts: list[CuadContract], path: Path = SPLIT_FILE) -> dict:
    if path.exists():
        return json.loads(path.read_text())
    split = make_split(contracts)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(split, indent=2) + "\n")
    return split
