"""
YouTube Data API v3 wrapper.
Handles video metadata retrieval and paginated comment fetching.
"""
from __future__ import annotations

import logging
from typing import Any

import requests

logger = logging.getLogger(__name__)

_YT_BASE = "https://www.googleapis.com/youtube/v3"


class YouTubeService:
    """Client for the YouTube Data API v3."""

    def __init__(self, api_key: str) -> None:
        if not api_key:
            raise ValueError("YouTube API key is required.")
        self.api_key = api_key
        self.session = requests.Session()

    # ------------------------------------------------------------------
    # Public methods
    # ------------------------------------------------------------------

    def get_video_info(self, video_id: str) -> dict[str, Any]:
        """
        Fetch metadata for a single video.

        Returns a dict with id, title, channel, thumbnail, views, likes,
        comments, published_at.

        Raises ValueError for private/deleted videos.
        Raises requests.HTTPError for unexpected API failures.
        """
        resp = self.session.get(
            f"{_YT_BASE}/videos",
            params={
                "key": self.api_key,
                "id": video_id,
                "part": "snippet,statistics",
            },
            timeout=15,
        )
        self._raise_for_api_error(resp)
        data = resp.json()

        items = data.get("items", [])
        if not items:
            raise ValueError(
                f"Video '{video_id}' was not found, may be private, or has been deleted."
            )

        item = items[0]
        snippet = item["snippet"]
        stats = item.get("statistics", {})

        thumbnails = snippet.get("thumbnails", {})
        thumbnail = (
            thumbnails.get("maxres", {}).get("url")
            or thumbnails.get("high", {}).get("url")
            or thumbnails.get("medium", {}).get("url")
            or thumbnails.get("default", {}).get("url", "")
        )

        return {
            "id": video_id,
            "title": snippet.get("title", "Unknown Title"),
            "channel": snippet.get("channelTitle", "Unknown Channel"),
            "thumbnail": thumbnail,
            "published_at": snippet.get("publishedAt", ""),
            "views": int(stats.get("viewCount", 0)),
            "likes": int(stats.get("likeCount", 0)),
            "comments": int(stats.get("commentCount", 0)),
        }

    def get_comments(self, video_id: str, max_comments: int = 200) -> list[dict]:
        """
        Fetch up to max_comments top-level comments ordered by relevance.

        Paginates through the commentThreads endpoint until the limit is
        reached or there are no more pages.

        Raises ValueError for videos with disabled comments.
        """
        comments: list[dict] = []
        page_token: str | None = None

        while len(comments) < max_comments:
            fetch = min(100, max_comments - len(comments))
            params: dict = {
                "key": self.api_key,
                "videoId": video_id,
                "part": "snippet",
                "maxResults": fetch,
                "order": "relevance",
                "textFormat": "plainText",
            }
            if page_token:
                params["pageToken"] = page_token

            resp = self.session.get(
                f"{_YT_BASE}/commentThreads", params=params, timeout=15
            )
            self._raise_for_api_error(resp)
            data = resp.json()

            for item in data.get("items", []):
                top = item["snippet"]["topLevelComment"]["snippet"]
                comments.append(
                    {
                        "id": item["id"],
                        "text": top.get("textDisplay", ""),
                        "author": top.get("authorDisplayName", "Anonymous"),
                        "like_count": int(top.get("likeCount", 0)),
                        "reply_count": int(item["snippet"].get("totalReplyCount", 0)),
                        "published_at": top.get("publishedAt", ""),
                    }
                )

            page_token = data.get("nextPageToken")
            if not page_token:
                break

        logger.info("Fetched %d comments for video %s", len(comments), video_id)
        return comments[:max_comments]

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _raise_for_api_error(self, resp: requests.Response) -> None:
        """
        Translate YouTube API error responses into meaningful exceptions.
        """
        if resp.status_code == 200:
            return

        try:
            error_body = resp.json().get("error", {})
        except Exception:
            resp.raise_for_status()
            return

        reasons = [
            e.get("reason", "")
            for e in error_body.get("errors", [])
        ]
        message = error_body.get("message", "Unknown API error")

        if resp.status_code == 403:
            if "commentsDisabled" in reasons:
                raise ValueError("Comments are disabled for this video.")
            if "forbidden" in reasons or "quotaExceeded" in reasons:
                raise ValueError(
                    "YouTube API quota exceeded or access forbidden. "
                    "Check your API key and quota limits."
                )
            raise ValueError(f"YouTube API error (403): {message}")

        if resp.status_code == 400:
            raise ValueError(f"Bad request to YouTube API: {message}")

        resp.raise_for_status()
