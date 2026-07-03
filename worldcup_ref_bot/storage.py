"""Tiny JSON state store: which posts already went out for which match."""

from __future__ import annotations

import json
from pathlib import Path


class State:
    def __init__(self, path: str):
        self.path = Path(path)
        self._data: dict[str, list[str]] = {}
        if self.path.exists():
            self._data = json.loads(self.path.read_text())

    def already_posted(self, match_id: str, kind: str) -> bool:
        return kind in self._data.get(match_id, [])

    def mark_posted(self, match_id: str, kind: str) -> None:
        self._data.setdefault(match_id, [])
        if kind not in self._data[match_id]:
            self._data[match_id].append(kind)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self._data, indent=2))
