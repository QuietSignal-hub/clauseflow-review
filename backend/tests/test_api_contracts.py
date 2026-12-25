"""Uploading contracts and versions: validation, routing, listing (FR-01..FR-07, FR-15, US-01, US-04)."""

from conftest import ELENA, HIGH_RISK, LOW_RISK, MARCUS, MEDIUM_RISK, PRIYA, make_docx, make_pdf

from app.engine import ReviewEngine
from app.engine.types import ExtractionOutput
from app.llm import LLMError


def test_upload_returns_processing_then_routes_high_risk_to_counsel(api):
    response = api.upload(HIGH_RISK)
    assert response.status_code == 202
    assert response.json()["status"] == "processing"

    contract = api.get(f"/api/contracts/{response.json()['id']}").json()
    assert (contract["status"], contract["queue"]) == ("escalated", "senior_counsel")
    assert (contract["risk_tier"], contract["risk_score"]) == ("High", 82)
    version = contract["versions"][0]
    assert (version["version_no"], version["page_count"], version["review"]["status"]) == (1, 2, "ready")
    assert len(version["sha256"]) == 64


def test_low_and_medium_risk_go_to_contract_manager(api):
    for sample, tier in ((LOW_RISK, "Low"), (MEDIUM_RISK, "Medium")):
        contract = api.upload_ok(sample)
        assert (contract["status"], contract["queue"], contract["risk_tier"]) == ("in_review", "contract_manager", tier)


def test_requester_can_upload_but_counsel_cannot(api):
    assert api.upload(LOW_RISK, user=MARCUS).status_code == 202
    response = api.upload(LOW_RISK, user=ELENA)
    assert response.status_code == 403


def test_sign_in_required(api, client):
    assert client.get("/api/contracts").status_code == 401
    assert api.get("/api/contracts", user="nobody@example.com").status_code == 401


def test_docx_and_pdf_uploads(api):
    docx = make_docx(["Supplier shall maintain insurance of at least $3,000,000 per occurrence.", None,
                      "This Agreement is governed by the laws of the State of New York."])
    contract = api.upload_ok(content=docx, filename="contract.docx")
    assert contract["versions"][0]["page_count"] == 2
    pdf = make_pdf(["Buyer may audit Supplier's books and records once per year upon reasonable notice."])
    contract = api.upload_ok(content=pdf, filename="contract.pdf")
    assert contract["status"] in ("in_review", "escalated")


def test_file_validation_errors(api, ctx):
    assert api.upload(content=b"data", filename="sheet.xlsx").status_code == 400
    assert api.upload(content=b"", filename="empty.txt").status_code == 400
    assert api.upload(content=b"   \n  ", filename="blank.txt").status_code == 422
    assert api.upload(content=b"x\f" * 51, filename="long.txt").status_code == 422
    assert api.upload(content=b"not really a pdf", filename="broken.pdf").status_code == 400
    ctx.settings.max_upload_mb = 0
    assert api.upload(LOW_RISK).status_code == 413


def test_metadata_validation(api):
    assert api.upload(LOW_RISK, contract_type="Lease").status_code == 422
    assert api.upload(LOW_RISK, category="Snacks").status_code == 422
    assert api.upload(LOW_RISK, value="-5").status_code == 422
    response = api.post("/api/contracts", files={"file": ("a.txt", b"text", "text/plain")})
    assert response.status_code == 422


def test_list_filters(api):
    api.upload_ok(HIGH_RISK, supplier="Apex Precision Castings")
    api.upload_ok(LOW_RISK, supplier="Brightline Alloys")
    api.upload_ok(MEDIUM_RISK, supplier="Globex Logistics")
    assert len(api.get("/api/contracts").json()) == 3
    assert [c["supplier_name"] for c in api.get("/api/contracts?tier=High").json()] == ["Apex Precision Castings"]
    assert len(api.get("/api/contracts?queue=contract_manager").json()) == 2
    assert len(api.get("/api/contracts?status=escalated").json()) == 1
    assert [c["supplier_name"] for c in api.get("/api/contracts?supplier=GLOBEX").json()] == ["Globex Logistics"]
    assert api.get("/api/contracts?tier=Huge").status_code == 422


def test_revised_version_gets_new_review_and_comparison(api):
    contract = api.upload_ok(HIGH_RISK)
    first_review = contract["latest_review_id"]
    response = api.post(
        f"/api/contracts/{contract['id']}/versions",
        files={"file": ("revised.txt", (__import__("conftest").SAMPLES / LOW_RISK).read_bytes(), "text/plain")},
    )
    assert response.status_code == 202
    updated = api.get(f"/api/contracts/{contract['id']}").json()
    assert updated["latest_version_no"] == 2 and updated["latest_review_id"] != first_review
    assert (updated["risk_tier"], updated["status"]) == ("Low", "in_review")
    assert [v["version_no"] for v in updated["versions"]] == [2, 1]

    review = api.review(updated)
    assert review["has_previous_version"] is True
    comparison = api.get(f"/api/reviews/{review['id']}/compare").json()
    assert comparison["previous_version_no"] == 1
    changes = {row["clause_code"]: row["change"] for row in comparison["rows"]}
    assert changes["C1"] == "improved" and changes["C10"] == "unchanged"
    assert api.get(f"/api/reviews/{first_review}/compare").status_code == 404


class _BrokenExtractor:
    def extract(self, clause, candidates) -> ExtractionOutput:
        raise LLMError("Model provider unreachable")


def test_engine_failure_marks_review_and_contract_failed(api, ctx):
    engine = ctx.review_engine
    ctx.use_review_engine(ReviewEngine("llm", "broken-model", [], _BrokenExtractor(), engine.classifier))
    contract = api.upload_ok(HIGH_RISK)
    assert contract["status"] == "failed" and contract["queue"] is None
    review = contract["versions"][0]["review"]
    assert review["status"] == "failed" and "unreachable" in review["error"]
    audit = api.get(f"/api/audit?entity_id={review['id']}", user=ELENA).json()
    assert "review.failed" in [e["event_type"] for e in audit]


def test_contract_detail_404(api):
    assert api.get("/api/contracts/00000000-0000-0000-0000-000000000000").status_code == 404
    assert api.get("/api/contracts/not-a-uuid").status_code == 422


def test_reviewer_sees_queue_fields(api):
    contract = api.upload_ok(LOW_RISK, user=PRIYA)
    summary = api.get("/api/contracts").json()[0]
    assert summary["id"] == contract["id"]
    assert summary["uploaded_by"]["display_name"] == "Priya Shah"
    assert summary["latest_review_id"] == contract["latest_review_id"]
