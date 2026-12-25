"""Deterministic risk scoring (project document, Section 8.2).

Deliberately plain code, not an LLM call (ADR-04): the score must be
transparent, repeatable, and explainable to a legal team.

    risk_score = 100 * sum(severity_i * weight_i) / sum(3 * weight_i)

Tiers:
    High   - score >= 50, or any D3 on a clause with weight >= 4
    Medium - score 25-49, or any D3 on a clause with weight <= 3
    Low    - everything else (score < 25 and no D3)
"""

from typing import Literal

DeviationLevel = Literal["D0", "D1", "D2", "D3", "DM"]
RiskTier = Literal["Low", "Medium", "High"]

_SEVERITY = {"D0": 0, "D1": 1, "D2": 2, "D3": 3}


def severity(level: DeviationLevel, weight: int) -> int:
    """Severity points for one clause. A missing clause (DM) is worse when it matters more."""
    if level == "DM":
        return 3 if weight >= 4 else 2
    return _SEVERITY[level]


def risk_score(items: list[tuple[DeviationLevel, int]]) -> int:
    """items = [(deviation_level, weight), ...] for every clause reviewed."""
    if not items:
        return 0
    earned = sum(severity(level, weight) * weight for level, weight in items)
    maximum = sum(3 * weight for _, weight in items)
    return round(100 * earned / maximum)


def risk_tier(items: list[tuple[DeviationLevel, int]]) -> RiskTier:
    score = risk_score(items)
    if score >= 50 or any(level == "D3" and weight >= 4 for level, weight in items):
        return "High"
    if score >= 25 or any(level == "D3" for level, _ in items):
        return "Medium"
    return "Low"
