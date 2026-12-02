from abc import ABC, abstractmethod
from datetime import datetime, timezone
import logging
from typing import Any, Dict, Optional


class QuotaExceededError(Exception):
    # Raised when an API request would exceed the daily quota budget
    pass


class QuotaTracker:
    def __init__(self, daily_limit: int = 10000):
        # Creates a tracker with the daily quota limit and zero usage.
        self.daily_limit = daily_limit
        self.current_usage = 0
        self.last_reset_date = datetime.now(timezone.utc).date()
        #Yt API v3 standard quota costs
        self.operation_costs = {
            "search": 100,
            "read_list": 1,           # videos.list, channels.list, playlists.list
            "write_playlist": 50,     # playlists.insert
            "write_playlist_item": 50 # playlistItems.insert
        }

    def _reset_if_new_day(self) -> None:
        # Resets current usage if the current UTC date has passed the last recorded date.
        today = datetime.now(timezone.utc).date()
        if today > self.last_reset_date:
            logging.info(f"New day detected ({today}). Resetting daily quota usage.")
            self.current_usage = 0
            self.last_reset_date = today

    def estimate_cost(self, operation: str, calls: int = 1) -> int:
        # Calculates the quota cost for one or more operations.
        return self.operation_costs.get(operation, 1) * calls

    def check_budget(self, operation: str, calls: int = 1) -> None:
        #Validates if an operation can run without exceeding the budget (TQ-6)
        self._reset_if_new_day()
        cost = self.estimate_cost(operation, calls)
        if self.current_usage + cost > self.daily_limit:
            logging.error(f"Quota rejected. Cost: {cost}, Remaining: {self.get_remaining_quota()}")
            raise QuotaExceededError(
                f"Workflow exceeds remaining budget of {self.get_remaining_quota()} units."
            )

    def consume_quota(self, operation: str, calls: int = 1) -> int:
        """Records the cost after a successful API call."""
        self.check_budget(operation, calls)
        cost = self.estimate_cost(operation, calls)
        self.current_usage += cost
        return self.current_usage

    def get_remaining_quota(self) -> int:
        # Returns the unused quota after resetting for a new UTC day.
        self._reset_if_new_day()
        return self.daily_limit - self.current_usage


class BaseYouTubeProvider(ABC):
    """Abstract base class for external API provider isolation layer (SE-6)."""

    def __init__(self, quota_tracker: Optional[QuotaTracker] = None):
        # Stores the shared quota tracker used by provider implementations.
        self.quota_tracker = quota_tracker or QuotaTracker()

    @abstractmethod
    def get_user_likes(self, max_results: int = 50) -> Dict[str, Any]:
        # Returns normalized videos liked by the authenticated user.
        pass

    @abstractmethod
    def get_user_subscriptions(self, max_results: int = 500) -> Dict[str, Any]:
        # Returns normalized channels the authenticated user subscribes to.
        pass

    @abstractmethod
    def get_user_playlists(self, max_results: int = 50) -> Dict[str, Any]:
        # Returns normalized playlists owned by the authenticated user (no video lists).
        pass

    @abstractmethod
    def get_playlist_videos(self, playlist_id: str, max_items: int = 200) -> list[Dict[str, Any]]:
        # Returns normalized metadata for the videos in one playlist.
        pass

    @abstractmethod
    def get_video(self, video_id: str) -> Dict[str, Any]:
        # Returns normalized metadata for one video.
        pass

    @abstractmethod
    def get_public_videos(self, video_ids: list[str]) -> list[dict[str, Any]]:
        """Fetch available public videos by ID, in batches."""
        pass

    @abstractmethod
    def search_videos(
        self, query: str, max_results: int = 25
    ) -> list[Dict[str, Any]]:
        # Searches for normalized video metadata.
        pass

    @abstractmethod
    def create_playlist(self, title: str, description: str = "") -> str:
        # Creates a playlist and returns its identifier.
        pass

    @abstractmethod
    def playlist_contains_video(self, playlist_id: str, video_id: str) -> bool:
        """Check whether a prior insert took effect."""
        pass

    @abstractmethod
    def add_video_to_playlist(self, playlist_id: str, video_id: str) -> None:
        # Adds a video to an existing playlist.
        pass