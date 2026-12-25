"""Review report, decisions, escalation, completion and export (FR-06..FR-13, US-02..US-04)."""

from conftest import ALEX, ELENA, HIGH_RISK, LOW_RISK, MARCUS, MEDIUM_RISK, PRIYA


def by_code(review: dict) -> dict:
    return {f["clause_code"]: f for f in review["findings"]}


def test_requester_cannot_open_detailed_review(api):
    contract = api.upload_ok(LOW_RISK, user=MARCUS)
    assert api.get(f"/api/reviews/{contract['latest_review_id']}", user=MARCUS).status_code == 403
    assert api.get(f"/api/reviews/{contract['latest_review_id']}", user=ALEX).status_code == 200


def test_review_report_shape(api):
    review = api.review(api.upload_ok(MEDIUM_RISK))
    assert review["status"] == "ready" and review["engine"] == "baseline"
    assert review["playbook_version"] == "1.0" and review["model_version"] == "rules-baseline-v1"
    assert len(review["findings"]) == 10
    severities = [f["severity"] for f in review["findings"]]
    assert severities == sorted(severities, reverse=True)
    c1 = by_code(review)["C1"]
    assert c1["verified"] and c1["page_no"] == 2 and c1["source_text"]
    assert set(c1["playbook_rule"]) == {"preferred", "fallback", "red_flag"}
    assert c1["decision_state"] == "pending" and c1["effective_level"] == c1["deviation_level"]
    assert review["permissions"] == {"can_decide": True, "can_complete": False, "can_export": True}
    assert review["first_opened_at"] is not None


def test_pages_for_document_viewer(api):
    review = api.review(api.upload_ok(HIGH_RISK))
    pages = api.get(f"/api/reviews/{review['id']}/pages").json()["pages"]
    assert [p["page_no"] for p in pages] == [1, 2]
    assert "LIMITATION OF LIABILITY" in pages[1]["text"]


def test_reviewer_cannot_decide_high_risk(api):
    review = api.review(api.upload_ok(HIGH_RISK))
    assert review["permissions"]["can_decide"] is False
    response = api.decide(review["findings"][0]["id"], action="accept")
    assert response.status_code == 403
    assert "Senior Counsel" in response.json()["detail"]


def test_override_requires_reason_and_level(api):
    review = api.review(api.upload_ok(MEDIUM_RISK))
    finding = review["findings"][0]["id"]
    response = api.decide(finding, action="override", override_level="D0")
    assert response.status_code == 422 and response.json()["detail"] == "Enter a reason to override"
    assert api.decide(finding, action="override", reason="Valid reason").status_code == 422
    ok = api.decide(finding, action="override", override_level="D0", reason="Counsel accepted this cap by email.")
    assert ok.status_code == 200
    body = ok.json()
    assert (body["decision_state"], body["effective_level"]) == ("overridden", "D0")
    assert body["decisions"][-1]["decided_by"]["display_name"] == "Priya Shah"


def test_escalation_hands_contract_to_counsel(api):
    contract = api.upload_ok(MEDIUM_RISK)
    review = api.review(contract)
    findings = review["findings"]
    assert api.decide(findings[0]["id"], action="escalate", reason="Unusual cap").status_code == 200
    updated = api.get(f"/api/contracts/{contract['id']}").json()
    assert (updated["status"], updated["queue"]) == ("escalated", "senior_counsel")
    assert api.decide(findings[1]["id"], action="accept").status_code == 403
    assert api.decide(findings[1]["id"], user=ELENA, action="accept").status_code == 200
    assert api.decide(findings[1]["id"], user=ELENA, action="escalate").status_code == 400


def test_complete_review_flow_and_final_risk(api):
    contract = api.upload_ok(MEDIUM_RISK)
    review = api.review(contract)
    response = api.post(f"/api/reviews/{review['id']}/complete", json={"outcome": "approve"})
    assert response.status_code == 409 and "10 findings still need a decision" in response.json()["detail"]

    first, *rest = review["findings"]
    api.decide(first["id"], action="override", override_level="D0", reason="Acceptable for this supplier.")
    for finding in rest:
        assert api.decide(finding["id"], action="accept").status_code == 200

    review = api.review(contract)
    assert review["permissions"]["can_complete"] is True
    assert review["final_risk_score"] < review["risk_score"]  # override lowered the final score
    assert review["risk_score"] == 38  # the AI score is never changed

    done = api.post(f"/api/reviews/{review['id']}/complete", json={"outcome": "negotiate", "notes": "Push on renewal."})
    assert done.status_code == 200
    body = done.json()
    assert (body["status"], body["outcome"], body["decided_by"]["email"]) == ("completed", "negotiate", PRIYA)
    contract = api.get(f"/api/contracts/{contract['id']}").json()
    assert (contract["status"], contract["outcome"], contract["outcome_notes"]) == ("negotiate", "negotiate", "Push on renewal.")
    assert api.decide(first["id"], action="accept").status_code == 409


def test_exports(api):
    review = api.review(api.upload_ok(HIGH_RISK, supplier="Apex Precision Castings"))
    md = api.get(f"/api/reviews/{review['id']}/export?format=md")
    assert md.status_code == 200 and md.headers["content-type"].startswith("text/markdown")
    assert 'filename="clauseflow-review-apex-precision-castings-v1.md"' in md.headers["content-disposition"]
    text = md.text
    assert "## Negotiation points" in text and "C1 Limitation of liability" in text
    assert "IN NO EVENT SHALL SUPPLIER'S AGGREGATE LIABILITY" in text  # the cited source text

    pdf = api.get(f"/api/reviews/{review['id']}/export?format=pdf")
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")
    assert api.get(f"/api/reviews/{review['id']}/export?format=doc").status_code == 422
    assert api.get(f"/api/reviews/{review['id']}/export", user=MARCUS).status_code == 403


def test_counsel_can_decide_and_complete_high_risk(api):
    contract = api.upload_ok(HIGH_RISK)
    review = api.review(contract, user=ELENA)
    assert review["permissions"]["can_decide"] is True
    for finding in review["findings"]:
        assert api.decide(finding["id"], user=ELENA, action="accept").status_code == 200
    done = api.post(f"/api/reviews/{review['id']}/complete", user=ELENA, json={"outcome": "negotiate"})
    assert done.status_code == 200
    assert api.get(f"/api/contracts/{contract['id']}").json()["status"] == "negotiate"


def test_missing_review_404(api):
    assert api.get("/api/reviews/00000000-0000-0000-0000-000000000000").status_code == 404
    assert api.decide("00000000-0000-0000-0000-000000000000", action="accept").status_code == 404
