"""Register the FR-1 tool and connect it to the YouTube provider."""

import os
from typing import Any

from google.auth.exceptions import GoogleAuthError
from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import StrictInt

from .exceptions import (
    PrivateVideoError,
    RateLimitExceededError,
    ReauthorizationRequiredError,
    VideoNotFoundError,
    YouTubeProviderError,
)
from .providers.base import QuotaExceededError, QuotaTracker
from .providers.youtube_provider import RealYouTubeProvider, _video_from_item
from .services.video_discovery import InvalidVideoInput, VideoDiscovery


class DiscoveryYouTubeProvider(RealYouTubeProvider):
    """Read seed privacy status in the same request as its metadata."""

    def get_video(self, video_id: str) -> dict[str, Any]:
        response = self._execute(
            "read_list",
            lambda: self.client.videos().list(
                part="snippet,contentDetails,status", id=video_id
            ),
        )
        items = response.get("items", [])
        if not items:
            raise VideoNotFoundError()
        item = items[0]
        if item.get("status", {}).get("privacyStatus") == "private":
            raise PrivateVideoError()
        return _video_from_item(item)


def _authenticated_provider(quota: QuotaTracker) -> RealYouTubeProvider:
    if not os.environ.get("GOOGLE_TOKEN_PATH"):
        raise ReauthorizationRequiredError("Set GOOGLE_TOKEN_PATH to your saved YouTube OAuth token.")
    try:
        return DiscoveryYouTubeProvider(quota)
    except (GoogleAuthError, OSError, ValueError) as error:
        raise ReauthorizationRequiredError("Could not load YouTube OAuth credentials.") from error


def register_video_discovery(server: FastMCP) -> None:
    discovery = VideoDiscovery(_authenticated_provider)

    @server.tool(
        annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=True),
        structured_output=True,
    )
    def find_similar_videos(
        video: str,
        limit: StrictInt = 10,
        language: str | None = None,
        max_duration_minutes: StrictInt | None = None,
    ) -> dict[str, Any]:
        """Rank videos similar to a YouTube video URL or ID using public metadata."""
        try:
            return discovery.find_similar_videos(video, limit, language, max_duration_minutes)
        except InvalidVideoInput as error:
            raise ToolError(str(error)) from error
        except (VideoNotFoundError, PrivateVideoError) as error:
            raise ToolError("not_found: the seed video is unavailable") from error
        except QuotaExceededError as error:
            raise ToolError("quotaExceeded: insufficient YouTube API quota") from error
        except RateLimitExceededError as error:
            raise ToolError("rateLimited: YouTube is rate limiting requests") from error
        except (ReauthorizationRequiredError, GoogleAuthError) as error:
            raise ToolError("authError: authorize the YouTube account and check GOOGLE_TOKEN_PATH") from error
        except (YouTubeProviderError, OSError, ValueError) as error:
            raise ToolError("apiError: the YouTube request failed") from error


