"""Playbook versioning (FR-11, US-05)."""

from conftest import ALEX, ELENA, LOW_RISK, PRIYA


def publish_body(playbook: dict, label: str, **changes) -> dict:
    clauses = []
    for clause in playbook["clauses"]:
        item = {k: clause[k] for k in ("code", "name", "weight", "definition", "keywords", "cuad_categories",
                                       "preferred", "fallback", "red_flag")}
        item.update(changes.get(clause["code"], {}))
        clauses.append(item)
    return {"version_label": label, "notes": "Test change", "clauses": clauses}


def test_seeded_playbook(api):
    playbook = api.get("/api/playbook").json()
    assert playbook["version_label"] == "1.0" and playbook["is_current"]
    assert [c["code"] for c in playbook["clauses"]] == [f"C{i}" for i in range(1, 11)]
    when_missing = {c["code"]: c["when_missing"] for c in playbook["clauses"]}
    assert when_missing["C10"] == "compliant" and when_missing["C1"] == "flag"


def test_publish_requires_counsel_or_admin(api):
    body = publish_body(api.get("/api/playbook").json(), "1.1")
    assert api.post("/api/playbook/versions", user=PRIYA, json=body).status_code == 403
    assert api.post("/api/playbook/versions", user=ELENA, json=body).status_code == 201
    body["version_label"] = "1.2"
    assert api.post("/api/playbook/versions", user=ALEX, json=body).status_code == 201


def test_new_version_is_used_by_new_reviews_only(api):
    old_review = api.review(api.upload_ok(LOW_RISK))
    body = publish_body(api.get("/api/playbook").json(), "1.1", C9={"preferred": "Coverage of $10M or more."})
    published = api.post("/api/playbook/versions", user=ELENA, json=body).json()
    assert published["is_current"] and published["published_by"]["email"] == ELENA
    # when_missing was not sent, so it is inherited from v1.0
    assert {c["code"]: c["when_missing"] for c in published["clauses"]}["C10"] == "compliant"

    versions = api.get("/api/playbook/versions").json()
    assert [(v["version_label"], v["is_current"]) for v in versions] == [("1.1", True), ("1.0", False)]
    assert versions[1]["review_count"] == 1

    new_review = api.review(api.upload_ok(LOW_RISK))
    assert (old_review["playbook_version"], new_review["playbook_version"]) == ("1.0", "1.1")
    c9 = next(f for f in new_review["findings"] if f["clause_code"] == "C9")
    assert c9["playbook_rule"]["preferred"] == "Coverage of $10M or more."
    assert api.get(f"/api/reviews/{old_review['id']}").json()["playbook_version"] == "1.0"

    old = api.get(f"/api/playbook/versions/{versions[1]['id']}").json()
    assert old["version_label"] == "1.0" and not old["is_current"]


def test_publish_validation(api):
    playbook = api.get("/api/playbook").json()
    assert api.post("/api/playbook/versions", user=ELENA, json=publish_body(playbook, "1.0")).status_code == 409
    duplicate = publish_body(playbook, "2.0")
    duplicate["clauses"].append(dict(duplicate["clauses"][0]))
    assert api.post("/api/playbook/versions", user=ELENA, json=duplicate).status_code == 422
    heavy = publish_body(playbook, "2.1", C1={"weight": 9})
    assert api.post("/api/playbook/versions", user=ELENA, json=heavy).status_code == 422


def test_publish_is_audited_with_changes(api):
    body = publish_body(api.get("/api/playbook").json(), "1.1", C4={"preferred": "Massachusetts or New York law."})
    version = api.post("/api/playbook/versions", user=ELENA, json=body).json()
    events = api.get(f"/api/audit?entity_id={version['id']}", user=ELENA).json()
    assert events[0]["event_type"] == "playbook.published"
    assert events[0]["payload"]["changed"] == ["C4"] and events[0]["payload"]["previous_version"] == "1.0"
