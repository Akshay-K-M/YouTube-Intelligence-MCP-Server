"""Deterministic, network-free YouTube provider used by tests."""

import math
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

from ..exceptions import (
    PrivateVideoError,
    RateLimitExceededError,
    VideoNotFoundError,
    YouTubeQuotaExceededError,
    YouTubeSignupRequiredError,
)
from .base import BaseYouTubeProvider

PAGE_SIZE = 50


def _pages(count: int) -> int:
    # Mirrors the real provider's page math so quota tests behave similarly.
    return math.ceil(count / PAGE_SIZE) if count > 0 else 0


class MockProvider(BaseYouTubeProvider):
    """Provides deterministic fixture data without contacting YouTube."""

    def __init__(
        self,
        quota_tracker: Optional[Any] = None,
        failure_mode: Optional[str] = None,
    ):
        # Creates fixture data and an optional deterministic failure mode.
        super().__init__(quota_tracker)
        self.failure_mode = failure_mode
        self._videos = self._build_videos()
        self._subscriptions = self._build_subscriptions()
        self._playlists: Dict[str, Dict[str, Any]] = {}

    def _build_videos(self) -> list[Dict[str, Any]]:
        # Builds fifteen fake videos: two topics, three channels per topic,
        # durations spanning every bucket plus one live (0s) item.
        topics = ["python", "music"]
        languages = ["en", "es", "fr", "de", "ja"]
        durations = [240, 540, 600, 900, 1200, 1800, 1801, 2400, 0, 3600]
        category_ids = {"python": "27", "music": "10"}  # 27 Education, 10 Music
        base_time = datetime(2024, 1, 1, tzinfo=timezone.utc)
        videos: list[Dict[str, Any]] = []
        for index in range(15):
            topic = topics[index % len(topics)]
            channel_number = index % 3
            videos.append(
                {
                    "id": f"mock-{index + 1:02d}",
                    "title": f"{topic.title()} fixture video {index + 1}",
                    "description": f"Deterministic {topic} fixture video.",
                    "duration_seconds": durations[index % len(durations)],
                    "language": languages[index % len(languages)],
                    "channel_id": f"UC-mock-{topic}-{channel_number}",
                    "channel_title": f"Mock {topic.title()} Channel {channel_number}",
                    "published_at": (base_time + timedelta(days=30 * index)).isoformat(),
                    "category_id": category_ids[topic],
                    "tags": [topic, "fixture"],
                }
            )
        return videos

    def _build_subscriptions(self) -> list[Dict[str, Any]]:
        # Five subscribed channels, subscribed about every four months from mid-2023.
        base = datetime(2023, 6, 1, tzinfo=timezone.utc)
        specs = [
            ("UC-sub-0", "Sub Channel 0", ["Knowledge"]),
            ("UC-sub-1", "Sub Channel 1", ["Music"]),
            ("UC-sub-2", "Sub Channel 2", ["Knowledge", "Technology"]),
            ("UC-sub-3", "Sub Channel 3", []),
            ("UC-sub-4", "Sub Channel 4", ["Music"]),
        ]
        return [
            {
                "channel_id": cid,
                "channel_title": title,
                "subscribed_at": (base + timedelta(days=120 * i)).isoformat(),
                "categories": cats,
            }
            for i, (cid, title, cats) in enumerate(specs)
        ]

    def _maybe_fail(self, video_id: Optional[str] = None) -> None:
        # Raises a requested simulated provider failure without exposing secrets.
        mode = self.failure_mode
        if video_id in {"private-video", "private"} or mode in {"private", "privateVideo"}:
            raise PrivateVideoError("The requested video is private or unavailable.")
        if video_id in {"deleted-video", "deleted"} or mode in {"deleted", "videoNotFound"}:
            raise VideoNotFoundError("The requested video was not found.")
        if mode == "quotaExceeded":
            raise YouTubeQuotaExceededError("YouTube API quota has been exceeded.")
        if mode == "youtubeSignupRequired":
            raise YouTubeSignupRequiredError("YouTube sign-up is required.")
        if mode == "rateLimitExceeded":
            raise RateLimitExceededError("YouTube API rate limit exceeded.")

    def get_video(self, video_id: str) -> Dict[str, Any]:
        # Returns one fixture video after applying quota and failure rules.
        self.quota_tracker.check_budget("read_list")
        self._maybe_fail(video_id)
        for video in self._videos:
            if video["id"] == video_id:
                self.quota_tracker.consume_quota("read_list")
                return dict(video)
        raise VideoNotFoundError("The requested video was not found.")

    def get_public_videos(self, video_ids: list[str]) -> list[dict[str, Any]]:
        ids = set(video_ids)
        calls = _pages(len(ids))
        if not calls:
            return []
        self.quota_tracker.check_budget("read_list", calls)
        self._maybe_fail()
        self.quota_tracker.consume_quota("read_list", calls)
        return [
            dict(video) for video in self._videos
            if video["id"] in ids and video.get("privacy_status", "public") == "public"
        ]

    def search_videos(self, query: str, max_results: int = 25) -> list[Dict[str, Any]]:
        # Searches fixture titles and descriptions with deterministic ordering.
        self.quota_tracker.check_budget("search")
        self._maybe_fail()
        normalized_query = query.lower()
        results = [
            dict(video)
            for video in self._videos
            if normalized_query in video["title"].lower()
            or normalized_query in video["description"].lower()
        ][:max_results]
        self.quota_tracker.consume_quota("search")
        return results

    def get_user_likes(self, max_results: int = 50) -> Dict[str, Any]:
        # Returns the first fixture videos as the mock user's liked videos.
        if max_results < 1:
            raise ValueError("max_results must be a positive integer")
        items = self._videos[:max_results]
        calls = _pages(len(items))
        self.quota_tracker.check_budget("read_list", calls)
        self._maybe_fail()
        self.quota_tracker.consume_quota("read_list", calls)
        return {"items": [dict(video) for video in items]}

    def get_user_subscriptions(self, max_results: int = 500) -> Dict[str, Any]:
        # Returns fixture subscriptions. Cost mirrors the real provider: pages plus channel batches.
        if max_results < 1:
            raise ValueError("max_results must be a positive integer")
        items = self._subscriptions[:max_results]
        calls = 2 * _pages(len(items))
        self.quota_tracker.check_budget("read_list", calls)
        self._maybe_fail()
        self.quota_tracker.consume_quota("read_list", calls)
        return {"items": [dict(s, categories=list(s["categories"])) for s in items]}

    def get_user_playlists(self, max_results: int = 50) -> Dict[str, Any]:
        # Returns normalized playlists created during this mock provider's lifetime.
        if max_results < 1:
            raise ValueError("max_results must be a positive integer")
        items = [
            {
                "id": p["id"],
                "title": p["title"],
                "description": p["description"],
                "item_count": len(p["video_ids"]),
                "privacy_status": "private",
            }
            for p in list(self._playlists.values())[:max_results]
        ]
        calls = max(1, _pages(len(items)))
        self.quota_tracker.check_budget("read_list", calls)
        self._maybe_fail()
        self.quota_tracker.consume_quota("read_list", calls)
        return {"items": items}

    def get_playlist_videos(self, playlist_id: str, max_items: int = 200) -> list[Dict[str, Any]]:
        # Returns fixture metadata for a playlist's videos, charging like the real API.
        if max_items < 1:
            raise ValueError("max_items must be a positive integer")
        if playlist_id not in self._playlists:
            raise VideoNotFoundError("The requested playlist was not found.")
        ids = self._playlists[playlist_id]["video_ids"][:max_items]
        calls = max(1, _pages(len(ids))) + _pages(len(ids))
        self.quota_tracker.check_budget("read_list", calls)
        self._maybe_fail()
        self.quota_tracker.consume_quota("read_list", calls)
        by_id = {v["id"]: v for v in self._videos}
        return [dict(by_id[i]) for i in ids if i in by_id]

    def create_playlist(self, title: str, description: str = "") -> str:
        # Creates a deterministic in-memory playlist and returns its identifier.
        self.quota_tracker.check_budget("write_playlist")
        self._maybe_fail()
        playlist_id = f"mock-playlist-{len(self._playlists) + 1:02d}"
        self._playlists[playlist_id] = {
            "id": playlist_id,
            "title": title,
            "description": description,
            "video_ids": [],
        }
        self.quota_tracker.consume_quota("write_playlist")
        return playlist_id

    def playlist_contains_video(self, playlist_id: str, video_id: str) -> bool:
        self.quota_tracker.check_budget("read_list")
        self._maybe_fail()
        if playlist_id not in self._playlists:
            raise VideoNotFoundError("The requested playlist was not found.")
        self.quota_tracker.consume_quota("read_list")
        return video_id in self._playlists[playlist_id]["video_ids"]

    def add_video_to_playlist(self, playlist_id: str, video_id: str) -> None:
        # Adds a known fixture video to an in-memory playlist.
        self.quota_tracker.check_budget("write_playlist_item")
        self._maybe_fail(video_id)
        if playlist_id not in self._playlists:
            raise VideoNotFoundError("The requested playlist was not found.")
        if not any(video["id"] == video_id for video in self._videos):
            raise VideoNotFoundError("The requested video was not found.")
        self._playlists[playlist_id]["video_ids"].append(video_id)
        self.quota_tracker.consume_quota("write_playlist_item")