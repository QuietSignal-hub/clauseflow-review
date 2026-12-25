"""Uploading contracts and revised versions (FR-01, FR-02, FR-03, FR-15)."""

import hashlib
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import audit
from ..config import CATEGORIES, CONTRACT_TYPES
from ..context import AppContext
from ..orm import Contract, DocumentPage, DocumentVersion, Review, User
from ..parsing import (
    CONTENT_TYPES,
    DocumentParseError,
    Page,
    UnsupportedFileType,
    extension,
    parse_document,
)
from ..storage import safe_filename
from .reviews import start_review


def validate_metadata(supplier_name: str, contract_type: str, category: str, estimated_value: float) -> None:
    errors = []
    if not supplier_name.strip():
        errors.append("Enter the supplier name.")
    if contract_type not in CONTRACT_TYPES:
        errors.append(f"Contract type must be one of: {', '.join(CONTRACT_TYPES)}.")
    if category not in CATEGORIES:
        errors.append(f"Category must be one of: {', '.join(CATEGORIES)}.")
    if estimated_value < 0:
        errors.append("Estimated value cannot be negative.")
    if errors:
        raise HTTPException(422, " ".join(errors))


def check_size(ctx: AppContext, data: bytes) -> None:
    limit = ctx.settings.max_upload_mb * 1024 * 1024
    if len(data) > limit:
        raise HTTPException(413, f"File is over the {ctx.settings.max_upload_mb} MB limit.")
    if not data:
        raise HTTPException(400, "The file is empty.")


def parse_upload(ctx: AppContext, filename: str, data: bytes) -> list[Page]:
    """Returns page text. An empty list means a scanned PDF that will be OCR'd in the background."""
    try:
        pages = parse_document(filename, data)
    except UnsupportedFileType as exc:
        raise HTTPException(400, str(exc)) from exc
    except DocumentParseError as exc:
        raise HTTPException(400, str(exc)) from exc
    except Exception as exc:  # corrupt files raise many different errors
        raise HTTPException(400, f"Could not read the file: {exc}") from exc

    if len(pages) > ctx.settings.max_pages:
        raise HTTPException(422, f"The document has {len(pages)} pages; the limit is {ctx.settings.max_pages}.")
    if not any(p.text.strip() for p in pages):
        if extension(filename) == ".pdf" and ctx.settings.ocr_enabled:
            return []
        raise HTTPException(
            422, "No text found in the file. Scanned PDFs need OCR, which is not configured on this server."
        )
    return pages


def _store_version(
    db: Session, ctx: AppContext, user: User, contract: Contract, version_no: int, filename: str, data: bytes, pages: list[Page]
) -> DocumentVersion:
    ext = extension(filename)
    clean_name = safe_filename(filename)
    blob_path = f"contracts/{contract.id}/v{version_no}/{clean_name}"
    ctx.storage.save(blob_path, data, CONTENT_TYPES.get(ext, "application/octet-stream"))
    version = DocumentVersion(
        contract=contract,
        version_no=version_no,
        filename=clean_name,
        content_type=CONTENT_TYPES.get(ext, "application/octet-stream"),
        blob_path=blob_path,
        sha256=hashlib.sha256(data).hexdigest(),
        size_bytes=len(data),
        page_count=len(pages),
        uploaded_by=user.id,
        uploader=user,
        pages=[DocumentPage(page_no=p.page_no, text=p.text) for p in pages],
    )
    db.add(version)
    return version


def create_contract(
    db: Session,
    ctx: AppContext,
    user: User,
    *,
    filename: str,
    data: bytes,
    supplier_name: str,
    contract_type: str,
    category: str,
    estimated_value: float,
) -> tuple[Contract, Review]:
    validate_metadata(supplier_name, contract_type, category, estimated_value)
    check_size(ctx, data)
    pages = parse_upload(ctx, filename, data)

    contract = Contract(
        uploaded_by=user.id,
        uploader=user,
        supplier_name=supplier_name.strip(),
        contract_type=contract_type,
        category=category,
        estimated_value=Decimal(str(estimated_value)),
        status="processing",
    )
    db.add(contract)
    db.flush()
    version = _store_version(db, ctx, user, contract, 1, filename, data, pages)
    db.flush()
    audit.record(
        db,
        event_type="contract.uploaded",
        entity_type="contract",
        entity_id=contract.id,
        user=user,
        payload={"filename": version.filename, "sha256": version.sha256, "pages": len(pages),
                 "supplier_name": contract.supplier_name, "contract_type": contract_type},
    )
    review = start_review(db, ctx, version, user)
    db.commit()
    return contract, review


def add_version(db: Session, ctx: AppContext, user: User, contract: Contract, *, filename: str, data: bytes) -> Review:
    if contract.status == "processing":
        raise HTTPException(409, "The current version is still being reviewed. Try again when it is ready.")
    check_size(ctx, data)
    pages = parse_upload(ctx, filename, data)
    next_no = (db.scalar(select(func.max(DocumentVersion.version_no)).where(DocumentVersion.contract_id == contract.id)) or 0) + 1
    version = _store_version(db, ctx, user, contract, next_no, filename, data, pages)
    db.flush()
    audit.record(
        db,
        event_type="contract.version_uploaded",
        entity_type="contract",
        entity_id=contract.id,
        user=user,
        payload={"version_no": next_no, "filename": version.filename, "sha256": version.sha256},
    )
    review = start_review(db, ctx, version, user)
    db.commit()
    return review
