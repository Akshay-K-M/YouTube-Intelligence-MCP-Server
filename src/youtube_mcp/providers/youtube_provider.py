"""Google YouTube Data API provider implementation."""

from dataclasses import dataclass, replace
import json
import re
import shlex
from typing import Any, Callable, Dict, Iterator, List, Optional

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

PAGE_SIZE = 50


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


def _batches(ids: List[str], size: int = PAGE_SIZE) -> Iterator[List[str]]:
    # Splits IDs into groups the API accepts in one call.
    for start in range(0, len(ids), size):
        yield ids[start:start + size]


def _topic_name(url: str) -> str:
    # Turns ".../wiki/Video_game_culture" into "Video game culture".
    return url.rstrip("/").rsplit("/", 1)[-1].replace("_", " ")


@dataclass(frozen=True)
class ChannelMetadata:
    channel_id: str
    title: str
    description: str = ""
    handle: str | None = None
    keywords: tuple[str, ...] = ()
    topics: tuple[str, ...] = ()
    subscribers: int | None = None
    uploads_playlist: str | None = None


class ChannelNotFound(YouTubeRequestError):
    """The requested seed channel is missing or unavailable."""


_CHANNEL_PARTS = "snippet,brandingSettings,topicDetails,statistics,contentDetails,status"


def _normalize_channel(item: dict) -> ChannelMetadata:
    snippet = item.get("snippet", {})
    statistics = item.get("statistics", {})
    branding = item.get("brandingSettings", {}).get("channel", {})
    keywords = branding.get("keywords") or ""
    try:
        tags = shlex.split(keywords)
    except ValueError:
        tags = keywords.split()
    subscribers = statistics.get("subscriberCount")
    if statistics.get("hiddenSubscriberCount") or subscribers is None:
        subscribers = None
    else:
        subscribers = int(subscribers)
    custom_url = snippet.get("customUrl") or ""
    return ChannelMetadata(
        channel_id=item["id"],
        title=snippet.get("title") or "",
        description=snippet.get("description") or "",
        handle=custom_url if custom_url.startswith("@") else None,
        keywords=tuple(tags),
        topics=tuple(_topic_name(topic) for topic in item.get("topicDetails", {}).get("topicCategories", [])),
        subscribers=subscribers,
        uploads_playlist=item.get("contentDetails", {}).get("relatedPlaylists", {}).get("uploads"),
    )


def _visible(item: dict) -> bool:
    return item.get("status", {}).get("privacyStatus") != "private"


def _was_not_found(error: YouTubeRequestError) -> bool:
    cause = error.__cause__
    return isinstance(cause, HttpError) and cause.status_code == 404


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

    def _execute(self, operation: str, request_factory: Callable[[], Any]) -> Dict[str, Any]:
        # Checks quota, constructs, and executes one request safely.
        self.quota_tracker.check_budget(operation)
        request = request_factory()
        try:
            response = request.execute()
        except HttpError as error:
            raise _map_http_error(error) from error
        self.quota_tracker.consume_quota(operation)
        return response

    def _paginate(
        self,
        operation: str,
        list_method: Callable[..., Any],
        max_items: int,
        **params: Any,
    ) -> List[Dict[str, Any]]:
        # Follows nextPageToken up to max_items, checking quota before every page.
        if max_items < 1:
            raise ValueError("max_items must be a positive integer")
        items: List[Dict[str, Any]] = []
        token: Optional[str] = None
        while len(items) < max_items:
            kwargs = dict(params, maxResults=min(PAGE_SIZE, max_items - len(items)))
            if token:
                kwargs["pageToken"] = token
            response = self._execute(operation, lambda kw=kwargs: list_method(**kw))
            items.extend(response.get("items", []))
            token = response.get("nextPageToken")
            if not token:
                break
        return items[:max_items]

    def _videos_by_ids(
        self, video_ids: List[str], *, public_only: bool = False
    ) -> List[Dict[str, Any]]:
        # One videos.list call per 50 IDs. Ask for visibility when it matters to the caller.
        parts = "snippet,contentDetails,status" if public_only else "snippet,contentDetails"
        videos: List[Dict[str, Any]] = []
        for batch in _batches(list(dict.fromkeys(video_ids))):
            response = self._execute(
                "read_list",
                lambda b=batch: self.client.videos().list(part=parts, id=",".join(b)),
            )
            videos.extend(
                _video_from_item(item)
                for item in response.get("items", [])
                if not public_only or item.get("status", {}).get("privacyStatus") == "public"
            )
        return videos

    def get_public_videos(self, video_ids: list[str]) -> list[dict[str, Any]]:
        return self._videos_by_ids(video_ids, public_only=True)

    def _channel_categories(self, channel_ids: List[str]) -> Dict[str, List[str]]:
        # One channels.list call per 50 channels (1 unit each) to read topic labels.
        result: Dict[str, List[str]] = {}
        for batch in _batches(list(dict.fromkeys(channel_ids))):
            response = self._execute(
                "read_list",
                lambda b=batch: self.client.channels().list(
                    part="topicDetails", id=",".join(b)
                ),
            )
            for item in response.get("items", []):
                topics = item.get("topicDetails", {}).get("topicCategories", [])
                result[item["id"]] = [_topic_name(url) for url in topics]
        return result

    def get_video(self, video_id: str) -> Dict[str, Any]:
        # Fetches and normalizes metadata for one YouTube video.
        response = self._execute(
            "read_list",
            lambda: self.client.videos().list(part="snippet,contentDetails", id=video_id),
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

    def get_channel(self, by: str, value: str) -> ChannelMetadata:
        try:
            response = self._execute(
                "read_list",
                lambda: self.client.channels().list(part=_CHANNEL_PARTS, **{by: value}),
            )
        except YouTubeRequestError as error:
            if _was_not_found(error):
                raise ChannelNotFound() from error
            raise
        items = response.get("items", [])
        if not items or not _visible(items[0]):
            raise ChannelNotFound()
        channel = _normalize_channel(items[0])
        if by == "forHandle" and channel.handle is None:
            channel = replace(channel, handle=value)
        return channel

    def search_channels(self, query: str) -> list[str]:
        response = self._execute(
            "search",
            lambda: self.client.search().list(part="snippet", q=query, type="channel", maxResults=25),
        )
        return [
            item["id"]["channelId"]
            for item in response.get("items", [])
            if item.get("id", {}).get("channelId")
        ][:25]

    def get_channels(self, channel_ids: tuple[str, ...]) -> list[ChannelMetadata]:
        response = self._execute(
            "read_list",
            lambda: self.client.channels().list(part=_CHANNEL_PARTS, id=",".join(channel_ids)),
        )
        return [_normalize_channel(item) for item in response.get("items", []) if _visible(item)]

    def recent_upload_titles(self, playlist_id: str) -> tuple[str, ...]:
        try:
            response = self._execute(
                "read_list",
                lambda: self.client.playlistItems().list(
                    part="snippet,status", playlistId=playlist_id, maxResults=5
                ),
            )
        except YouTubeRequestError as error:
            if _was_not_found(error):
                return ()
            raise
        return tuple(
            item["snippet"]["title"]
            for item in response.get("items", [])
            if item.get("status", {}).get("privacyStatus") == "public"
            and item.get("snippet", {}).get("title")
        )

    def get_user_likes(self, max_results: int = 50) -> Dict[str, Any]:
        # Returns normalized liked videos, following pages up to max_results.
        raw = self._paginate(
            "read_list",
            self.client.videos().list,
            max_results,
            part="snippet,contentDetails",
            myRating="like",
        )
        return {"items": [_video_from_item(item) for item in raw]}

    def get_user_subscriptions(self, max_results: int = 500) -> Dict[str, Any]:
        # Returns normalized subscriptions with topic labels for each channel.
        raw = self._paginate(
            "read_list",
            self.client.subscriptions().list,
            max_results,
            part="snippet",
            mine=True,
        )
        rows = []
        for sub in raw:
            snippet = sub.get("snippet", {})
            channel_id = snippet.get("resourceId", {}).get("channelId", "")
            if channel_id:
                rows.append((channel_id, snippet))
        categories = self._channel_categories([cid for cid, _ in rows])
        return {
            "items": [
                {
                    "channel_id": cid,
                    "channel_title": snippet.get("title", ""),
                    "subscribed_at": snippet.get("publishedAt", ""),
                    "categories": categories.get(cid, []),
                }
                for cid, snippet in rows
            ]
        }

    def get_user_playlists(self, max_results: int = 50) -> Dict[str, Any]:
        # Returns normalized playlists owned by the user. Video lists come from get_playlist_videos.
        raw = self._paginate(
            "read_list",
            self.client.playlists().list,
            max_results,
            part="snippet,contentDetails,status",
            mine=True,
        )
        return {
            "items": [
                {
                    "id": p.get("id", ""),
                    "title": p.get("snippet", {}).get("title", ""),
                    "description": p.get("snippet", {}).get("description", ""),
                    "item_count": int(p.get("contentDetails", {}).get("itemCount", 0)),
                    "privacy_status": p.get("status", {}).get("privacyStatus", ""),
                }
                for p in raw
            ]
        }

    def get_playlist_videos(self, playlist_id: str, max_items: int = 200) -> List[Dict[str, Any]]:
        # Lists a playlist's video IDs, then fetches their metadata in batches of 50.
        raw = self._paginate(
            "read_list",
            self.client.playlistItems().list,
            max_items,
            part="contentDetails",
            playlistId=playlist_id,
        )
        video_ids = [i.get("contentDetails", {}).get("videoId") for i in raw]
        return self._videos_by_ids([v for v in video_ids if v])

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

    def playlist_contains_video(self, playlist_id: str, video_id: str) -> bool:
        response = self._execute(
            "read_list",
            lambda: self.client.playlistItems().list(
                part="contentDetails", playlistId=playlist_id, videoId=video_id, maxResults=1
            ),
        )
        return bool(response.get("items"))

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
        "channel_id": snippet.get("channelId", ""),
        "channel_title": snippet.get("channelTitle", ""),
        "published_at": snippet.get("publishedAt", ""),
        "category_id": snippet.get("categoryId"),
        "tags": snippet.get("tags", []),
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
        "quotaExceeded": YouTubeQuotaExceededError("YouTube API quota has been exceeded."),
        "youtubeSignupRequired": YouTubeSignupRequiredError("YouTube sign-up is required."),
        "videoNotFound": VideoNotFoundError("The requested video was not found."),
        "rateLimitExceeded": RateLimitExceededError("YouTube API rate limit exceeded."),
        "privateVideo": PrivateVideoError("The requested video is private or unavailable."),
    }
    return mappings.get(reason, YouTubeRequestError("YouTube API request failed."))