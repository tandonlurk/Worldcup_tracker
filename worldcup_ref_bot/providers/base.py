"""Provider interface: everything the bot needs to know about the tournament.

Implementations: SampleProvider (bundled synthetic data, default) and
ApiFootballProvider (live data, needs API_FOOTBALL_KEY).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

from ..models import ARMatchRecord, Fixture, Official, RefMatchRecord, TeamLineup


class DataProvider(ABC):
    @abstractmethod
    def remaining_fixtures(self) -> list[Fixture]:
        """Fixtures not yet kicked off, soonest first."""

    @abstractmethod
    def officials(self, match_id: str) -> list[Official]:
        """Appointed crew for a match. Empty until FIFA publishes appointments
        (usually the day before the match)."""

    @abstractmethod
    def referee_history(self, official_id: str) -> list[RefMatchRecord]:
        """Historical matches taken charge of as main referee."""

    @abstractmethod
    def assistant_history(self, official_id: str) -> list[ARMatchRecord]:
        """Historical matches worked as assistant referee."""

    @abstractmethod
    def lineups(self, match_id: str) -> Optional[tuple[TeamLineup, TeamLineup]]:
        """(home, away) starting lineups with per-90 player stats and team
        style, or None until published (~60-75 min before kickoff)."""
