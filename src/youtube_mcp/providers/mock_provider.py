"""Deterministic, network-free YouTube provider used by tests."""

from typing import Any, Dict, Optional

from .base import BaseYouTubeProvider
from ..exceptions import (
    PrivateVideoError,
    RateLimitExceededError,
    VideoNotFoundError,
    YouTubeQuotaExceededError,
    YouTubeSignupRequiredError,
)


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
        self._playlists: Dict[str, Dict[str, Any]] = {}

    def _build_videos(self) -> list[Dict[str, Any]]:
        # Builds fifteen fake videos spanning two topics and several languages.
        topics = ["python", "music"]
        languages = ["en", "es", "fr", "de", "ja"]
        videos: list[Dict[str, Any]] = []
        for index in range(15):
            topic = topics[index % len(topics)]
            videos.append(
                {
                    "id": f"mock-{index + 1:02d}",
                    "title": f"{topic.title()} fixture video {index + 1}",
                    "description": f"Deterministic {topic} fixture video.",
                    "duration_seconds": 45 + index * 37,
                    "language": languages[index % len(languages)],
                    "channel_title": f"Mock {topic.title()} Channel",
                }
            )
        return videos

    def _maybe_fail(self, video_id: Optional[str] = None) -> None:
        # Raises a requested simulated provider failure without exposing secrets.
        mode = self.failure_mode
        if video_id in {"private-video", "private"} or mode in {
            "private",
            "privateVideo",
        }:
            raise PrivateVideoError("The requested video is private or unavailable.")
        if video_id in {"deleted-video", "deleted"} or mode in {
            "deleted",
            "videoNotFound",
        }:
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

    def search_videos(
        self, query: str, max_results: int = 25
    ) -> list[Dict[str, Any]]:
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
        self.quota_tracker.check_budget("read_list")
        self._maybe_fail()
        self.quota_tracker.consume_quota("read_list")
        return {"items": [dict(video) for video in self._videos[:max_results]]}

    def get_user_playlists(self) -> Dict[str, Any]:
        # Returns playlists created during this mock provider's lifetime.
        self.quota_tracker.check_budget("read_list")
        self._maybe_fail()
        self.quota_tracker.consume_quota("read_list")
        return {"items": [dict(item) for item in self._playlists.values()]}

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
