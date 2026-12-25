"""Long-lived application state: settings, database, storage, and the review engine.

Created once per app. Expensive or credential-dependent pieces (storage client, model
provider) are built lazily on first use, so importing the app never needs cloud access.
"""

import logging
import threading

from sqlalchemy.orm import Session

from . import auth, db, playbook
from .config import Settings
from .engine import ReviewEngine, build_review_engine
from .storage import Storage, build_storage

log = logging.getLogger(__name__)


class AppContext:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.engine = db.make_engine(settings.database_url)
        self.session_factory = db.make_session_factory(self.engine)
        self.validator = auth.build_validator(settings)
        self._storage: Storage | None = None
        self._review_engine: ReviewEngine | None = None
        self._lock = threading.Lock()

    def session(self) -> Session:
        return self.session_factory()

    def startup(self) -> None:
        db.ensure_sqlite_dir(self.settings.database_url)
        if self.settings.auto_migrate:
            db.run_migrations(self.settings.database_url)
        with self.session() as session:
            playbook.seed_from_file(session, self.settings.playbook_path)
            if self.settings.auth_mode == "demo":
                auth.seed_demo_users(session)
        log.info("ClauseFlow ready: engine=%s auth=%s", self.settings.engine_label, self.settings.auth_mode)

    def shutdown(self) -> None:
        self.engine.dispose()

    @property
    def storage(self) -> Storage:
        with self._lock:
            if self._storage is None:
                self._storage = build_storage(self.settings)
            return self._storage

    @property
    def review_engine(self) -> ReviewEngine:
        with self._lock:
            if self._review_engine is None:
                self._review_engine = build_review_engine(self.settings, self.session_factory)
            return self._review_engine

    def use_review_engine(self, engine: ReviewEngine) -> None:
        """Swap the engine (tests, evaluation runs)."""
        with self._lock:
            self._review_engine = engine
