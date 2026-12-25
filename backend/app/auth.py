"""Who is calling, and what they may do.

Two modes (AUTH_MODE):
- demo:  the caller names a seeded persona in the `X-Demo-User` header. For local use,
         demos and tests. Never use it for real contracts.
- entra: the caller sends a Microsoft Entra ID access token. Roles come from the token's
         `roles` claim (app roles defined on the API app registration).
"""

from dataclasses import dataclass

import jwt
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import Settings
from .orm import User

ROLES = ("Requester", "Reviewer", "Counsel", "Admin")


@dataclass(frozen=True)
class DemoPersona:
    email: str
    display_name: str
    roles: tuple[str, ...]
    persona: str


DEMO_USERS = (
    DemoPersona("marcus@northfield.example", "Marcus Reed", ("Requester",), "Procurement category manager"),
    DemoPersona("priya@northfield.example", "Priya Shah", ("Reviewer",), "Contract manager"),
    DemoPersona("elena@northfield.example", "Elena Torres", ("Counsel",), "Senior counsel, playbook owner"),
    DemoPersona("alex@northfield.example", "Alex Kim", ("Admin",), "IT / platform admin"),
)


def seed_demo_users(db: Session) -> None:
    for persona in DEMO_USERS:
        user = db.scalar(select(User).where(User.email == persona.email))
        if user is None:
            db.add(User(email=persona.email, display_name=persona.display_name, role=",".join(persona.roles)))
    db.commit()


def demo_user(db: Session, email: str | None) -> User:
    if not email:
        raise HTTPException(401, "Choose a demo user: send the X-Demo-User header.")
    user = db.scalar(select(User).where(User.email == email.strip().lower()))
    if user is None:
        raise HTTPException(401, f"Unknown demo user '{email}'.")
    return user


class EntraTokenValidator:
    """Validates Entra ID access tokens (v1 or v2) for this API."""

    def __init__(self, tenant_id: str, api_client_id: str):
        if not tenant_id or not api_client_id:
            raise RuntimeError("AUTH_MODE=entra needs ENTRA_TENANT_ID and ENTRA_API_CLIENT_ID.")
        self.audiences = [api_client_id, f"api://{api_client_id}"]
        self.issuers = {
            f"https://login.microsoftonline.com/{tenant_id}/v2.0",
            f"https://sts.windows.net/{tenant_id}/",
        }
        self.jwks = jwt.PyJWKClient(
            f"https://login.microsoftonline.com/{tenant_id}/discovery/v2.0/keys", cache_keys=True
        )

    def validate(self, token: str) -> dict:
        try:
            key = self.jwks.get_signing_key_from_jwt(token).key
            claims = jwt.decode(
                token,
                key,
                algorithms=["RS256"],
                audience=self.audiences,
                options={"require": ["exp", "iat", "aud", "iss"]},
            )
        except jwt.PyJWTError as exc:
            raise HTTPException(401, f"Invalid access token: {exc}") from exc
        if claims.get("iss") not in self.issuers:
            raise HTTPException(401, "Invalid access token: wrong issuer.")
        return claims


def entra_user(db: Session, validator: EntraTokenValidator, authorization: str | None) -> User:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "Sign in required (Authorization: Bearer <token>).")
    claims = validator.validate(authorization.split(" ", 1)[1].strip())

    roles = [r for r in claims.get("roles", []) if r in ROLES]
    if not roles:
        raise HTTPException(403, "Your account has no ClauseFlow role. Ask an admin to assign one in Entra ID.")
    oid = claims.get("oid") or claims.get("sub")
    email = (claims.get("preferred_username") or claims.get("upn") or claims.get("email") or f"{oid}@entra").lower()
    name = claims.get("name") or email

    user = db.scalar(select(User).where(User.external_id == oid))
    if user is None:
        user = db.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(email=email, display_name=name, external_id=oid, role=",".join(roles))
        db.add(user)
    else:
        user.external_id, user.display_name, user.role = oid, name, ",".join(roles)
    db.commit()
    return user


def require_roles(user: User, *roles: str, message: str | None = None) -> None:
    if not user.has_role(*roles):
        raise HTTPException(403, message or f"This action needs one of these roles: {', '.join(roles)}.")


def build_validator(settings: Settings) -> EntraTokenValidator | None:
    if settings.auth_mode != "entra":
        return None
    return EntraTokenValidator(settings.entra_tenant_id, settings.entra_api_client_id)
