"""Render CrewReports and Predictions into X-ready posts (<= 280 chars each).

Every rating shown carries the rating-system version tag so followers can tell
when the scale changed. Layouts are fixed so all matches read identically.
"""

from __future__ import annotations

from .models import CrewReport, Fixture, Prediction, Rating

MAX_POST_LEN = 280


def _stars(score: int) -> str:
    """0–100 score to a 5-slot gauge, rounded to the nearest star."""
    filled = round(score / 20)
    return "★" * filled + "☆" * (5 - filled)


def _gauge(value: float, max_value: float, slots: int = 5) -> str:
    filled = round(slots * min(value, max_value) / max_value)
    return "🟩" * filled + "⬜" * (slots - filled)


def _fit(text: str) -> str:
    if len(text) <= MAX_POST_LEN:
        return text
    return text[: MAX_POST_LEN - 1].rstrip() + "…"


def _matchup(fixture: Fixture) -> str:
    return f"{fixture.home} vs {fixture.away} ({fixture.stage})"


def format_ref_post(report: CrewReport) -> str:
    r = report.referee
    rating = report.referee_rating
    lines = [
        f"🧑‍⚖️ REF WATCH — {_matchup(report.fixture)}",
        "",
        f"Referee: {r.name} ({r.country})",
        f"Rating: {rating.score}/100 {_stars(rating.score)} [{rating.version}]",
        f"Per match: {report.referee_fpm:.1f} fouls · {report.referee_ypm:.1f} yellows · {report.referee_rpm:.2f} reds",
        f"Sample: last {rating.matches_sampled} matches",
    ]
    return _fit("\n".join(lines))


def format_crew_post(report: CrewReport) -> str:
    lines = [f"🚩 THE CREW — {_matchup(report.fixture)}", ""]
    for official, rating in report.assistants:
        if rating is not None and rating.matches_sampled > 0:
            lines.append(f"AR {official.name} ({official.country}): {rating.score}/100 {_stars(rating.score)}")
        else:
            lines.append(f"AR {official.name} ({official.country}): unrated (no data)")
    if report.var_official is not None:
        lines.append(f"VAR: {report.var_official.name} ({report.var_official.country})")
    if report.assistants:
        version = next(
            (rt.version for _, rt in report.assistants if rt is not None),
            None,
        )
        if version:
            lines.append(f"[{version}] AR rating = offside accuracy on review")
    return _fit("\n".join(lines))


def format_forecast_post(fixture: Fixture, prediction: Prediction) -> str:
    lines = [
        f"🔮 FORECAST — {_matchup(fixture)}",
        "(from confirmed starting XIs)",
        "",
        f"Calls {_gauge(prediction.fouls, 40)} ~{prediction.fouls:.0f} fouls · {prediction.fouls_bucket}",
        f"Cards {_gauge(prediction.cards, 8)} ~{prediction.cards:.0f} · {prediction.cards_bucket}",
        f"Offsides {_gauge(prediction.offsides, 8)} ~{prediction.offsides:.0f} · {prediction.offsides_bucket}",
        f"VAR-o-meter {_gauge(prediction.var_index, 10)} {prediction.var_index:.1f}/10 · {prediction.var_bucket}",
    ]
    if prediction.drivers:
        lines += ["", f"Why: {prediction.drivers[0]}"]
    return _fit("\n".join(lines))


def format_thread(report: CrewReport, prediction: Prediction | None) -> list[str]:
    """Full pre-match thread. Forecast post is omitted until lineups exist."""
    posts = [format_ref_post(report), format_crew_post(report)]
    if prediction is not None:
        posts.append(format_forecast_post(report.fixture, prediction))
    return posts
