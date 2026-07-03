"""Live provider backed by API-Football (v3.football.api-sports.io).

Needs API_FOOTBALL_KEY in the environment. Data-mapping notes:

- Fixtures: GET /fixtures?league={WORLD_CUP_LEAGUE_ID}&season={SEASON} gives
  kickoff times, stage and the main referee name once appointed.
- Assistant referees / VAR officials are NOT exposed by API-Football. FIFA
  publishes the full crew in the official match sheet the day before; this
  provider reads them from a small local overrides file
  (data/live/officials_overrides.json) that you fill in per match (or wire up a
  scraper for FIFA's appointment PDFs — see SUGGESTIONS.md).
- Referee history: GET /fixtures?referee={name} then per-fixture statistics
  for fouls/cards; VAR events come from /fixtures/events (type "Var").
- Lineups: GET /fixtures/lineups/{id} appears ~20-60 min before kickoff.
  Player per-90 stats come from /players?id=...&season=... aggregated across
  the tournament + latest club season.

Responses are cached on disk so referee-history backfills don't burn the rate
limit (free tier: 100 req/day).
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Optional

import requests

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

BASE_URL = "https://v3.football.api-sports.io"
WORLD_CUP_LEAGUE_ID = 1
SEASON = 2026

# Style priors by team, maintained by hand (0..1). Anything missing falls back
# to a neutral 0.5 — refine as the tournament progresses.
STYLE_FILE = Path("data/live/team_styles.json")
OFFICIALS_OVERRIDES = Path("data/live/officials_overrides.json")
CACHE_DIR = Path(".cache/api_football")


class ApiFootballProvider(DataProvider):
    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or os.environ.get("API_FOOTBALL_KEY", "")
        if not self.api_key:
            raise RuntimeError("API_FOOTBALL_KEY is required for the api_football provider")
        CACHE_DIR.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------ http
    def _get(self, path: str, params: dict, cache_ttl: int | None = None) -> dict:
        key = path.strip("/").replace("/", "_") + "_" + "_".join(
            f"{k}-{v}" for k, v in sorted(params.items())
        )
        cache_file = CACHE_DIR / f"{key}.json"
        if cache_ttl and cache_file.exists():
            age = time.time() - cache_file.stat().st_mtime
            if age < cache_ttl:
                return json.loads(cache_file.read_text())
        resp = requests.get(
            f"{BASE_URL}{path}",
            params=params,
            headers={"x-apisports-key": self.api_key},
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
        if data.get("errors"):
            raise RuntimeError(f"API-Football error on {path}: {data['errors']}")
        cache_file.write_text(json.dumps(data))
        return data

    # -------------------------------------------------------------- fixtures
    def remaining_fixtures(self) -> list[Fixture]:
        data = self._get(
            "/fixtures",
            {"league": WORLD_CUP_LEAGUE_ID, "season": SEASON, "status": "NS"},
            cache_ttl=15 * 60,
        )
        fixtures = []
        for item in data.get("response", []):
            fx = item["fixture"]
            round_name = item["league"]["round"]
            fixtures.append(
                Fixture(
                    match_id=str(fx["id"]),
                    kickoff_utc=fx["date"],
                    stage=round_name,
                    home=item["teams"]["home"]["name"],
                    away=item["teams"]["away"]["name"],
                    venue=(fx.get("venue") or {}).get("name") or "TBC",
                    knockout="Group" not in round_name,
                )
            )
        return sorted(fixtures, key=lambda f: f.kickoff_utc)

    # -------------------------------------------------------------- officials
    def officials(self, match_id: str) -> list[Official]:
        officials: list[Official] = []

        # Main ref from the fixture payload once appointed.
        data = self._get("/fixtures", {"id": match_id}, cache_ttl=30 * 60)
        response = data.get("response", [])
        if response:
            ref_name = response[0]["fixture"].get("referee")
            if ref_name:
                # API-Football format: "Name, Country"
                name, _, country = ref_name.partition(",")
                officials.append(
                    Official(
                        official_id=_slug(name),
                        name=name.strip(),
                        country=country.strip() or "?",
                        role=OfficialRole.REFEREE,
                    )
                )

        # ARs + VAR from the manual overrides file (see module docstring).
        if OFFICIALS_OVERRIDES.exists():
            overrides = json.loads(OFFICIALS_OVERRIDES.read_text()).get(match_id, [])
            for o in overrides:
                officials.append(
                    Official(
                        official_id=o.get("official_id") or _slug(o["name"]),
                        name=o["name"],
                        country=o.get("country", "?"),
                        role=OfficialRole(o["role"]),
                    )
                )
        return officials

    # ---------------------------------------------------------------- history
    def referee_history(self, official_id: str) -> list[RefMatchRecord]:
        name = official_id.replace("-", " ")
        data = self._get("/fixtures", {"referee": name}, cache_ttl=24 * 3600)
        records = []
        for item in data.get("response", []):
            if item["fixture"]["status"]["short"] not in ("FT", "AET", "PEN"):
                continue
            fixture_id = item["fixture"]["id"]
            stats = self._fixture_discipline(fixture_id)
            if stats is None:
                continue
            records.append(
                RefMatchRecord(
                    match_id=str(fixture_id),
                    date=item["fixture"]["date"][:10],
                    competition=item["league"]["name"],
                    **stats,
                )
            )
        return records

    def _fixture_discipline(self, fixture_id: int) -> Optional[dict]:
        """Fouls/cards from statistics, penalties + VAR from the event feed."""
        stats_data = self._get(
            "/fixtures/statistics", {"fixture": fixture_id}, cache_ttl=30 * 24 * 3600
        )
        teams = stats_data.get("response", [])
        if len(teams) != 2:
            return None

        def stat(team: dict, name: str) -> int:
            for s in team.get("statistics", []):
                if s["type"] == name and s["value"] is not None:
                    return int(s["value"])
            return 0

        fouls = sum(stat(t, "Fouls") for t in teams)
        yellows = sum(stat(t, "Yellow Cards") for t in teams)
        reds = sum(stat(t, "Red Cards") for t in teams)

        events = self._get(
            "/fixtures/events", {"fixture": fixture_id}, cache_ttl=30 * 24 * 3600
        ).get("response", [])
        penalties = sum(
            1 for e in events if e["type"] == "Goal" and e["detail"] == "Penalty"
        ) + sum(1 for e in events if e["type"] == "Var" and "Penalty" in (e["detail"] or ""))
        var_events = [e for e in events if e["type"] == "Var"]
        overturns = sum(
            1
            for e in var_events
            if any(k in (e["detail"] or "") for k in ("cancelled", "Disallowed", "overturn"))
        )
        return {
            "fouls": fouls,
            "yellows": yellows,
            "reds": reds,
            "penalties": penalties,
            "var_reviews": len(var_events),
            "var_overturns": overturns,
        }

    def assistant_history(self, official_id: str) -> list[ARMatchRecord]:
        """No public API exposes AR assignments; keep a hand-maintained file
        data/live/ar_history.json in the same shape as the sample data."""
        path = Path("data/live/ar_history.json")
        if not path.exists():
            return []
        raw = json.loads(path.read_text()).get(official_id, [])
        return [ARMatchRecord(**item) for item in raw]

    # ---------------------------------------------------------------- lineups
    def lineups(self, match_id: str) -> Optional[tuple[TeamLineup, TeamLineup]]:
        data = self._get("/fixtures/lineups", {"fixture": match_id}, cache_ttl=120)
        response = data.get("response", [])
        if len(response) < 2:
            return None
        styles = json.loads(STYLE_FILE.read_text()) if STYLE_FILE.exists() else {}
        home = self._parse_team(response[0], styles)
        away = self._parse_team(response[1], styles)
        return home, away

    def _parse_team(self, raw: dict, styles: dict) -> TeamLineup:
        team_name = raw["team"]["name"]
        style = styles.get(team_name, {})
        players = []
        for entry in raw.get("startXI", []):
            p = entry["player"]
            players.append(self._player_stats(p["id"], p["name"], p.get("pos") or "MF"))
        return TeamLineup(
            team=team_name,
            formation=raw.get("formation") or "?",
            players=tuple(players),
            line_height=style.get("line_height", 0.5),
            pressing_intensity=style.get("pressing_intensity", 0.5),
        )

    def _player_stats(self, player_id: int, name: str, pos: str) -> LineupPlayer:
        data = self._get(
            "/players", {"id": player_id, "season": SEASON}, cache_ttl=24 * 3600
        )
        minutes = fouls = fouled = offsides = cards = 0
        for entry in data.get("response", []):
            for s in entry.get("statistics", []):
                minutes += s["games"]["minutes"] or 0
                fouls += s["fouls"]["committed"] or 0
                fouled += s["fouls"]["drawn"] or 0
                offsides += s.get("offsides") or 0
                cards += (s["cards"]["yellow"] or 0) + (s["cards"]["red"] or 0)
        nineties = max(minutes / 90.0, 1.0)
        position = {"G": "GK", "D": "DF", "M": "MF", "F": "FW"}.get(pos[:1], "MF")
        return LineupPlayer(
            name=name,
            position=position,
            fouls_per90=fouls / nineties,
            fouled_per90=fouled / nineties,
            offsides_per90=offsides / nineties,
            cards_per90=cards / nineties,
        )


def _slug(name: str) -> str:
    return "-".join(name.lower().split())
