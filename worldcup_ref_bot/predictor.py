"""Lineup-based pre-match forecast: calls, offsides, and VAR involvement.

Runs once the starting lineups are published (~60–75 minutes before kickoff).
Combines three signals:

  1. Player tendencies — per-90 fouls committed/drawn, offsides, cards for the
     22 named starters.
  2. Team style — defensive line height (drives opponent offsides) and pressing
     intensity (drives foul volume).
  3. Referee tendencies — a whistle-happy ref converts more contact into calls;
     a review-prone ref raises the VAR index.

Outputs point estimates plus stable buckets so posts read the same way every
match. Bucket boundaries are fixed for the tournament — same reason the rating
system is versioned.
"""

from __future__ import annotations

from . import baselines
from .models import Fixture, Prediction, TeamLineup


def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def _bucket(value: float, edges: list[tuple[float, str]], top: str) -> str:
    for edge, label in edges:
        if value < edge:
            return label
    return top


def predict(
    fixture: Fixture,
    home: TeamLineup,
    away: TeamLineup,
    ref_tendencies: dict[str, float],
) -> Prediction:
    home_xi = home.starters()
    away_xi = away.starters()

    # --- Fouls / calls ---------------------------------------------------
    # Starters' per-90 foul rates sum to an expected contact count; the ref
    # factor scales it by how much of that contact this ref actually whistles.
    base_fouls = sum(p.fouls_per90 for p in home_xi) + sum(p.fouls_per90 for p in away_xi)
    press_factor = 1.0 + 0.15 * (home.pressing_intensity + away.pressing_intensity - 1.0)
    ref_fpm = ref_tendencies.get("fpm", baselines.FOULS_PER_MATCH)
    ref_factor = _clamp(ref_fpm / baselines.FOULS_PER_MATCH, 0.80, 1.25) if ref_fpm else 1.0
    stakes = 1.08 if fixture.knockout else 1.0
    fouls = base_fouls * press_factor * ref_factor * stakes

    # --- Cards ------------------------------------------------------------
    base_cards = sum(p.cards_per90 for p in home_xi) + sum(p.cards_per90 for p in away_xi)
    ref_ypm = ref_tendencies.get("ypm", baselines.YELLOWS_PER_MATCH)
    card_factor = _clamp(ref_ypm / baselines.YELLOWS_PER_MATCH, 0.75, 1.35) if ref_ypm else 1.0
    cards = base_cards * card_factor * stakes

    # --- Offsides -----------------------------------------------------------
    # A team's offside count is its attackers' habit scaled by how high the
    # OPPONENT defends: a high line catches runners, a deep block never does.
    home_off = sum(p.offsides_per90 for p in home_xi) * (0.6 + 0.8 * away.line_height)
    away_off = sum(p.offsides_per90 for p in away_xi) * (0.6 + 0.8 * home.line_height)
    offsides = home_off + away_off

    # --- VAR index (0–10) ---------------------------------------------------
    # Review-prone ref + penalty-box traffic + tight offside potential + stakes.
    reviews_pm = ref_tendencies.get("reviews_pm", baselines.VAR_REVIEWS_PER_MATCH)
    box_traffic = (
        sum(p.fouled_per90 for p in home_xi if p.position == "FW")
        + sum(p.fouled_per90 for p in away_xi if p.position == "FW")
    )
    var_index = _clamp(
        3.0 * (reviews_pm / baselines.VAR_REVIEWS_PER_MATCH)
        + 0.18 * box_traffic
        + 0.5 * (offsides / baselines.OFFSIDES_PER_MATCH)
        + (1.2 if fixture.knockout else 0.0),
        0.0,
        10.0,
    )

    drivers = _drivers(home, away, ref_factor, card_factor, offsides, reviews_pm)

    return Prediction(
        fouls=round(fouls, 1),
        cards=round(cards, 1),
        offsides=round(offsides, 1),
        var_index=round(var_index, 1),
        fouls_bucket=_bucket(fouls, [(20, "Low"), (27, "Average"), (34, "High")], "Whistle-fest"),
        cards_bucket=_bucket(cards, [(3.0, "Low"), (4.5, "Average"), (6.5, "High")], "Card-heavy"),
        offsides_bucket=_bucket(offsides, [(2.0, "Low"), (4.5, "Average"), (6.5, "High")], "Flag party"),
        var_bucket=_bucket(var_index, [(3.0, "Quiet booth"), (6.0, "Moderate"), (8.0, "Busy booth")], "VAR takeover"),
        drivers=tuple(drivers),
    )


def _drivers(
    home: TeamLineup,
    away: TeamLineup,
    ref_factor: float,
    card_factor: float,
    offsides: float,
    reviews_pm: float,
) -> list[str]:
    """Short, post-ready reasons behind the numbers (max 3, strongest first)."""
    candidates: list[tuple[float, str]] = []

    press = home.pressing_intensity + away.pressing_intensity
    if press >= 1.4:
        candidates.append((press, "both sides press high — contact everywhere"))
    if ref_factor >= 1.12:
        candidates.append((ref_factor, "ref whistles well above tournament average"))
    elif ref_factor <= 0.88:
        candidates.append((2 - ref_factor, "ref lets play run — expect fewer stoppages"))
    if card_factor >= 1.15:
        candidates.append((card_factor, "card-happy ref profile"))
    for lineup, opponent in ((home, away), (away, home)):
        if lineup.line_height >= 0.7:
            candidates.append(
                (lineup.line_height, f"{lineup.team} hold a high line — {opponent.team} runners will test it")
            )
    if offsides >= 5.0:
        candidates.append((offsides / 5, "offside-trap chess match incoming"))
    if reviews_pm >= 1.3:
        candidates.append((reviews_pm, "this ref's matches average 1+ VAR reviews"))

    candidates.sort(key=lambda c: c[0], reverse=True)
    return [text for _, text in candidates[:3]]
