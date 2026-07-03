# worldcup_ref_bot

An X (Twitter) bot that autoposts before every remaining World Cup match:

1. **Ref Watch thread** (~3h before kickoff, once FIFA appoints the crew) —
   the main referee's WRB rating and per-match tendencies, plus ratings for
   both line judges and the VAR official.
2. **Match Forecast** (the moment starting lineups drop, ~60–75 min before
   kickoff) — predicted call volume, cards, offsides, and a VAR-o-meter, built
   from the 22 named starters' per-90 stats, each team's style of play, and the
   appointed referee's tendencies.

Example output (synthetic demo data):

```
🧑‍⚖️ REF WATCH — Brazil vs Mexico (Round of 16)

Referee: M. Castellanos (Uruguay)
Rating: 87/100 ★★★★☆ [WRB-v1]
Per match: 25.2 fouls · 3.9 yellows · 0.16 reds
Sample: last 8 matches
```
```
🔮 FORECAST — Brazil vs Mexico (Round of 16)
(from confirmed starting XIs)

Calls 🟩🟩🟩⬜⬜ ~28 fouls · High
Cards 🟩🟩⬜⬜⬜ ~4 · Average
Offsides 🟩🟩🟩🟩⬜ ~6 · High
VAR-o-meter 🟩🟩🟩🟩⬜ 7.4/10 · Busy booth

Why: both sides press high — contact everywhere
```

## Quick start

```bash
# Zero-config demo over the bundled synthetic dataset
python3 -m worldcup_ref_bot preview

# Run the scheduler loop (dry-run by default: posts print to stdout)
python3 -m worldcup_ref_bot run

# Tests
python3 -m unittest discover -s tests -v
```

To go live: `cp .env.example .env`, fill in `API_FOOTBALL_KEY` and the X
credentials, set `WRB_PROVIDER=api_football`, watch a few dry-run cycles, then
set `WRB_DRY_RUN=0`.

## The WRB rating system

One versioned system (`WRB-v1`, `worldcup_ref_bot/ratings.py`) produces every
rating the bot posts, so a 78 in the round of 32 means exactly the same thing
as a 78 in the final. Formulas and weights never change mid-tournament; any
change bumps the version tag shown in posts.

**Main referee (0–100)** — recency-weighted over the last ≤20 matches:

| Sub-score | Weight | Measures |
|---|---|---|
| consistency | 30% | Std-dev of yellows per match — is the card threshold the same every night? |
| accuracy | 30% | On-field decisions surviving VAR review (each overturn is a proven wrong big call) |
| control | 25% | Red cards and excess penalties — matches that stay 11v11 |
| flow | 15% | Whistle rate near tournament baseline (24.0 fouls/match) |

**Line judges (0–100)**: offside-flag accuracy on review (60%), record on
tight-margin calls (20%), flag rate near baseline (20%).

Tournament baselines live in `worldcup_ref_bot/baselines.py`, calibrated once
from group-stage aggregates.

## The forecast model

`worldcup_ref_bot/predictor.py`, run only after both starting XIs are
confirmed:

- **Calls** — sum of the 22 starters' fouls-committed/90, scaled by combined
  pressing intensity, the ref's whistle rate vs baseline, and knockout stakes.
- **Cards** — starters' cards/90 scaled by the ref's yellows-per-match factor.
- **Offsides** — each team's attackers' offsides/90 scaled by how high the
  *opponent's* defensive line plays (a high line catches runners; a deep block
  never flags anyone).
- **VAR-o-meter (0–10)** — the ref's review rate, penalty-box traffic (forwards'
  fouled/90), tight-offside potential, and a knockout bump.

Point estimates are bucketed (`Low / Average / High / Whistle-fest`, etc.) with
fixed boundaries so posts read identically all tournament.

## Architecture

```
worldcup_ref_bot/
  providers/        data sources behind one interface
    sample.py         bundled synthetic dataset (default; runs offline)
    api_football.py   live data via API-Football + manual crew overrides
  ratings.py        WRB rating system (versioned — see CLAUDE.md)
  predictor.py      lineup-based forecast
  pipeline.py       provider data -> reports/predictions
  formatter.py      280-char post rendering
  poster.py         X API client + dry-run
  scheduler.py      poll loop with per-match posting windows
  storage.py        posted-state so restarts never double-post
data/sample/        synthetic demo data (fictional officials & players)
```

**Data caveats for live mode**: API-Football exposes the main referee but not
assistant referees or VAR officials — those come from
`data/live/officials_overrides.json`, which you fill from FIFA's official
appointment sheets (published the day before each match). AR history is
likewise hand-maintained (`data/live/ar_history.json`) until a scraper exists —
see SUGGESTIONS.md.

⚠️ Everything in `data/sample/` — officials, players, and every number — is
**fictional**, for demos and tests only. Never post it outside dry-run mode.
