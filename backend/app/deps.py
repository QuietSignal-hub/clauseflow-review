"""FastAPI dependencies: app context, database session, signed-in user."""

from collections.abc import Iterator

from fastapi import Depends, Header, Request
from fastapi.security import APIKeyHeader, HTTPBearer
from sqlalchemy.orm import Session

from . import auth
from .context import AppContext
from .orm import User

# Declared so the Swagger UI at /docs shows an "Authorize" button for each sign-in mode.
_demo_header = APIKeyHeader(name="X-Demo-User", auto_error=False, description="Demo persona email (AUTH_MODE=demo)")
_bearer = HTTPBearer(auto_error=False, description="Entra ID access token (AUTH_MODE=entra)")


def get_ctx(request: Request) -> AppContext:
    return request.app.state.ctx


def get_db(ctx: AppContext = Depends(get_ctx)) -> Iterator[Session]:
    session = ctx.session()
    try:
        yield session
    finally:
        session.close()


def current_user(
    ctx: AppContext = Depends(get_ctx),
    db: Session = Depends(get_db),
    demo_email: str | None = Depends(_demo_header),
    _bearer_token=Depends(_bearer),
    authorization: str | None = Header(default=None),
) -> User:
    if ctx.settings.auth_mode == "entra":
        assert ctx.validator is not None
        return auth.entra_user(db, ctx.validator, authorization)
    return auth.demo_user(db, demo_email)
