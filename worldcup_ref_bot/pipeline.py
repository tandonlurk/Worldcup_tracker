"""Glue between provider data and the rating/prediction/formatting layers."""

from __future__ import annotations

from typing import Optional

from .models import CrewReport, Fixture, OfficialRole, Prediction, Rating
from .predictor import predict
from .providers.base import DataProvider
from .ratings import rate_assistant, rate_referee, referee_tendencies


def build_crew_report(provider: DataProvider, fixture: Fixture) -> Optional[CrewReport]:
    """Assemble the ref-thread data. None until the main ref is appointed."""
    officials = provider.officials(fixture.match_id)
    referee = next((o for o in officials if o.role == OfficialRole.REFEREE), None)
    if referee is None:
        return None

    history = provider.referee_history(referee.official_id)
    tendencies = referee_tendencies(history)

    assistants: list[tuple] = []
    for official in officials:
        if official.role in (OfficialRole.ASSISTANT_1, OfficialRole.ASSISTANT_2):
            ar_history = provider.assistant_history(official.official_id)
            rating: Optional[Rating] = rate_assistant(ar_history) if ar_history else None
            assistants.append((official, rating))

    var_official = next((o for o in officials if o.role == OfficialRole.VAR), None)

    return CrewReport(
        fixture=fixture,
        referee=referee,
        referee_rating=rate_referee(history),
        referee_fpm=tendencies["fpm"],
        referee_ypm=tendencies["ypm"],
        referee_rpm=tendencies["rpm"],
        assistants=tuple(assistants),
        var_official=var_official,
    )


def build_prediction(provider: DataProvider, fixture: Fixture) -> Optional[Prediction]:
    """Forecast from confirmed lineups. None until both XIs are published."""
    lineups = provider.lineups(fixture.match_id)
    if lineups is None:
        return None
    home, away = lineups

    officials = provider.officials(fixture.match_id)
    referee = next((o for o in officials if o.role == OfficialRole.REFEREE), None)
    tendencies = (
        referee_tendencies(provider.referee_history(referee.official_id)) if referee else {}
    )
    return predict(fixture, home, away, tendencies)
