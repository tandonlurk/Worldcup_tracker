# CLAUDE.md — Agent rules for this repository

This file contains standing rules for Claude (and any other AI agent) working in
this repository. Read this file at the start of every task and follow every rule
below.

## Rules

1. **NEVER co-author yourself.** Do not add `Co-Authored-By: Claude ...` (or any
   other AI self-attribution trailer, session link, "Generated with" footer, or
   model identifier) to commit messages, PR titles, PR bodies, code comments, or
   any other artifact committed or pushed to this repository. Commits are
   authored by the repository owner only.
2. **Watch for new rules.** The owner will add more rules in future prompts.
   When a prompt contains a rule ("add a rule that ...", "from now on ..."),
   record it in this file under this Rules section and follow it from that point
   forward. Re-read this file before every task in case it changed.

## Project overview (context for agents)

- This repo is `worldcup_ref_bot`: an X (Twitter) bot that, before each
  remaining World Cup match, posts referee-crew statistics/ratings and a
  lineup-based match forecast (calls, offsides, VAR involvement).
- The rating system lives in `worldcup_ref_bot/ratings.py` and is **versioned**
  (`RATING_VERSION`). It must stay identical across all matches and all posts.
  If you change any formula, weight, or baseline, bump `RATING_VERSION` — never
  change scoring silently, or ratings across posts become incomparable.
- Tournament-wide constants live in `worldcup_ref_bot/baselines.py`.
- Tests are stdlib `unittest`: run `python3 -m unittest discover -s tests -v`.
  Run them before committing.
- Sample data in `data/sample/` is **synthetic** (fictional officials and
  numbers) — never present it as real statistics, and never post it to X
  outside dry-run mode.
