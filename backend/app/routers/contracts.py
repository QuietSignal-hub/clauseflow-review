import uuid
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import presenters
from ..auth import require_roles
from ..context import AppContext
from ..deps import current_user, get_ctx, get_db
from ..orm import Contract, User
from ..policy import UPLOAD_ROLES
from ..schemas import ContractDetail, ContractSummary
from ..services import contracts as contract_service
from ..services.reviews import run_review
from . import get_or_404

router = APIRouter(prefix="/api/contracts", tags=["contracts"])


def _read(ctx: AppContext, file: UploadFile) -> bytes:
    # Read one byte past the limit so oversize files are detected without loading them fully.
    return file.file.read(ctx.settings.max_upload_mb * 1024 * 1024 + 1)


@router.post("", status_code=202, response_model=ContractDetail)
def upload_contract(
    background: BackgroundTasks,
    file: UploadFile = File(..., description="Supplier contract: PDF, DOCX or TXT"),
    supplier_name: str = Form(..., min_length=1, max_length=200),
    contract_type: str = Form(...),
    category: str = Form(...),
    estimated_value: float = Form(..., ge=0),
    ctx: AppContext = Depends(get_ctx),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> ContractDetail:
    require_roles(user, *UPLOAD_ROLES, message="Only Requesters, Reviewers and Admins can upload contracts.")
    contract, review = contract_service.create_contract(
        db,
        ctx,
        user,
        filename=file.filename or "",
        data=_read(ctx, file),
        supplier_name=supplier_name,
        contract_type=contract_type,
        category=category,
        estimated_value=estimated_value,
    )
    background.add_task(run_review, ctx, review.id)
    return presenters.contract_detail(contract)


@router.get("", response_model=list[ContractSummary])
def list_contracts(
    tier: Literal["Low", "Medium", "High"] | None = None,
    status: Literal["processing", "failed", "in_review", "escalated", "approved", "negotiate"] | None = None,
    queue: Literal["contract_manager", "senior_counsel"] | None = None,
    supplier: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> list[ContractSummary]:
    stmt = select(Contract).order_by(Contract.created_at.desc()).limit(200)
    if tier:
        stmt = stmt.where(Contract.risk_tier == tier)
    if status:
        stmt = stmt.where(Contract.status == status)
    if queue:
        stmt = stmt.where(Contract.queue == queue)
    if supplier and supplier.strip():
        stmt = stmt.where(func.lower(Contract.supplier_name).contains(supplier.strip().lower()))
    return [presenters.contract_summary(c) for c in db.scalars(stmt)]


@router.get("/{contract_id}", response_model=ContractDetail)
def get_contract(
    contract_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(current_user)
) -> ContractDetail:
    return presenters.contract_detail(get_or_404(db, Contract, contract_id, "Contract"))


@router.post("/{contract_id}/versions", status_code=202, response_model=ContractDetail)
def upload_version(
    contract_id: uuid.UUID,
    background: BackgroundTasks,
    file: UploadFile = File(..., description="Revised contract: PDF, DOCX or TXT"),
    ctx: AppContext = Depends(get_ctx),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> ContractDetail:
    require_roles(user, *UPLOAD_ROLES, message="Only Requesters, Reviewers and Admins can upload contracts.")
    contract = get_or_404(db, Contract, contract_id, "Contract")
    review = contract_service.add_version(db, ctx, user, contract, filename=file.filename or "", data=_read(ctx, file))
    background.add_task(run_review, ctx, review.id)
    db.refresh(contract)
    return presenters.contract_detail(contract)
