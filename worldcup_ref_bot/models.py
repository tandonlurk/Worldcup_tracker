"""Core data models shared by providers, ratings, predictor and formatter."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class OfficialRole(str, Enum):
    REFEREE = "REFEREE"
    ASSISTANT_1 = "ASSISTANT_1"   # line judge, senior side
    ASSISTANT_2 = "ASSISTANT_2"   # line judge
    FOURTH = "FOURTH"
    VAR = "VAR"
    AVAR = "AVAR"


@dataclass(frozen=True)
class Official:
    official_id: str
    name: str
    country: str
    role: OfficialRole


@dataclass(frozen=True)
class RefMatchRecord:
    """One historical match taken charge of by a main referee."""

    match_id: str
    date: str                 # ISO date, used for recency weighting
    competition: str
    fouls: int
    yellows: int
    reds: int
    penalties: int
    var_reviews: int          # on-field reviews + VAR-led checks that stopped play
    var_overturns: int        # on-field decisions reversed after review


@dataclass(frozen=True)
class ARMatchRecord:
    """One historical match worked by an assistant referee (line judge)."""

    match_id: str
    date: str
    flags: int                # offside flags raised
    correct_flags: int        # flags upheld after (semi-automated) review
    tight_calls: int          # decisions inside the tight-margin band
    tight_correct: int


@dataclass(frozen=True)
class LineupPlayer:
    name: str
    position: str             # GK / DF / MF / FW
    fouls_per90: float        # fouls committed
    fouled_per90: float       # fouls drawn
    offsides_per90: float
    cards_per90: float


@dataclass(frozen=True)
class TeamLineup:
    team: str
    formation: str
    players: tuple[LineupPlayer, ...]
    line_height: float        # 0.0 deep block .. 1.0 very high line
    pressing_intensity: float # 0.0 passive .. 1.0 all-out press

    def starters(self) -> tuple[LineupPlayer, ...]:
        return self.players[:11]


@dataclass(frozen=True)
class Fixture:
    match_id: str
    kickoff_utc: str          # ISO 8601
    stage: str                # e.g. "Round of 16"
    home: str
    away: str
    venue: str
    knockout: bool

    def kickoff(self) -> datetime:
        return datetime.fromisoformat(self.kickoff_utc)


@dataclass(frozen=True)
class SubScore:
    name: str
    value: float              # 0..100
    weight: float


@dataclass(frozen=True)
class Rating:
    """A WRB rating: one number, same scale for every official and every post."""

    score: int                # 0..100
    subscores: tuple[SubScore, ...]
    matches_sampled: int
    version: str


@dataclass(frozen=True)
class Prediction:
    fouls: float
    cards: float
    offsides: float
    var_index: float          # 0..10
    fouls_bucket: str
    cards_bucket: str
    offsides_bucket: str
    var_bucket: str
    drivers: tuple[str, ...] = field(default_factory=tuple)  # short human-readable reasons


@dataclass(frozen=True)
class CrewReport:
    """Everything needed to render the pre-match ref thread."""

    fixture: Fixture
    referee: Official
    referee_rating: Rating
    referee_fpm: float        # fouls called per match (career sample)
    referee_ypm: float
    referee_rpm: float
    assistants: tuple[tuple[Official, Optional[Rating]], ...]
    var_official: Optional[Official]
