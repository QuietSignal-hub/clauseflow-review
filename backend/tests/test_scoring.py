from app.scoring import risk_score, risk_tier, severity


def test_fully_compliant_contract_is_low_risk():
    items = [("D0", 5), ("D0", 4), ("D0", 2)]
    assert risk_score(items) == 0
    assert risk_tier(items) == "Low"


def test_missing_clause_severity_depends_on_weight():
    assert severity("DM", 5) == 3
    assert severity("DM", 4) == 3
    assert severity("DM", 3) == 2


def test_score_formula_matches_document():
    # (1*5 + 2*3) / (3*5 + 3*3) = 11 / 24 = 45.8 -> 46
    assert risk_score([("D1", 5), ("D2", 3)]) == 46


def test_red_flag_on_heavy_clause_is_always_high():
    # Uncapped liability (C1, weight 5) alongside many compliant clauses:
    # the score is low, but the tier must still be High (document example).
    items = [("D3", 5)] + [("D0", 3)] * 9
    assert risk_score(items) < 50
    assert risk_tier(items) == "High"


def test_red_flag_on_light_clause_is_medium():
    items = [("D3", 3)] + [("D0", 5)] * 5
    assert risk_score(items) < 25
    assert risk_tier(items) == "Medium"


def test_score_of_50_or_more_is_high():
    assert risk_tier([("D2", 3), ("D2", 3)]) == "High"  # score 67


def test_empty_review_scores_zero():
    assert risk_score([]) == 0
