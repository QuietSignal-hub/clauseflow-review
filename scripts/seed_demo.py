"""Load the three sample contracts into the local database so the app has data to show.

Usage: .venv/bin/python scripts/seed_demo.py
Uses the engine set in .env (LLM_PROVIDER; default rules baseline). Safe to run more than once:
it skips a sample whose supplier already exists.
"""

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "backend"))

from sqlalchemy import select  # noqa: E402

from app.config import Settings  # noqa: E402
from app.context import AppContext  # noqa: E402
from app.orm import Contract, User  # noqa: E402
from app.services.contracts import create_contract  # noqa: E402
from app.services.reviews import run_review  # noqa: E402

SAMPLES = [
    ("sample_supplier_msa.txt", "Apex Precision Castings", "MSA", "Direct materials", 480000),
    ("globex_services_agreement.txt", "Globex Logistics Services", "MSA", "Logistics", 220000),
    ("northfield_friendly_supply_agreement.txt", "Brightline Alloys", "Supply Agreement", "Direct materials", 650000),
]


def main() -> None:
    settings = Settings()
    if settings.auth_mode != "demo":
        raise SystemExit("seed_demo.py is for AUTH_MODE=demo.")
    ctx = AppContext(settings)
    ctx.startup()
    with ctx.session() as db:
        marcus = db.scalar(select(User).where(User.email == "marcus@northfield.example"))
        for filename, supplier, contract_type, category, value in SAMPLES:
            if db.scalar(select(Contract.id).where(Contract.supplier_name == supplier)):
                print(f"skip  {supplier} (already loaded)")
                continue
            contract, review = create_contract(
                db, ctx, marcus, filename=filename, data=(REPO / "samples" / filename).read_bytes(),
                supplier_name=supplier, contract_type=contract_type, category=category, estimated_value=value,
            )
            run_review(ctx, review.id)
            db.refresh(contract)
            print(f"added {supplier}: {contract.status}, tier {contract.risk_tier} (score {contract.risk_score})")
    print(f"Engine: {settings.engine_label}. Database: {settings.database_url}")


if __name__ == "__main__":
    main()
