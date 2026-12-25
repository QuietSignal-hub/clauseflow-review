"""Microsoft Entra ID sign-in, tested with locally signed tokens (no tenant needed)."""

import time
from types import SimpleNamespace

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from app.db import Base
from app.main import create_app

TENANT = "11111111-1111-1111-1111-111111111111"
API_CLIENT = "22222222-2222-2222-2222-222222222222"
KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


def token(roles=("Reviewer",), audience=API_CLIENT, issuer=f"https://login.microsoftonline.com/{TENANT}/v2.0", **extra):
    now = int(time.time())
    claims = {"aud": audience, "iss": issuer, "iat": now, "nbf": now, "exp": now + 600, "oid": "oid-123",
              "preferred_username": "Pat.Lee@Northfield.example", "name": "Pat Lee", "roles": list(roles), **extra}
    return jwt.encode(claims, KEY, algorithm="RS256")


@pytest.fixture
def entra_client(settings):
    settings = settings.model_copy(update={
        "auth_mode": "entra", "entra_tenant_id": TENANT, "entra_api_client_id": API_CLIENT,
        "entra_spa_client_id": "spa-client", "entra_api_scope": f"api://{API_CLIENT}/access_as_user",
    })
    app = create_app(settings)
    Base.metadata.create_all(app.state.ctx.engine)
    validator = app.state.ctx.validator
    validator.jwks = SimpleNamespace(get_signing_key_from_jwt=lambda _token: SimpleNamespace(key=KEY.public_key()))
    with TestClient(app) as client:
        yield client


def auth(t: str) -> dict:
    return {"Authorization": f"Bearer {t}"}


def test_valid_token_creates_user_with_roles(entra_client):
    me = entra_client.get("/api/me", headers=auth(token(roles=["Reviewer", "NotARole"])))
    assert me.status_code == 200
    assert me.json()["email"] == "pat.lee@northfield.example" and me.json()["roles"] == ["Reviewer"]
    # Roles are refreshed from the token on every sign-in.
    again = entra_client.get("/api/me", headers=auth(token(roles=["Counsel"]))).json()
    assert again["roles"] == ["Counsel"] and again["id"] == me.json()["id"]


def test_v1_token_audience_and_issuer_accepted(entra_client):
    t = token(audience=f"api://{API_CLIENT}", issuer=f"https://sts.windows.net/{TENANT}/")
    assert entra_client.get("/api/me", headers=auth(t)).status_code == 200


@pytest.mark.parametrize(
    "bad",
    [
        token(audience="someone-else"),
        token(issuer="https://login.microsoftonline.com/other-tenant/v2.0"),
        token(exp=int(time.time()) - 60),
        "not-a-jwt",
    ],
)
def test_invalid_tokens_rejected(entra_client, bad):
    assert entra_client.get("/api/me", headers=auth(bad)).status_code == 401


def test_missing_token_and_missing_role(entra_client):
    assert entra_client.get("/api/me").status_code == 401
    assert entra_client.get("/api/me", headers=auth(token(roles=[]))).status_code == 403


def test_config_exposes_entra_settings_and_hides_demo_users(entra_client):
    config = entra_client.get("/api/config").json()
    assert config["auth_mode"] == "entra"
    assert config["entra"] == {"tenant_id": TENANT, "client_id": "spa-client", "api_scope": f"api://{API_CLIENT}/access_as_user"}
    assert entra_client.get("/api/demo-users").status_code == 404
    assert entra_client.get("/api/me", headers={"X-Demo-User": "priya@northfield.example"}).status_code == 401
