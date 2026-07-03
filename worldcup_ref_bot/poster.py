"""Posting to X. DryRunPoster prints; XPoster threads via the v2 API.

Credentials (user-context OAuth 1.0a, needed for posting):
  X_API_KEY, X_API_SECRET, X_ACCESS_TOKEN, X_ACCESS_SECRET
"""

from __future__ import annotations

import os
from abc import ABC, abstractmethod


class Poster(ABC):
    @abstractmethod
    def post_thread(self, posts: list[str]) -> list[str]:
        """Publish posts as a reply chain, returning post ids."""


class DryRunPoster(Poster):
    def post_thread(self, posts: list[str]) -> list[str]:
        ids = []
        for i, post in enumerate(posts, 1):
            print(f"\n----- [dry-run] post {i}/{len(posts)} ({len(post)} chars) -----")
            print(post)
            ids.append(f"dry-{i}")
        print("-" * 50)
        return ids


class XPoster(Poster):
    def __init__(self):
        import tweepy  # only required when actually posting

        self.client = tweepy.Client(
            consumer_key=os.environ["X_API_KEY"],
            consumer_secret=os.environ["X_API_SECRET"],
            access_token=os.environ["X_ACCESS_TOKEN"],
            access_token_secret=os.environ["X_ACCESS_SECRET"],
        )

    def post_thread(self, posts: list[str]) -> list[str]:
        ids: list[str] = []
        reply_to: str | None = None
        for post in posts:
            resp = self.client.create_tweet(text=post, in_reply_to_tweet_id=reply_to)
            reply_to = resp.data["id"]
            ids.append(reply_to)
        return ids


def build_poster(dry_run: bool) -> Poster:
    return DryRunPoster() if dry_run else XPoster()
