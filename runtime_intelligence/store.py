from __future__ import annotations
import json, threading, time
from collections import deque
from pathlib import Path
from typing import Any

class SampleStore:
    def __init__(self, directory: Path, history_limit: int = 3600):
        self.directory = directory
        self.directory.mkdir(parents=True, exist_ok=True)
        self.path = self.directory / "samples.jsonl"
        self.session_path = self.directory / "session.json"
        self.lock = threading.Lock()
        if isinstance(history_limit, bool) or not isinstance(history_limit, int):
            raise ValueError("history_limit must be an integer")
        self.history = deque(maxlen=max(1, history_limit))
        self.session = {"started_at": time.time(), "records_written": 0}

    def append(self, record: dict[str, Any]):
        encoded = json.dumps(record, separators=(",", ":"), ensure_ascii=False)
        with self.lock:
            with self.path.open("a", encoding="utf-8") as f:
                f.write(encoded + "\n")
            self.history.append(record)
            self.session["records_written"] += 1
            self.session["last_record_at"] = record.get("timestamp", time.time())
            self.session_path.write_text(json.dumps(self.session, indent=2), encoding="utf-8")

    def recent(self, seconds: float = 60):
        cutoff = time.time() - max(1, min(seconds, 86400))
        with self.lock:
            return [r for r in self.history if r.get("timestamp", 0) >= cutoff]

    def all_recent(self):
        with self.lock:
            return list(self.history)
