"""ClipVault core: JSON-backed clipboard history (stdlib only)."""
from __future__ import annotations

import json
import os
import shutil
import tempfile
import time
import uuid
from pathlib import Path

MAX_ENTRIES = 500


def _normalise(raw) -> list[dict]:
    """Keep only well-formed entries; fill defaults for missing fields.

    A hand-edited or older store should not crash every command just
    because one entry lacks ``pinned``/``ts`` or has a non-string text.
    """
    entries = []
    if not isinstance(raw, list):
        return entries
    for item in raw:
        if not isinstance(item, dict):
            continue
        text = item.get("text")
        if not isinstance(text, str) or not text.strip():
            continue
        entry_id = item.get("id")
        ts = item.get("ts")
        entries.append({
            "id": entry_id if isinstance(entry_id, str) and entry_id
                  else uuid.uuid4().hex[:8],
            "text": text,
            "pinned": bool(item.get("pinned", False)),
            "ts": ts if isinstance(ts, (int, float))
                  and not isinstance(ts, bool) else 0,
        })
    return entries


class Vault:
    def __init__(self, path: str | Path):
        self.path = Path(path).expanduser()
        self.entries: list[dict] = []
        self._corrupt = False
        if self.path.exists():
            try:
                data = json.loads(self.path.read_text(encoding="utf-8"))
                if not isinstance(data, dict):
                    raise ValueError("store is not a JSON object")
                self.entries = _normalise(data.get("entries", []))
            except (ValueError, OSError):
                # Do not silently discard a corrupt store: the next save
                # first copies it aside (see save()).
                self.entries = []
                self._corrupt = True

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self._corrupt and self.path.exists():
            stamp = time.strftime("%Y%m%d-%H%M%S")
            backup = self.path.with_name(f"{self.path.name}.corrupt-{stamp}.bak")
            shutil.copy2(self.path, backup)
            self._corrupt = False
        # Write to a temp file in the same directory, then replace, so a
        # crash mid-write cannot truncate the existing history.
        fd, tmp = tempfile.mkstemp(dir=self.path.parent,
                                   prefix=self.path.name + ".", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(json.dumps({"entries": self.entries},
                                    ensure_ascii=False, indent=2))
            os.replace(tmp, self.path)
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise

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
        """Exact id wins; a prefix must match exactly one entry.

        Previously ``delete demo`` silently deleted the first of
        demo0001/demo0002. Ambiguous prefixes now raise ValueError.
        """
        for e in self.entries:
            if e["id"] == entry_id:
                return e
        matches = [e for e in self.entries if e["id"].startswith(entry_id)]
        if not matches:
            raise KeyError(entry_id)
        if len(matches) > 1:
            ids = ", ".join(e["id"] for e in matches)
            raise ValueError(
                f"ambiguous id {entry_id!r} matches {len(matches)} "
                f"entries ({ids}); use a longer prefix")
        return matches[0]

    def get(self, entry_id: str) -> dict:
        return self._find(entry_id)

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
