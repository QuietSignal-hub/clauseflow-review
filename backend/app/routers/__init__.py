import uuid

from fastapi import HTTPException
from sqlalchemy.orm import Session


def get_or_404(db: Session, model, entity_id: uuid.UUID, label: str):
    obj = db.get(model, entity_id)
    if obj is None:
        raise HTTPException(404, f"{label} not found.")
    return obj
