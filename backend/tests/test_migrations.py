"""The Alembic migration matches the models and creates the audit guard and reporting views."""

import sqlite3

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext

from app import orm  # noqa: F401
from app.db import Base, make_engine, run_migrations


@pytest.fixture
def migrated(tmp_path):
    url = f"sqlite:///{tmp_path / 'migrated.db'}"
    run_migrations(url)
    return url, tmp_path / "migrated.db"


def test_migration_matches_models(migrated):
    url, _ = migrated
    engine = make_engine(url)
    with engine.connect() as connection:
        diff = compare_metadata(MigrationContext.configure(connection), Base.metadata)
    assert diff == []


def test_reporting_views_and_audit_guard(migrated):
    _, path = migrated
    db = sqlite3.connect(path)
    views = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='view'")}
    assert views == {"v_review_summary", "v_clause_findings", "v_reviewer_decisions"}
    db.execute(
        "INSERT INTO audit_events (id, entity_type, entity_id, event_type, payload, occurred_at) "
        "VALUES ('a', 'review', 'b', 'test', '{}', '2026-01-01 00:00:00')"
    )
    with pytest.raises(sqlite3.DatabaseError, match="append-only"):
        db.execute("UPDATE audit_events SET event_type = 'changed'")
    with pytest.raises(sqlite3.DatabaseError, match="append-only"):
        db.execute("DELETE FROM audit_events")


def test_app_startup_runs_migrations(tmp_path, settings):
    from fastapi.testclient import TestClient

    from app.main import create_app

    app = create_app(settings.model_copy(update={"auto_migrate": True,
                                                 "database_url": f"sqlite:///{tmp_path / 'startup.db'}"}))
    with TestClient(app) as client:
        assert client.get("/api/playbook", headers={"X-Demo-User": "priya@northfield.example"}).status_code == 200
