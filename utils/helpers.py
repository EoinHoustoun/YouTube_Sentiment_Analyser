"""
Shared utility functions: URL parsing, text cleaning, number formatting,
and timeline data building.
"""
from __future__ import annotations

import re
from datetime import datetime
from typing import Any
from urllib.parse import parse_qs, urlparse


# ---------------------------------------------------------------------------
# YouTube URL parsing
# ---------------------------------------------------------------------------

def parse_youtube_url(url: str) -> str | None:
    """
    Extract the 11-character video ID from any common YouTube URL format.

    Handles:
      - https://www.youtube.com/watch?v=VIDEO_ID
      - https://youtu.be/VIDEO_ID
      - https://youtube.com/shorts/VIDEO_ID
      - https://www.youtube.com/embed/VIDEO_ID
      - https://www.youtube.com/v/VIDEO_ID
      - Raw video ID (11 alphanumeric chars)
    """
    url = url.strip()

    # Bare video ID
    if re.fullmatch(r"[a-zA-Z0-9_-]{11}", url):
        return url

    parsed = urlparse(url)
    host = parsed.netloc.lower().lstrip("www.").lstrip("m.")

    if host in ("youtube.com", "youtube-nocookie.com"):
        if parsed.path == "/watch":
            params = parse_qs(parsed.query)
            vid = params.get("v", [None])[0]
            return vid if vid else None

        for prefix in ("/embed/", "/shorts/", "/v/", "/live/"):
            if parsed.path.startswith(prefix):
                raw = parsed.path[len(prefix):]
                return raw.split("/")[0].split("?")[0] or None

    if host == "youtu.be":
        raw = parsed.path.lstrip("/").split("?")[0]
        return raw if raw else None

    # Fallback regex for unusual formats
    match = re.search(r"(?:v=|youtu\.be/|embed/|shorts/|live/)([a-zA-Z0-9_-]{11})", url)
    return match.group(1) if match else None


# ---------------------------------------------------------------------------
# Text cleaning
# ---------------------------------------------------------------------------

def clean_text(text: str) -> str:
    """
    Normalise a YouTube comment for ML processing.
    Strips URLs, collapses whitespace. Keeps punctuation and emoji
    (the sentiment model handles these well).
    """
    # Strip URLs
    text = re.sub(r"https?://\S+", "", text)
    # Strip HTML entities
    text = re.sub(r"&\w+;", " ", text)
    # Collapse whitespace
    text = re.sub(r"\s+", " ", text).strip()
    return text


# ---------------------------------------------------------------------------
# Number formatting
# ---------------------------------------------------------------------------

def format_number(n: int | float) -> str:
    """Return a short human-readable representation (e.g. 1.5M, 23.4K)."""
    n = int(n)
    if n >= 1_000_000_000:
        return f"{n / 1_000_000_000:.1f}B"
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}K"
    return str(n)


# ---------------------------------------------------------------------------
# Timeline builder
# ---------------------------------------------------------------------------

def build_timeline_data(comments: list[dict[str, Any]]) -> dict[str, list]:
    """
    Group comments by month (YYYY-MM) and count occurrences.

    Returns {'labels': [...], 'values': [...]} sorted chronologically.
    Silently skips comments with missing or unparseable dates.
    """
    counts: dict[str, int] = {}

    for comment in comments:
        published = comment.get("published_at", "")
        if not published:
            continue
        try:
            dt = datetime.fromisoformat(published.replace("Z", "+00:00"))
            key = dt.strftime("%Y-%m")
            counts[key] = counts.get(key, 0) + 1
        except (ValueError, TypeError):
            continue

    items = sorted(counts.items())
    return {
        "labels": [k for k, _ in items],
        "values": [v for _, v in items],
    }
