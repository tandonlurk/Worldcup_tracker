"""Tournament-wide baselines used by the rating system and the predictor.

These are the anchor points that make the rating scale comparable across every
match and every post. They are calibrated once per tournament from group-stage
aggregates and must not be tweaked match-to-match — see CLAUDE.md.
"""

# Main referee baselines (per match)
FOULS_PER_MATCH = 24.0
YELLOWS_PER_MATCH = 3.8
REDS_PER_MATCH = 0.16
PENALTIES_PER_MATCH = 0.30
VAR_REVIEWS_PER_MATCH = 0.9

# Assistant referee baselines (per match)
AR_FLAGS_PER_MATCH = 4.0

# Match-level baselines used by the predictor
OFFSIDES_PER_MATCH = 3.4

# Recency weighting: most recent match weight 1.0, each older match multiplied
# by this factor. Keeps ratings responsive without whiplash.
RECENCY_DECAY = 0.92

# Cap the historical sample so a 300-match veteran and a 12-match newcomer are
# rated on comparable evidence.
MAX_SAMPLE = 20
