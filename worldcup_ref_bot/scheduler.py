"""Main loop: watch remaining fixtures and fire the two pre-match posts.

Per fixture, two independent publications:
  crew     — ref + line judges thread, once appointments are known, from
             T-{ref_post_lead_min} (default 3h before kickoff).
  forecast — lineup-based prediction; polled from T-{lineup_watch_lead_min}
             and posted the moment both starting XIs appear (~T-60min).

State is persisted so restarts never double-post.
"""

from __future__ import annotations

import logging
import time
from datetime import datetime, timedelta, timezone

from .config import Config
from .formatter import format_crew_post, format_forecast_post, format_ref_post
from .pipeline import build_crew_report, build_prediction
from .poster import Poster
from .providers.base import DataProvider
from .storage import State

log = logging.getLogger("worldcup_ref_bot")


def _now() -> datetime:
    return datetime.now(timezone.utc)


def tick(provider: DataProvider, poster: Poster, state: State, config: Config) -> None:
    """One pass over the remaining fixtures. Extracted for testability."""
    now = _now()
    for fixture in provider.remaining_fixtures():
        kickoff = fixture.kickoff()
        if kickoff < now:
            continue

        crew_window = kickoff - timedelta(minutes=config.ref_post_lead_min)
        if now >= crew_window and not state.already_posted(fixture.match_id, "crew"):
            report = build_crew_report(provider, fixture)
            if report is None:
                log.info("%s: crew not appointed yet", fixture.match_id)
            else:
                poster.post_thread([format_ref_post(report), format_crew_post(report)])
                state.mark_posted(fixture.match_id, "crew")
                log.info("%s: crew thread posted", fixture.match_id)

        lineup_window = kickoff - timedelta(minutes=config.lineup_watch_lead_min)
        if now >= lineup_window and not state.already_posted(fixture.match_id, "forecast"):
            prediction = build_prediction(provider, fixture)
            if prediction is None:
                log.info("%s: lineups not out yet", fixture.match_id)
            else:
                poster.post_thread([format_forecast_post(fixture, prediction)])
                state.mark_posted(fixture.match_id, "forecast")
                log.info("%s: forecast posted", fixture.match_id)


def run(provider: DataProvider, poster: Poster, config: Config) -> None:
    state = State(config.state_file)
    log.info(
        "bot running (provider=%s, dry_run=%s, poll=%ss)",
        config.provider,
        config.dry_run,
        config.poll_seconds,
    )
    while True:
        try:
            tick(provider, poster, state, config)
        except Exception:
            log.exception("tick failed; retrying next poll")
        time.sleep(config.poll_seconds)
