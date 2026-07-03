"""Environment-driven configuration. See .env.example for every knob."""

from __future__ import annotations

import os
from dataclasses import dataclass


def _env_int(name: str, default: int) -> int:
    return int(os.environ.get(name, default))


def _env_bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() not in ("0", "false", "no", "")


@dataclass(frozen=True)
class Config:
    provider: str = "sample"
    dry_run: bool = True                  # never post for real unless explicitly disabled
    poll_seconds: int = 120
    ref_post_lead_min: int = 180          # crew thread goes out T-3h (appointments are out by then)
    lineup_watch_lead_min: int = 90       # start polling for lineups at T-90min
    state_file: str = ".state/posted.json"

    @classmethod
    def from_env(cls) -> "Config":
        return cls(
            provider=os.environ.get("WRB_PROVIDER", "sample"),
            dry_run=_env_bool("WRB_DRY_RUN", True),
            poll_seconds=_env_int("WRB_POLL_SECONDS", 120),
            ref_post_lead_min=_env_int("WRB_REF_POST_LEAD_MIN", 180),
            lineup_watch_lead_min=_env_int("WRB_LINEUP_WATCH_LEAD_MIN", 90),
            state_file=os.environ.get("WRB_STATE_FILE", ".state/posted.json"),
        )
