"""Shared test fixtures: a fresh SQLite database and app per test, demo personas, sample files."""

import io
import zipfile

import pytest
from fastapi.testclient import TestClient

from app.config import REPO_ROOT, Settings
from app.db import Base
from app.main import create_app

SAMPLES = REPO_ROOT / "samples"
MARCUS = "marcus@northfield.example"  # Requester
PRIYA = "priya@northfield.example"  # Reviewer
ELENA = "elena@northfield.example"  # Counsel
ALEX = "alex@northfield.example"  # Admin

HIGH_RISK = "sample_supplier_msa.txt"
LOW_RISK = "northfield_friendly_supply_agreement.txt"
MEDIUM_RISK = "globex_services_agreement.txt"


def make_docx(paragraphs: list[str | None]) -> bytes:
    """A minimal valid .docx. `None` in the list inserts an explicit page break."""
    ns = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    body = []
    for p in paragraphs:
        if p is None:
            body.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
        else:
            body.append(f"<w:p><w:r><w:t xml:space=\"preserve\">{p}</w:t></w:r></w:p>")
    document = f'<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="{ns}"><w:body>{"".join(body)}</w:body></w:document>'
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as zf:
        zf.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>')
        zf.writestr("word/document.xml", document)
    return buffer.getvalue()


def make_pdf(pages: list[str]) -> bytes:
    from fpdf import FPDF

    pdf = FPDF()
    pdf.set_font("Helvetica", size=11)
    for text in pages:
        pdf.add_page()
        pdf.multi_cell(0, 6, text)
    return bytes(pdf.output())


class Api:
    """Small helper around TestClient that signs in as a demo persona."""

    def __init__(self, client: TestClient):
        self.client = client

    def get(self, path: str, user: str = PRIYA, **kwargs):
        return self.client.get(path, headers={"X-Demo-User": user}, **kwargs)

    def post(self, path: str, user: str = PRIYA, **kwargs):
        return self.client.post(path, headers={"X-Demo-User": user}, **kwargs)

    def upload(
        self,
        sample: str = HIGH_RISK,
        *,
        user: str = PRIYA,
        content: bytes | None = None,
        filename: str | None = None,
        supplier: str = "Apex Precision Castings",
        contract_type: str = "MSA",
        category: str = "Direct materials",
        value: str = "250000",
    ):
        data = content if content is not None else (SAMPLES / sample).read_bytes()
        return self.post(
            "/api/contracts",
            user=user,
            files={"file": (filename or sample, data, "application/octet-stream")},
            data={"supplier_name": supplier, "contract_type": contract_type, "category": category,
                  "estimated_value": value},
        )

    def upload_ok(self, sample: str = HIGH_RISK, **kwargs) -> dict:
        response = self.upload(sample, **kwargs)
        assert response.status_code == 202, response.text
        contract = self.get(f"/api/contracts/{response.json()['id']}").json()
        return contract

    def review(self, contract: dict, user: str = PRIYA) -> dict:
        response = self.get(f"/api/reviews/{contract['latest_review_id']}", user=user)
        assert response.status_code == 200, response.text
        return response.json()

    def decide(self, finding_id: str, user: str = PRIYA, **body):
        return self.post(f"/api/findings/{finding_id}/decision", user=user, json=body)


@pytest.fixture
def settings(tmp_path) -> Settings:
    return Settings(
        _env_file=None,
        app_env="test",
        database_url=f"sqlite:///{tmp_path / 'test.db'}",
        auto_migrate=False,
        local_storage_dir=tmp_path / "uploads",
        llm_provider="baseline",
        frontend_dist=tmp_path / "no-frontend",
        review_workers=2,
        llm_cache_enabled=False,
        cors_origins="",
    )


@pytest.fixture
def app(settings):
    application = create_app(settings)
    Base.metadata.create_all(application.state.ctx.engine)
    return application


@pytest.fixture
def client(app):
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def api(client) -> Api:
    return Api(client)


@pytest.fixture
def ctx(app):
    return app.state.ctx
