"""Offline provider that returns saved answers, for tests.

Answers are keyed by clause code and task kind:
    {"C1": {"extract": {...}, "classify": {...}}, ...}
A clause with no saved answer behaves as "not found".
"""

import json
import threading
from pathlib import Path


class FakeProvider:
    name = "fake:canned-responses"

    def __init__(self, responses: dict[str, dict[str, dict]]):
        self.responses = responses
        self.calls: list[str] = []
        self._lock = threading.Lock()

    @classmethod
    def from_file(cls, path: Path) -> "FakeProvider":
        return cls(json.loads(path.read_text()))

    def complete_json(self, system: str, user: str, *, schema: dict, task: str) -> dict:
        with self._lock:
            self.calls.append(task)
        kind, _, clause_code = task.partition(":")
        canned = self.responses.get(clause_code, {}).get(kind)
        if canned is None:
            return {"found": False, "source_text": "", "confidence": 0.0}
        return dict(canned)
