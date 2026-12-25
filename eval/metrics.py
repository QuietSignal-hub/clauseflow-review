"""Scoring rules for the evaluation.

Extraction match (per clause, per contract): a predicted quote counts as correct when
  1. it covers at least 50% of the tokens of some annotated span, AND
  2. at least 50% of its own tokens fall inside the annotated spans for that clause.
Rule 2 stops "quote the whole page" from scoring well. A wrong quote on a contract that has
the clause counts as both a false positive and a false negative (standard for span tasks).
"""

import re
from collections import Counter
from dataclasses import dataclass, field

_TOKEN = re.compile(r"[a-z0-9]+")


def tokens(text: str) -> Counter:
    return Counter(_TOKEN.findall(text.lower()))


def _overlap(a: Counter, b: Counter) -> int:
    return sum((a & b).values())


def is_match(predicted: str, gold_spans: list[str]) -> bool:
    pred = tokens(predicted)
    total = sum(pred.values())
    if not total or not gold_spans:
        return False
    union: Counter = Counter()
    covers = False
    for span in gold_spans:
        gold = tokens(span)
        union |= gold
        if sum(gold.values()) and _overlap(pred, gold) / sum(gold.values()) >= 0.5:
            covers = True
    return covers and _overlap(pred, union) / total >= 0.5


@dataclass
class ClauseCounts:
    tp: int = 0
    fp: int = 0
    fn: int = 0
    tn: int = 0
    fp_on_negatives: int = 0  # predicted a quote where the contract has no such clause

    def add(self, predicted: str | None, gold_spans: list[str]) -> bool:
        has_gold = bool(gold_spans)
        if predicted is None:
            if has_gold:
                self.fn += 1
            else:
                self.tn += 1
            return False
        if not has_gold:
            self.fp += 1
            self.fp_on_negatives += 1
            return False
        if is_match(predicted, gold_spans):
            self.tp += 1
            return True
        self.fp += 1
        self.fn += 1
        return False

    @property
    def precision(self) -> float | None:
        return self.tp / (self.tp + self.fp) if self.tp + self.fp else None

    @property
    def recall(self) -> float | None:
        return self.tp / (self.tp + self.fn) if self.tp + self.fn else None

    @property
    def f1(self) -> float | None:
        p, r = self.precision, self.recall
        if p is None or r is None or p + r == 0:
            return None if p is None or r is None else 0.0
        return 2 * p * r / (p + r)

    @property
    def missing_accuracy(self) -> float | None:
        negatives = self.tn + self.fp_on_negatives
        return self.tn / negatives if negatives else None

    def merge(self, other: "ClauseCounts") -> None:
        for name in ("tp", "fp", "fn", "tn", "fp_on_negatives"):
            setattr(self, name, getattr(self, name) + getattr(other, name))

    def as_dict(self) -> dict:
        return {"tp": self.tp, "fp": self.fp, "fn": self.fn, "tn": self.tn, "precision": self.precision,
                "recall": self.recall, "f1": self.f1, "missing_accuracy": self.missing_accuracy}


LEVELS = ["D0", "D1", "D2", "D3", "DM"]


@dataclass
class ClassificationReport:
    pairs: list[tuple[str, str]] = field(default_factory=list)  # (gold, predicted)

    @property
    def accuracy(self) -> float | None:
        return sum(g == p for g, p in self.pairs) / len(self.pairs) if self.pairs else None

    def confusion(self) -> dict[str, dict[str, int]]:
        matrix = {g: {p: 0 for p in LEVELS} for g in LEVELS}
        for gold, predicted in self.pairs:
            matrix[gold][predicted] += 1
        return matrix

    def recall_of(self, level: str) -> float | None:
        relevant = [p for g, p in self.pairs if g == level]
        return sum(p == level for p in relevant) / len(relevant) if relevant else None

    def precision_of(self, level: str) -> float | None:
        flagged = [g for g, p in self.pairs if p == level]
        return sum(g == level for g in flagged) / len(flagged) if flagged else None


def fmt(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.2f}"
