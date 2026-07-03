# Suggestions

Ideas for making this bot better, and for sibling bots that could share its
plumbing (providers, rating engine, scheduler, poster).

## Making this bot better

### Data quality (highest impact)
- **Scrape FIFA's official appointment sheets.** The manual
  `officials_overrides.json` step is the bot's weakest link — appointments are
  published as match-sheet PDFs on FIFA's site the day before each game. A
  small parser would fully automate the crew thread and unlock reliable AR
  histories.
- **Build AR history from semi-automated offside (SAOT) events.** Broadcast
  data and FIFA's post-match reports say which flags were upheld/overturned;
  logging these per line judge would replace the hand-maintained
  `ar_history.json` and make AR accuracy a real measured number.
- **Weight referee history by competition level.** A calm night in a WC
  qualifier is not the same evidence as a calm night in a knockout match.
  Add a competition multiplier to the recency weights in `ratings.py`.
- **Blend club-season and tournament per-90s for players.** Group-stage
  samples are 3–4 matches; shrink player rates toward their club-season rates
  (a simple Bayesian prior) to stop one wild match dominating a forecast.
- **Auto-calibrate team style.** `line_height` / `pressing_intensity` are
  hand-set priors today. Both are derivable: offsides *won* per match proxies
  line height; PPDA (passes allowed per defensive action) proxies pressing.

### Model
- **Close the loop: score every forecast.** After full time, compare predicted
  fouls/cards/offsides/VAR to actuals, store the error, and post a weekly
  "how'd we do" thread. Nothing builds credibility like publishing your Brier
  score — and the error history tells you which coefficient to fix next.
- **Replace hand-tuned coefficients with a fitted model.** The predictor's
  weights (0.18 box traffic, 0.5 offside term…) are priors. With ~40 group
  matches of features + outcomes you can fit a Poisson regression per target
  and keep exactly the same post format.
- **Matchup awareness.** The model adds the two teams; it doesn't see
  *interactions* (e.g. a press-resistant #6 lowers foul counts against a
  pressing side). A simple style-vs-style adjustment matrix is a cheap upgrade.
- **Confidence intervals in posts.** "~28 fouls" reads better as "25–31" and
  is more honest for a 90-minute sample.

### Product / engagement
- **Post-match "receipts" quote-post.** Quote the forecast with actuals
  ("Called 28, got 26 🎯"). This is the single best engagement mechanic for a
  prediction account.
- **Live VAR-o-meter updates.** When a review actually happens, reply to the
  thread in real time ("VAR-o-meter said 7.4… review #1 at 34'").
- **Ref rating movement graphic.** A small image card showing the ref's WRB
  rating trend across the tournament (matplotlib → PNG → media upload).
- **Localize posts** for the participating countries' languages — WC audiences
  are the most international on the platform.

### Engineering
- **Move scheduling to cron/GitHub Actions** instead of a long-running loop —
  a 2-minute poll needs nothing resident.
- **Swap JSON state for SQLite** once post-match actuals and forecast-error
  history start accumulating.
- **Add a golden-file test** that renders every post type from the sample data
  and diffs against checked-in expected output, so format regressions are
  caught in review.
- **Rate-limit budget guard** for API-Football's free tier (100 req/day):
  count requests per day and degrade gracefully to cached data.

## Ideas for sibling bots (same plumbing, new formatter)

1. **Injury-time oracle** — predicts added time per half from substitutions,
   goals, VAR stoppages and the 4th official's history; posts at the 80'.
   Reuses: scheduler, poster, referee data.
2. **Set-piece threat bot** — pre-match thread on corner/free-kick conversion
   for both XIs once lineups drop ("62% of Team X's goals are set pieces").
   Reuses: lineup watcher, player-stats provider.
3. **Pen-taker intel bot** — the moment a penalty is awarded, instantly posts
   the likely taker's career pen record and keeper's save history. Latency is
   the product; the event feed already exists in the provider.
4. **Group-permutation bot** (next tournament) — live "as it stands" third-
   place qualification scenarios during simultaneous final group games.
5. **Substitution pattern bot** — each manager's sub timing distribution and
   its goal impact, posted at half-time.
6. **Discipline-risk bot** — players one yellow from suspension, weighted by
   their foul rate and the appointed ref's card factor — posts "walking a
   tightrope XI" the day before knockouts.

## Rules & conventions

Standing agent rules live in `CLAUDE.md` (no AI co-author trailers in commits;
new rules get recorded there as they arrive). The rating system is versioned —
never change formulas silently.
