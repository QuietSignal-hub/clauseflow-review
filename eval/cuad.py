"""Load CUAD (Contract Understanding Atticus Dataset) from its SQuAD-style JSON.

CUAD v1: 510 commercial contracts, 41 clause categories, expert annotations, CC BY 4.0,
by The Atticus Project. Each question names one category, for example:
    'Highlight the parts (if any) of this contract related to "Cap On Liability" ...'
and its answers are the highlighted spans.
"""

import json
import re
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

_QUOTED = re.compile(r'related to "([^"]+)"')


@dataclass
class CuadContract:
    title: str
    text: str
    spans: dict[str, list[str]] = field(default_factory=dict)  # lower-case category -> annotated texts

    def gold(self, categories: list[str]) -> list[str]:
        out: list[str] = []
        for category in categories:
            out.extend(self.spans.get(category.lower(), []))
        return out


def category_of(qa: dict) -> str:
    match = _QUOTED.search(qa.get("question", ""))
    if match:
        return match.group(1)
    # Fallback: ids look like "<title>__<Category>" or "<title>__<Category>_<n>".
    tail = qa.get("id", "").rsplit("__", 1)[-1]
    return re.sub(r"_\d+$", "", tail)


def load_cuad(path: Path) -> list[CuadContract]:
    data = json.loads(Path(path).read_text())
    contracts = []
    for doc in data["data"]:
        for paragraph in doc["paragraphs"]:
            spans: dict[str, list[str]] = defaultdict(list)
            for qa in paragraph.get("qas", []):
                category = category_of(qa).lower()
                for answer in qa.get("answers", []):
                    text = answer.get("text", "").strip()
                    if text:
                        spans[category].append(text)
            contracts.append(CuadContract(doc["title"], paragraph["context"], dict(spans)))
    return contracts
