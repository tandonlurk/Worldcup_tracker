"""CLI entry point.

  python3 -m worldcup_ref_bot run                # scheduler loop
  python3 -m worldcup_ref_bot preview            # render all pending posts now
  python3 -m worldcup_ref_bot preview R16-07     # render posts for one match
"""

from __future__ import annotations

import logging
import sys

from .config import Config
from .formatter import format_thread
from .pipeline import build_crew_report, build_prediction
from .poster import build_poster
from .providers import build_provider
from .scheduler import run


def preview(config: Config, match_id: str | None) -> int:
    provider = build_provider(config.provider)
    poster = build_poster(dry_run=True)
    fixtures = provider.remaining_fixtures()
    if match_id:
        fixtures = [f for f in fixtures if f.match_id == match_id]
        if not fixtures:
            print(f"no upcoming fixture with match_id {match_id!r}", file=sys.stderr)
            return 1
    for fixture in fixtures:
        print(f"\n=== {fixture.home} vs {fixture.away} — {fixture.stage} @ {fixture.kickoff_utc} ===")
        report = build_crew_report(provider, fixture)
        if report is None:
            print("(crew not appointed yet)")
            continue
        prediction = build_prediction(provider, fixture)
        if prediction is None:
            print("(lineups not published yet — forecast post will follow)")
        poster.post_thread(format_thread(report, prediction))
    return 0


def main(argv: list[str]) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    config = Config.from_env()
    command = argv[0] if argv else "preview"
    if command == "preview":
        return preview(config, argv[1] if len(argv) > 1 else None)
    if command == "run":
        provider = build_provider(config.provider)
        poster = build_poster(dry_run=config.dry_run)
        run(provider, poster, config)
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
