from abc import ABC, abstractmethod
from datetime import datetime, timezone
import logging
from typing import Any, Dict, Optional


class QuotaExceededError(Exception):
    # Raised when an API request would exceed the daily quota budget
    pass


class QuotaTracker:
    def __init__(self, daily_limit: int = 10000):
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
        self._reset_if_new_day()
        return self.daily_limit - self.current_usage


class BaseYouTubeProvider(ABC):
    """Abstract base class for external API provider isolation layer (SE-6)."""
    
    def __init__(self, quota_tracker: Optional[QuotaTracker] = None):
        self.quota_tracker = quota_tracker or QuotaTracker()

    @abstractmethod
    def get_user_likes(self, max_results: int = 50) -> Dict[str, Any]:
        pass

    @abstractmethod
    def get_user_playlists(self) -> Dict[str, Any]:
        pass