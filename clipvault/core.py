"""ClipVault core: JSON-backed clipboard history (stdlib only)."""
from __future__ import annotations

import json
import time
import uuid
from pathlib import Path

MAX_ENTRIES = 500


class Vault:
    def __init__(self, path: str | Path):
        self.path = Path(path).expanduser()
        self.entries: list[dict] = []
        if self.path.exists():
            try:
                data = json.loads(self.path.read_text(encoding="utf-8"))
                self.entries = data.get("entries", [])
            except (ValueError, OSError):
                self.entries = []

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            json.dumps({"entries": self.entries}, ensure_ascii=False, indent=2),
            encoding="utf-8")

    def add(self, text: str, pinned: bool = False) -> dict:
        text = text.strip()
        if not text:
            raise ValueError("text must not be empty")
        for e in self.entries:  # dedupe: move existing to top
            if e["text"] == text:
                e["ts"] = time.time()
                e["pinned"] = e["pinned"] or pinned
                self.entries.remove(e)
                self.entries.insert(0, e)
                self.save()
                return e
        entry = {"id": uuid.uuid4().hex[:8], "text": text,
                 "pinned": pinned, "ts": time.time()}
        self.entries.insert(0, entry)
        pinned_entries = [e for e in self.entries if e["pinned"]]
        rest = [e for e in self.entries if not e["pinned"]]
        self.entries = pinned_entries + rest[:MAX_ENTRIES]
        # keep pinned first in storage order too
        self.save()
        return entry

    def list(self, pinned_only: bool = False) -> list[dict]:
        items = [e for e in self.entries if e["pinned"] or not pinned_only]
        return sorted(items, key=lambda e: (not e["pinned"], -e["ts"]))

    def search(self, query: str) -> list[dict]:
        q = query.lower()
        return [e for e in self.list() if q in e["text"].lower()]

    def _find(self, entry_id: str) -> dict:
        for e in self.entries:
            if e["id"].startswith(entry_id):
                return e
        raise KeyError(entry_id)

    def set_pinned(self, entry_id: str, pinned: bool) -> dict:
        e = self._find(entry_id)
        e["pinned"] = pinned
        self.save()
        return e

    def delete(self, entry_id: str) -> dict:
        e = self._find(entry_id)
        self.entries.remove(e)
        self.save()
        return e

    def export(self, fmt: str = "json") -> str:
        items = self.list()
        if fmt == "json":
            return json.dumps(items, ensure_ascii=False, indent=2)
        if fmt == "txt":
            return "\n\n---\n\n".join(e["text"] for e in items)
        raise ValueError(f"unknown format: {fmt}")
