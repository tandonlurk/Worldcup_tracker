"""WRB rating system — the single source of truth for official ratings.

Every rating the bot ever posts comes from this module, so the scale is
identical for all matches and all posts. The system is versioned: any change to
a formula, weight, or baseline requires bumping RATING_VERSION (see CLAUDE.md),
because ratings computed under different formulas are not comparable.

Main referee (0–100), weighted sub-scores:
  consistency (30%)  — how stable the card threshold is match to match.
                       Low standard deviation of yellows = players know what a
                       booking is from minute 1.
  accuracy    (30%)  — on-field decisions that survive VAR review. Every
                       overturn is a demonstrably wrong big call.
  control     (25%)  — matches that stay eleven-a-side and don't decay into
                       penalty chaos.
  flow        (15%)  — whistle rate near tournament baseline. Punishes both
                       whistle-happy refs and refs who let games get away.

Assistant referee / line judge (0–100):
  accuracy     (60%) — flags upheld by (semi-automated) offside review.
  tight calls  (20%) — record on margin-of-a-boot decisions specifically.
  decisiveness (20%) — flag rate near baseline: neither trigger-happy nor
                       deferring everything to VAR.
"""

from __future__ import annotations

import math
from typing import Sequence

from . import baselines
from .models import ARMatchRecord, Rating, RefMatchRecord, SubScore

RATING_VERSION = "WRB-v1"

# Sub-score weights (must each sum to 1.0).
REF_WEIGHTS = {"consistency": 0.30, "accuracy": 0.30, "control": 0.25, "flow": 0.15}
AR_WEIGHTS = {"accuracy": 0.60, "tight_calls": 0.20, "decisiveness": 0.20}

# Neutral score used when there is no evidence for a sub-score (e.g. an AR who
# has never had a tight call reviewed).
NEUTRAL = 70.0


def _clamp(value: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, value))


def _recency_weights(n: int) -> list[float]:
    """Weights for records sorted newest-first."""
    return [baselines.RECENCY_DECAY ** i for i in range(n)]


def _weighted_mean(values: Sequence[float], weights: Sequence[float]) -> float:
    total = sum(weights)
    if total == 0:
        return 0.0
    return sum(v * w for v, w in zip(values, weights)) / total


def _scale_around(value: float, anchor: float, tolerance: float) -> float:
    """100 at the anchor, falling linearly to 0 at |value - anchor| >= tolerance."""
    return _clamp(100.0 * (1.0 - abs(value - anchor) / tolerance))


def _sample(records: Sequence, key=lambda r: r.date) -> list:
    newest_first = sorted(records, key=key, reverse=True)
    return newest_first[: baselines.MAX_SAMPLE]


def rate_referee(records: Sequence[RefMatchRecord]) -> Rating:
    recs = _sample(records)
    if not recs:
        return Rating(score=0, subscores=(), matches_sampled=0, version=RATING_VERSION)

    w = _recency_weights(len(recs))
    fpm = _weighted_mean([r.fouls for r in recs], w)
    ypm = _weighted_mean([r.yellows for r in recs], w)
    rpm = _weighted_mean([r.reds for r in recs], w)
    ppm = _weighted_mean([r.penalties for r in recs], w)
    opm = _weighted_mean([r.var_overturns for r in recs], w)

    # Consistency: std dev of yellows per match. 0.5 std ≈ elite, 3.0 std ≈ 0.
    yellows = [r.yellows for r in recs]
    mean_y = sum(yellows) / len(yellows)
    std_y = math.sqrt(sum((y - mean_y) ** 2 for y in yellows) / len(yellows))
    consistency = _clamp(100.0 * (1.0 - std_y / 3.0))

    # Accuracy: each VAR overturn per match costs 55 points.
    accuracy = _clamp(100.0 - opm * 55.0)

    # Control: reds and excess penalties signal a match that got away.
    excess_pens = max(0.0, ppm - baselines.PENALTIES_PER_MATCH)
    control = _clamp(100.0 - rpm * 45.0 - excess_pens * 40.0)

    # Flow: whistle rate near tournament baseline.
    flow = _scale_around(fpm, baselines.FOULS_PER_MATCH, tolerance=16.0)

    subs = (
        SubScore("consistency", round(consistency, 1), REF_WEIGHTS["consistency"]),
        SubScore("accuracy", round(accuracy, 1), REF_WEIGHTS["accuracy"]),
        SubScore("control", round(control, 1), REF_WEIGHTS["control"]),
        SubScore("flow", round(flow, 1), REF_WEIGHTS["flow"]),
    )
    score = round(sum(s.value * s.weight for s in subs))
    return Rating(score=score, subscores=subs, matches_sampled=len(recs), version=RATING_VERSION)


def rate_assistant(records: Sequence[ARMatchRecord]) -> Rating:
    recs = _sample(records)
    if not recs:
        return Rating(score=0, subscores=(), matches_sampled=0, version=RATING_VERSION)

    total_flags = sum(r.flags for r in recs)
    correct_flags = sum(r.correct_flags for r in recs)
    tight = sum(r.tight_calls for r in recs)
    tight_correct = sum(r.tight_correct for r in recs)

    accuracy = 100.0 * correct_flags / total_flags if total_flags else NEUTRAL
    tight_score = 100.0 * tight_correct / tight if tight else NEUTRAL
    flags_pm = total_flags / len(recs)
    decisiveness = _scale_around(flags_pm, baselines.AR_FLAGS_PER_MATCH, tolerance=4.0)

    subs = (
        SubScore("accuracy", round(_clamp(accuracy), 1), AR_WEIGHTS["accuracy"]),
        SubScore("tight_calls", round(_clamp(tight_score), 1), AR_WEIGHTS["tight_calls"]),
        SubScore("decisiveness", round(decisiveness, 1), AR_WEIGHTS["decisiveness"]),
    )
    score = round(sum(s.value * s.weight for s in subs))
    return Rating(score=score, subscores=subs, matches_sampled=len(recs), version=RATING_VERSION)


def referee_tendencies(records: Sequence[RefMatchRecord]) -> dict[str, float]:
    """Recency-weighted per-match tendencies, used by posts and the predictor."""
    recs = _sample(records)
    if not recs:
        return {"fpm": 0.0, "ypm": 0.0, "rpm": 0.0, "ppm": 0.0, "reviews_pm": 0.0}
    w = _recency_weights(len(recs))
    return {
        "fpm": _weighted_mean([r.fouls for r in recs], w),
        "ypm": _weighted_mean([r.yellows for r in recs], w),
        "rpm": _weighted_mean([r.reds for r in recs], w),
        "ppm": _weighted_mean([r.penalties for r in recs], w),
        "reviews_pm": _weighted_mean([r.var_reviews for r in recs], w),
    }
