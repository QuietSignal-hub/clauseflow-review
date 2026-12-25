from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import presenters
from ..auth import DEMO_USERS
from ..config import APP_VERSION, CATEGORIES, CONTRACT_TYPES
from ..context import AppContext
from ..deps import current_user, get_ctx, get_db
from ..orm import User
from ..schemas import ConfigOut, EntraConfig, UserOut

router = APIRouter(prefix="/api", tags=["system"])


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}


@router.get("/config", response_model=ConfigOut)
def config(ctx: AppContext = Depends(get_ctx)) -> ConfigOut:
    s = ctx.settings
    entra = None
    if s.auth_mode == "entra":
        entra = EntraConfig(tenant_id=s.entra_tenant_id, client_id=s.entra_spa_client_id, api_scope=s.entra_api_scope)
    return ConfigOut(
        app_version=APP_VERSION,
        auth_mode=s.auth_mode,
        llm_provider=s.llm_provider,
        engine_label=s.engine_label,
        entra=entra,
        max_upload_mb=s.max_upload_mb,
        max_pages=s.max_pages,
        contract_types=CONTRACT_TYPES,
        categories=CATEGORIES,
    )


@router.get("/demo-users", response_model=list[UserOut])
def demo_users(ctx: AppContext = Depends(get_ctx), db: Session = Depends(get_db)) -> list[UserOut]:
    if ctx.settings.auth_mode != "demo":
        raise HTTPException(404, "Demo users are only available when AUTH_MODE=demo.")
    emails = [p.email for p in DEMO_USERS]
    users = {u.email: u for u in db.scalars(select(User).where(User.email.in_(emails)))}
    return [presenters.user_out(users[e]) for e in emails if e in users]


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)) -> UserOut:
    return presenters.user_out(user)
