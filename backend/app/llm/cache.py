"""Caches model replies in the database (project document, Section 12.6).

The key is a hash of the model name, prompts and schema, so re-running the same contract
under the same playbook, prompt version and model costs nothing, while any change to
those produces a fresh call.
"""

import hashlib
import json

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from ..orm import LlmCache
from .base import LLMProvider


class CachedProvider:
    def __init__(self, inner: LLMProvider, session_factory: sessionmaker):
        self.inner = inner
        self.name = inner.name
        self._sessions = session_factory
        self.hits = 0

    def complete_json(self, system: str, user: str, *, schema: dict, task: str) -> dict:
        key = hashlib.sha256(
            json.dumps([self.inner.name, system, user, schema], sort_keys=True).encode()
        ).hexdigest()
        with self._sessions() as db:
            row = db.get(LlmCache, key)
            if row is not None:
                self.hits += 1
                return dict(row.response)

        result = self.inner.complete_json(system, user, schema=schema, task=task)

        with self._sessions() as db:
            db.add(LlmCache(key=key, model=self.inner.name, response=result))
            try:
                db.commit()
            except IntegrityError:  # another thread cached the same call first
                db.rollback()
        return result
