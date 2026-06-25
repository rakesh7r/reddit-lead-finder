#!/usr/bin/env python3
"""Personal, read-only Reddit lead finder.

This script uses PRAW with application-only (read-only) authentication to
stream new public submissions and comments from a fixed set of subreddits.
When the text of a post or comment matches one of the configured keywords,
it sends a private alert (console log and/or a personal Discord webhook)
containing a link to the thread, so the operator can read it and decide
whether to reply manually, as themselves.

Read-only by design
--------------------
* Authentication is app-only (client id + secret + user agent). No Reddit
  account is logged in, so ``reddit.read_only`` is True and the script
  physically cannot post, comment, vote, or message.
* The script asserts ``reddit.read_only`` on startup and refuses to run
  otherwise.
* The only Reddit data kept is a transient in-memory set of recently-seen
  IDs used to avoid duplicate alerts. It is cleared on restart and is never
  written to disk, resold, shared, or used to train any model.

Configuration comes entirely from environment variables (see .env.example).
"""

import os
import sys
import time
from collections import deque

import praw
import requests
from prawcore.exceptions import PrawcoreException

from config import KEYWORDS, POLL_INTERVAL_SECONDS, SUBREDDITS

# Keep dedup memory bounded so a long-running process does not grow forever.
_SEEN_MAXLEN = 5000


def _load_env_file(path: str = ".env") -> None:
    """Load KEY=VALUE pairs from a local .env file if present.

    Avoids a hard dependency on python-dotenv. Lines starting with '#' and
    blank lines are ignored. Existing environment variables take precedence.
    """
    if not os.path.exists(path):
        return
    with open(path, "r", encoding="utf-8") as handle:
        for raw in handle:
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            os.environ.setdefault(key, value)


def build_reddit() -> praw.Reddit:
    """Create a read-only PRAW client from environment variables.

    Raises SystemExit if required credentials are missing or if the resulting
    client is not read-only.
    """
    client_id = os.environ.get("REDDIT_CLIENT_ID")
    client_secret = os.environ.get("REDDIT_CLIENT_SECRET")
    # The registrant username is read from env config and only used to build a
    # descriptive, compliant User-Agent string. It is never logged in.
    username = os.environ.get("REDDIT_USERNAME", "anonymous")
    user_agent = os.environ.get(
        "REDDIT_USER_AGENT",
        f"script:reddit-lead-finder:v1.0 (read-only; by /u/{username})",
    )

    missing = [
        name
        for name, value in (
            ("REDDIT_CLIENT_ID", client_id),
            ("REDDIT_CLIENT_SECRET", client_secret),
        )
        if not value
    ]
    if missing:
        sys.exit(
            "Missing required environment variables: "
            + ", ".join(missing)
            + "\nCopy .env.example to .env and fill in your Reddit app credentials."
        )

    reddit = praw.Reddit(
        client_id=client_id,
        client_secret=client_secret,
        user_agent=user_agent,
    )

    # Hard guarantee: refuse to run if anything but read-only.
    if not reddit.read_only:
        sys.exit(
            "Refusing to run: the Reddit client is not in read-only mode. "
            "This tool must never have write access."
        )
    return reddit


def matched_keyword(text: str) -> str | None:
    """Return the first keyword found in text (case-insensitive), else None."""
    if not text:
        return None
    haystack = text.lower()
    for keyword in KEYWORDS:
        if keyword.lower() in haystack:
            return keyword
    return None


def send_alert(title: str, url: str, keyword: str, snippet: str) -> None:
    """Deliver a private alert via Discord webhook (if set) and the console.

    This is the only output of the program. It performs no action on Reddit.
    """
    message = (
        f"[match: {keyword}] {title}\n"
        f"{url}\n"
        f"> {snippet.strip()[:280]}"
    )
    print("\n" + message + "\n", flush=True)

    webhook_url = os.environ.get("DISCORD_WEBHOOK_URL")
    if not webhook_url:
        return
    try:
        requests.post(
            webhook_url,
            json={"content": message[:1900]},
            timeout=10,
        )
    except requests.RequestException as exc:  # pragma: no cover - best effort
        print(f"[warn] failed to deliver Discord alert: {exc}", flush=True)


def run(reddit: praw.Reddit) -> None:
    """Continuously stream submissions and comments and alert on matches."""
    subreddit = reddit.subreddit("+".join(SUBREDDITS))
    seen: deque[str] = deque(maxlen=_SEEN_MAXLEN)
    seen_set: set[str] = set()

    def remember(item_id: str) -> bool:
        """Record an id; return True if it was new (not a duplicate)."""
        if item_id in seen_set:
            return False
        if len(seen) == seen.maxlen:
            seen_set.discard(seen[0])
        seen.append(item_id)
        seen_set.add(item_id)
        return True

    print(
        "Read-only monitor started.\n"
        f"  read_only = {reddit.read_only}\n"
        f"  subreddits = {', '.join(SUBREDDITS)}\n"
        f"  keywords   = {len(KEYWORDS)} terms\n",
        flush=True,
    )

    # pause_after=-1 makes the streams non-blocking so we can interleave new
    # submissions and comments in a single loop without extra threads.
    submission_stream = subreddit.stream.submissions(
        pause_after=-1, skip_existing=True
    )
    comment_stream = subreddit.stream.comments(
        pause_after=-1, skip_existing=True
    )

    while True:
        try:
            for submission in submission_stream:
                if submission is None:
                    break
                if not remember(submission.id):
                    continue
                text = f"{submission.title}\n{submission.selftext or ''}"
                keyword = matched_keyword(text)
                if keyword:
                    send_alert(
                        title=submission.title,
                        url=f"https://www.reddit.com{submission.permalink}",
                        keyword=keyword,
                        snippet=submission.selftext or submission.title,
                    )

            for comment in comment_stream:
                if comment is None:
                    break
                if not remember(comment.id):
                    continue
                keyword = matched_keyword(comment.body)
                if keyword:
                    send_alert(
                        title=f"comment in r/{comment.subreddit.display_name}",
                        url=f"https://www.reddit.com{comment.permalink}",
                        keyword=keyword,
                        snippet=comment.body,
                    )

            time.sleep(POLL_INTERVAL_SECONDS)
        except KeyboardInterrupt:
            print("\nStopping (in-memory dedup state discarded).", flush=True)
            return
        except PrawcoreException as exc:
            # Network/API hiccup: back off and retry rather than crash.
            print(f"[warn] Reddit API error, backing off: {exc}", flush=True)
            time.sleep(max(POLL_INTERVAL_SECONDS, 30))


def main() -> None:
    _load_env_file()
    reddit = build_reddit()
    run(reddit)


if __name__ == "__main__":
    main()
