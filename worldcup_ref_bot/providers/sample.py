"""Bundled synthetic dataset so the whole pipeline runs with no API keys.

All names and numbers in data/sample/ are fictional — dry-run/demo use only.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from ..models import (
    ARMatchRecord,
    Fixture,
    LineupPlayer,
    Official,
    OfficialRole,
    RefMatchRecord,
    TeamLineup,
)
from .base import DataProvider

DEFAULT_DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "sample"


class SampleProvider(DataProvider):
    def __init__(self, data_dir: Path | str = DEFAULT_DATA_DIR):
        self.data_dir = Path(data_dir)

    def _load(self, name: str) -> dict:
        with open(self.data_dir / name, encoding="utf-8") as f:
            return json.load(f)

    def remaining_fixtures(self) -> list[Fixture]:
        raw = self._load("fixtures.json")["fixtures"]
        fixtures = [Fixture(**item) for item in raw]
        return sorted(fixtures, key=lambda fx: fx.kickoff_utc)

    def officials(self, match_id: str) -> list[Official]:
        raw = self._load("officials.json").get(match_id, [])
        return [
            Official(
                official_id=o["official_id"],
                name=o["name"],
                country=o["country"],
                role=OfficialRole(o["role"]),
            )
            for o in raw
        ]

    def referee_history(self, official_id: str) -> list[RefMatchRecord]:
        raw = self._load("ref_history.json").get(official_id, [])
        return [RefMatchRecord(**item) for item in raw]

    def assistant_history(self, official_id: str) -> list[ARMatchRecord]:
        raw = self._load("ar_history.json").get(official_id, [])
        return [ARMatchRecord(**item) for item in raw]

    def lineups(self, match_id: str) -> Optional[tuple[TeamLineup, TeamLineup]]:
        raw = self._load("lineups.json").get(match_id)
        if raw is None:
            return None
        return _parse_lineup(raw["home"]), _parse_lineup(raw["away"])


def _parse_lineup(raw: dict) -> TeamLineup:
    return TeamLineup(
        team=raw["team"],
        formation=raw["formation"],
        line_height=raw["line_height"],
        pressing_intensity=raw["pressing_intensity"],
        players=tuple(LineupPlayer(**p) for p in raw["players"]),
    )
