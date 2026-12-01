"""Persist successful action receipts so an interrupted job can resume."""
import hashlib
import json
import os
from pathlib import Path
import uuid


class ActionJournal:
    def __init__(self, path="journal.json"):
        self.path = Path(path)
        self.data = json.loads(self.path.read_text()) if self.path.exists() else {}
        if not self.data.get("job_id"):
            self.data = {"job_id": uuid.uuid4().hex, "calls": {}}

    def _key(self, name, arguments):
        payload = json.dumps([name, arguments], sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(payload.encode()).hexdigest()

    def lookup(self, name, arguments):
        return self.data["calls"].get(self._key(name, arguments))

    def record(self, name, arguments, result):
        if isinstance(result, str) and result.startswith("error:"):
            return
        if not self.data.get("job_id"):
            self.data = {"job_id": uuid.uuid4().hex, "calls": {}}
        self.data["calls"][self._key(name, arguments)] = {"result": result}
        self._save()

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(self.path.suffix + ".tmp")
        with temporary.open("w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temporary, self.path)

    def complete(self):
        self.data = {"job_id": None, "calls": {}}
        self._save()
