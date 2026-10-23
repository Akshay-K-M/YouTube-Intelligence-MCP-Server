"""Google YouTube Data API provider implementation."""

import json
import re
from typing import Any, Callable, Dict, Optional

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from .. import oauth
from ..exceptions import (
    PrivateVideoError,
    RateLimitExceededError,
    ReauthorizationRequiredError,
    VideoNotFoundError,
    YouTubeQuotaExceededError,
    YouTubeRequestError,
    YouTubeSignupRequiredError,
)
from .base import BaseYouTubeProvider


def parse_duration(duration: str) -> int:
    # Converts an ISO 8601 duration into whole seconds.
    match = re.fullmatch(
        r"P(?:(?P<days>\d+)D)?T(?:(?P<hours>\d+)H)?"
        r"(?:(?P<minutes>\d+)M)?(?:(?P<seconds>\d+)S)?",
        duration,
    )
    if not match or not any(match.group(name) for name in ("days", "hours", "minutes", "seconds")):
        raise ValueError(f"Invalid ISO 8601 duration: {duration}")
    values = {name: int(match.group(name) or 0) for name in match.groupdict()}
    return (
        values["days"] * 86400
        + values["hours"] * 3600
        + values["minutes"] * 60
        + values["seconds"]
    )


class RealYouTubeProvider(BaseYouTubeProvider):
    """Adapts the YouTube Data API to the provider interface."""

    def __init__(self, quota_tracker: Optional[Any] = None):
        # Builds an authenticated YouTube API client using OAuth credentials.
        super().__init__(quota_tracker)
        try:
            credentials = oauth.get_credentials()
        except oauth.ReauthRequired as error:
            raise ReauthorizationRequiredError(
                "YouTube authorization expired. Sign in again."
            ) from error
        self.client = build("youtube", "v3", credentials=credentials)

    def _execute(
        self, operation: str, request_factory: Callable[[], Any]
    ) -> Dict[str, Any]:
        # Checks quota, constructs, and executes one request safely.
        self.quota_tracker.check_budget(operation)
        request = request_factory()
        try:
            response = request.execute()
        except HttpError as error:
            raise _map_http_error(error) from error
        self.quota_tracker.consume_quota(operation)
        return response

    def get_video(self, video_id: str) -> Dict[str, Any]:
        # Fetches and normalizes metadata for one YouTube video.
        response = self._execute(
            "read_list",
            lambda: self.client.videos().list(
                part="snippet,contentDetails", id=video_id
            ),
        )
        items = response.get("items", [])
        if not items:
            raise VideoNotFoundError("The requested video was not found.")
        return _video_from_item(items[0])

    def search_videos(
        self, query: str, max_results: int = 25
    ) -> list[Dict[str, Any]]:
        # Searches YouTube and enriches results with batched video metadata.
        max_results = min(max_results, 50)
        response = self._execute(
            "search",
            lambda: self.client.search().list(
                part="snippet", q=query, type="video", maxResults=max_results
            ),
        )
        search_items = response.get("items", [])
        ids = [
            item.get("id", {}).get("videoId")
            for item in search_items
            if item.get("id", {}).get("videoId")
        ]
        if not ids:
            return []
        details_response = self._execute(
            "read_list",
            lambda: self.client.videos().list(
                part="snippet,contentDetails", id=",".join(ids)
            ),
        )
        details_by_id = {
            item.get("id"): _video_from_item(item)
            for item in details_response.get("items", [])
        }
        return [
            details_by_id[video_id]
            for video_id in ids
            if video_id in details_by_id
        ]

    def get_user_likes(self, max_results: int = 50) -> Dict[str, Any]:
        # Lists videos rated as liked by the authenticated user.
        response = self._execute(
            "read_list",
            lambda: self.client.videos().list(
                part="snippet,contentDetails", myRating="like", maxResults=max_results
            ),
        )
        return {
            "items": [
                _video_from_item(item) for item in response.get("items", [])
            ]
        }

    def get_user_playlists(self) -> Dict[str, Any]:
        # Returns the first page (up to 50 playlists) in the raw API shape; use len(items), not pageInfo.totalResults.
        return self._execute(
            "read_list",
            lambda: self.client.playlists().list(
                part="snippet", mine=True, maxResults=50
            ),
        )

    def create_playlist(self, title: str, description: str = "") -> str:
        # Creates a YouTube playlist and returns its identifier.
        response = self._execute(
            "write_playlist",
            lambda: self.client.playlists().insert(
                part="snippet,status",
                body={
                    "snippet": {"title": title, "description": description},
                    "status": {"privacyStatus": "private"},
                },
            ),
        )
        return response["id"]

    def add_video_to_playlist(self, playlist_id: str, video_id: str) -> None:
        # Adds a YouTube video to a playlist.
        self._execute(
            "write_playlist_item",
            lambda: self.client.playlistItems().insert(
                part="snippet",
                body={
                    "snippet": {
                        "playlistId": playlist_id,
                        "resourceId": {"kind": "youtube#video", "videoId": video_id},
                    }
                },
            ),
        )


def _video_from_item(item: Dict[str, Any], search_result: bool = False) -> Dict[str, Any]:
    # Converts a YouTube API video or search item into the provider schema.
    snippet = item.get("snippet", {})
    content_details = item.get("contentDetails", {})
    resource_id = item.get("id", {})
    video_id = resource_id.get("videoId") if search_result else resource_id
    return {
        "id": video_id,
        "title": snippet.get("title", ""),
        "description": snippet.get("description", ""),
        "duration_seconds": parse_duration(content_details.get("duration", "PT0S")),
        "language": snippet.get("defaultAudioLanguage")
        or snippet.get("defaultLanguage")
        or "",
        "channel_title": snippet.get("channelTitle", ""),
    }


def _map_http_error(error: HttpError) -> Exception:
    # Maps known Google API reasons to safe provider exceptions.
    reason = ""
    try:
        payload = json.loads(error.content.decode("utf-8"))
        details = payload.get("error", {}).get("errors", [])
        if details:
            reason = str(details[0].get("reason", ""))
    except (AttributeError, TypeError, ValueError):
        pass
    if not reason:
        reason = str(getattr(error, "reason", ""))
    mappings = {
        "quotaExceeded": YouTubeQuotaExceededError(
            "YouTube API quota has been exceeded."
        ),
        "youtubeSignupRequired": YouTubeSignupRequiredError(
            "YouTube sign-up is required."
        ),
        "videoNotFound": VideoNotFoundError("The requested video was not found."),
        "rateLimitExceeded": RateLimitExceededError(
            "YouTube API rate limit exceeded."
        ),
        "privateVideo": PrivateVideoError(
            "The requested video is private or unavailable."
        ),
    }
    return mappings.get(reason, YouTubeRequestError("YouTube API request failed."))
