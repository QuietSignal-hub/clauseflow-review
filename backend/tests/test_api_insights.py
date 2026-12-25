"""System endpoints, audit trail and dashboard (FR-10, FR-14, NFR-06)."""

import pytest
from conftest import ALEX, ELENA, HIGH_RISK, LOW_RISK, MARCUS, MEDIUM_RISK, PRIYA
from sqlalchemy import select

from app.orm import AppendOnlyError, AuditEvent


def test_health_config_and_demo_users(api, client):
    assert client.get("/api/health").json() == {"status": "ok"}
    config = client.get("/api/config").json()
    assert config["auth_mode"] == "demo" and config["llm_provider"] == "baseline"
    assert config["engine_label"] == "Rules baseline (no AI)" and config["entra"] is None
    assert "Supply Agreement" in config["contract_types"] and config["max_pages"] == 50
    users = client.get("/api/demo-users").json()
    assert [u["email"] for u in users] == [MARCUS, PRIYA, ELENA, ALEX]
    assert api.get("/api/me", user=ELENA).json()["roles"] == ["Counsel"]


def test_root_without_frontend_points_to_docs(client):
    assert client.get("/").json()["docs"] == "/docs"
    assert client.get("/api/does-not-exist").status_code == 404


def test_security_headers(client):
    headers = client.get("/api/health").headers
    assert headers["x-content-type-options"] == "nosniff" and headers["x-frame-options"] == "DENY"


def test_audit_trail_records_ai_and_human_actions(api):
    contract = api.upload_ok(MEDIUM_RISK)
    review = api.review(contract)
    api.decide(review["findings"][0]["id"], action="accept")
    assert api.get("/api/audit", user=PRIYA).status_code == 403

    events = api.get("/api/audit?limit=500", user=ELENA).json()
    types = [e["event_type"] for e in events]
    for expected in ("contract.uploaded", "review.started", "review.ready", "review.opened", "finding.decision"):
        assert expected in types
    assert types.count("review.ai_finding") == 10
    system_events = [e for e in events if e["event_type"] == "review.ai_finding"]
    assert all(e["user"] is None for e in system_events)
    assert system_events[0]["payload"]["model_version"] == "rules-baseline-v1"

    decision = next(e for e in events if e["event_type"] == "finding.decision")
    assert decision["user"]["email"] == PRIYA and decision["payload"]["action"] == "accept"
    only_review = api.get(f"/api/audit?entity_type=review&entity_id={review['id']}", user=ALEX).json()
    assert {e["event_type"] for e in only_review} == {"review.started", "review.ready", "review.opened"}


def test_audit_events_cannot_be_changed(api, ctx):
    api.upload_ok(LOW_RISK)
    with ctx.session() as db:
        event = db.scalars(select(AuditEvent)).first()
        event.event_type = "tampered"
        with pytest.raises(AppendOnlyError):
            db.commit()
        db.rollback()
        with pytest.raises(AppendOnlyError):
            db.delete(db.scalars(select(AuditEvent)).first())
            db.commit()


def test_dashboard(api):
    empty = api.get("/api/dashboard").json()
    assert empty["totals"]["contracts"] == 0 and empty["avg_review_minutes"] is None

    api.upload_ok(HIGH_RISK)
    api.upload_ok(LOW_RISK)
    contract = api.upload_ok(MEDIUM_RISK)
    review = api.review(contract)
    first, *rest = review["findings"]
    api.decide(first["id"], action="override", override_level="D2", reason="Renewal notice too short for us.")
    for finding in rest:
        api.decide(finding["id"], action="accept")
    api.post(f"/api/reviews/{review['id']}/complete", json={"outcome": "approve"})

    data = api.get("/api/dashboard", user=MARCUS).json()
    assert data["totals"] == {"contracts": 3, "awaiting_review": 2, "escalated": 1, "completed": 1}
    assert {t["tier"]: t["count"] for t in data["by_tier"]} == {"Low": 1, "Medium": 1, "High": 1}
    assert {s["status"]: s["count"] for s in data["by_status"]} == {"in_review": 1, "escalated": 1, "approved": 1}
    top = {d["clause_code"]: d["count"] for d in data["top_deviations"]}
    assert top["C2"] == 1 and top[first["clause_code"]] >= 1  # MSA's missing C2; Medium's override to D2
    assert data["avg_review_minutes"] is not None and data["avg_review_minutes"] >= 0
    assert data["ai_agreement_rate"] == 0.9
    assert sum(w["count"] for w in data["reviews_by_week"]) == 3
