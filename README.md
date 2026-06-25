# reddit-lead-finder

A personal, **strictly read-only** Reddit monitoring script.

It uses [PRAW](https://praw.readthedocs.io/) with application-only
(read-only) authentication to watch a fixed set of public subreddits for
discussions about video creation, B-roll, faceless channels, and editing
pain points. When a new public post or comment matches one of the configured
keywords, it sends me a private alert (console log and/or a personal Discord
webhook) with a link to the thread — so I can read it and decide whether to
reply **manually, as myself**.

## Read-only by design

This tool **never** posts, comments, votes, or messages on Reddit. Its only
effect on the platform is reading public content.

- **App-only authentication.** It authenticates with a client id + secret +
  user agent only. No Reddit account is ever logged in, so PRAW's
  `reddit.read_only` flag is `True` and the client physically cannot perform
  write actions.
- **Hard guard.** On startup the script asserts `reddit.read_only` and
  **refuses to run** if the client is not read-only (see
  [`reddit_monitor.py`](reddit_monitor.py) → `build_reddit`).
- **No write API calls anywhere.** There are no calls to submit, reply,
  upvote, downvote, or send messages in the codebase.

## Data handling

- The only Reddit data retained is a **transient in-memory set of
  recently-seen IDs**, used purely to avoid duplicate alerts. It is bounded
  in size and **cleared on every restart**.
- Nothing is written to disk, **resold, shared, or used to train any model**.

## What it monitors

**Subreddits** (fixed list, identical to the Data API request):

`NewTubers`, `youtubers`, `PartneredYoutube`, `youtube`, `youtubeshorts`,
`Tiktokhelp`, `InstagramReels`, `SocialMediaMarketing`, `content_marketing`

**Keyword themes:** video creation, B-roll, stock footage, faceless channels,
and editing pain points. The full list lives in [`config.py`](config.py).

> Example matches: a NewTubers post asking *"what tool do you use to add
> b-roll to shorts?"*; a creator venting *"editing faceless videos takes me
> hours every day"*; someone asking where to find stock footage for Reels.
> In each case the script just notifies me with the link — it takes no action
> on Reddit itself.

## Rate limiting

The script streams new content with a delay between passes
(`POLL_INTERVAL_SECONDS` in `config.py`), keeping it comfortably under the
free 100 requests/minute limit.

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env
# edit .env with your Reddit app credentials (read-only; no password)
python reddit_monitor.py
```

Create a Reddit app of type **script** at
<https://www.reddit.com/prefs/apps> to obtain the client id and secret. Do
**not** add a password — this tool is read-only and never logs in.

## Configuration

All configuration is via environment variables (see
[`.env.example`](.env.example)):

| Variable | Required | Purpose |
| --- | --- | --- |
| `REDDIT_CLIENT_ID` | yes | Reddit app client id |
| `REDDIT_CLIENT_SECRET` | yes | Reddit app client secret |
| `REDDIT_USERNAME` | no | Registrant username; used only to build the User-Agent. Never logged in. |
| `REDDIT_USER_AGENT` | no | Override the generated User-Agent string |
| `DISCORD_WEBHOOK_URL` | no | Personal webhook for private alerts; console-only if unset |

## License

Personal project. Provided as-is.
