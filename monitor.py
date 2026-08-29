#!/usr/bin/env python3
"""Watch new public posts in r/mexicansilver using read-only Reddit OAuth."""

from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone


TOKEN_URL = "https://www.reddit.com/api/v1/access_token"
OAUTH_BASE_URL = "https://oauth.reddit.com"
DEFAULT_SUBREDDIT = "mexicansilver"
USER_AGENT = "moms-niche-scout/0.1 (read-only research)"


def required_environment(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def request_access_token() -> tuple[str, float]:
    client_id = required_environment("REDDIT_CLIENT_ID")
    client_secret = required_environment("REDDIT_CLIENT_SECRET")
    username = required_environment("REDDIT_USERNAME")
    password = required_environment("REDDIT_PASSWORD")

    credentials = base64.b64encode(
        f"{client_id}:{client_secret}".encode("utf-8")
    ).decode("ascii")
    body = urllib.parse.urlencode(
        {"grant_type": "password", "username": username, "password": password}
    ).encode("ascii")
    request = urllib.request.Request(
        TOKEN_URL,
        data=body,
        headers={
            "Authorization": f"Basic {credentials}",
            "User-Agent": USER_AGENT,
        },
        method="POST",
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)

    token = payload.get("access_token")
    if not token:
        raise RuntimeError(f"Reddit did not return an access token: {payload}")

    expires_in = float(payload.get("expires_in", 3600))
    return token, time.monotonic() + expires_in - 60


def fetch_new_posts(token: str, subreddit: str) -> list[dict[str, object]]:
    url = f"{OAUTH_BASE_URL}/r/{urllib.parse.quote(subreddit)}/new?limit=25"
    request = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "User-Agent": USER_AGENT,
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)
    return [child["data"] for child in payload["data"]["children"]]


def describe_post(post: dict[str, object]) -> str:
    created = datetime.fromtimestamp(
        float(post["created_utc"]), tz=timezone.utc
    ).isoformat()
    title = str(post["title"])
    permalink = str(post["permalink"])
    return f"[{created}] {title}\nhttps://www.reddit.com{permalink}"


def monitor(subreddit: str, interval: int) -> None:
    token = ""
    token_expires_at = 0.0
    seen: set[str] | None = None

    while True:
        try:
            if time.monotonic() >= token_expires_at:
                token, token_expires_at = request_access_token()

            posts = fetch_new_posts(token, subreddit)
            current_ids = {str(post["name"]) for post in posts}

            if seen is None:
                seen = current_ids
                print(f"Watching r/{subreddit}; baseline contains {len(seen)} posts.")
            else:
                new_posts = [
                    post for post in reversed(posts) if str(post["name"]) not in seen
                ]
                for post in new_posts:
                    print(describe_post(post), flush=True)
                seen.update(current_ids)

        except (OSError, RuntimeError, KeyError, ValueError, urllib.error.HTTPError) as error:
            print(f"Monitor error: {error}", file=sys.stderr, flush=True)

        time.sleep(interval)


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--subreddit", default=DEFAULT_SUBREDDIT)
    parser.add_argument("--interval", type=int, default=60)
    arguments = parser.parse_args()
    if arguments.interval < 30:
        parser.error("--interval must be at least 30 seconds")
    return arguments


if __name__ == "__main__":
    args = parse_arguments()
    try:
        monitor(args.subreddit, args.interval)
    except KeyboardInterrupt:
        print("\nStopped.")
