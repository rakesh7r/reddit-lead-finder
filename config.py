"""Static configuration for the read-only Reddit monitor.

Nothing here causes any write action on Reddit. These are simply the
communities the script reads from and the keywords it watches for. Keep
this list identical to what is declared on the Reddit Data API request,
since a mismatch is a common reason access gets pulled.
"""

# Fixed set of public subreddits to monitor (read-only).
# This MUST match the subreddit list submitted on the Data API request.
SUBREDDITS = [
    "NewTubers",
    "youtubers",
    "PartneredYoutube",
    "youtube",
    "youtubeshorts",
    "Tiktokhelp",
    "InstagramReels",
    "SocialMediaMarketing",
    "content_marketing",
]

# Keyword themes: video creation, B-roll, faceless channels, and editing
# pain points. Matching is case-insensitive and done against the post/comment
# text. Multi-word phrases must appear as a contiguous substring.
KEYWORDS = [
    "b-roll",
    "b roll",
    "broll",
    "stock footage",
    "stock video",
    "faceless",
    "faceless channel",
    "faceless video",
    "editing takes",
    "editing is taking",
    "hours editing",
    "spend hours editing",
    "video editing",
    "edit my shorts",
    "edit my reels",
    "add b-roll",
    "where to find footage",
    "what tool do you use",
    "what editor",
    "which editor",
    "automate editing",
]

# Polling behaviour. The script streams new content with a pause between
# passes so it stays comfortably under the 100 requests/minute free limit.
POLL_INTERVAL_SECONDS = 10
