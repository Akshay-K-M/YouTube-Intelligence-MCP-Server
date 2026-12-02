"""FastMCP server: discovery (FR-1/FR-2), playlists (FR-5), recommendations (FR-3), engagement (FR-4)."""

from pathlib import Path
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parents[2] / ".env")

from datetime import date
from threading import RLock
from typing import Optional

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from pydantic import StrictBool, StrictInt

from youtube_mcp.exceptions import ReauthorizationRequiredError, YouTubeProviderError
from youtube_mcp.mcp_resources import register_resources
from youtube_mcp.providers.base import QuotaExceededError, QuotaTracker
from youtube_mcp.providers.youtube_provider import RealYouTubeProvider
from youtube_mcp.services.analytics import Period
from youtube_mcp.services.engagement import ALL_SOURCES, build_engagement_report
from youtube_mcp.services.playlist import (
    PlaylistConstraints,
    RankedVideoIds,
    build_draft_playlist,
    check_draft_budget,
    confirm_and_create,
)
from youtube_mcp.services.recommendations import recommend_videos
from youtube_mcp.video_discovery_tool import register_discovery

MAX_RECOMMENDATION_QUERY = 200
MAX_PERIODS = 10
QUOTA_MESSAGE = "The daily YouTube API quota would be exceeded. Try again after it resets."

mcp = FastMCP("YouTube Intelligence")
_quota = QuotaTracker()
_workflow_lock = RLock()
register_discovery(mcp, _quota, _workflow_lock)
register_resources(mcp, _quota, _workflow_lock)

_shared_provider: Optional[RealYouTubeProvider] = None


def _provider() -> RealYouTubeProvider:
    # One provider for the whole server, so the daily quota is shared across calls.
    global _shared_provider
    if _shared_provider is None:
        _shared_provider = RealYouTubeProvider(quota_tracker=_quota)
    return _shared_provider


def _error(code: str, message: str) -> dict:
    return {"error": {"code": code, "message": message}}


def _provider_error(error: Exception) -> dict:
    # Maps sign-in and provider failures to safe, structured errors.
    if isinstance(error, QuotaExceededError):
        return _error("quota_exceeded", QUOTA_MESSAGE)
    if isinstance(error, ReauthorizationRequiredError):
        return _error("reauthorization_required", "YouTube sign-in has expired. Sign in again.")
    if isinstance(error, YouTubeProviderError):
        return _error("provider_error", str(error))
    raise error


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=True))
def propose_playlist(
    topic: str,
    total_minutes: StrictInt,
    max_video_minutes: StrictInt,
    language: Optional[str] = None,
    candidate_video_ids: RankedVideoIds | None = None,
) -> dict:
    """Preview a playlist. Pass FR-1 video IDs in ranked order to give them priority."""
    constraints = PlaylistConstraints(
        topic=topic,
        total_duration_seconds=total_minutes * 60,
        max_video_seconds=max_video_minutes * 60,
        language=language,
        candidate_video_ids=candidate_video_ids or [],
    )
    with _workflow_lock:
        check_draft_budget(_quota, bool(constraints.candidate_video_ids))
        return build_draft_playlist(_provider(), constraints)


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=False, openWorldHint=True))
def confirm_and_create_playlist(draft_id: str, confirmed: StrictBool) -> dict:
    """Create the exact draft after explicit user approval."""
    with _workflow_lock:
        return confirm_and_create(_provider(), draft_id, confirmed)


@mcp.tool()
def get_video_recommendations(
    query: str,
    top_n: int = 10,
    exclude_liked: bool = True,
    sources: Optional[list[str]] = None,
) -> dict:
    if not isinstance(query, str) or not query.strip():
        return _error("invalid_input", "query must be a non-empty string.")
    cleaned = query.strip()
    if len(cleaned) > MAX_RECOMMENDATION_QUERY:
        return _error("invalid_input", f"query must be at most {MAX_RECOMMENDATION_QUERY} characters.")
    try:
        with _workflow_lock:
            results = recommend_videos(
                _provider(),
                cleaned,
                top_n=top_n,
                exclude_liked=exclude_liked,
                sources=tuple(sources) if sources else ALL_SOURCES,
            )
    except ValueError as error:
        return _error("invalid_input", str(error))
    except (QuotaExceededError, YouTubeProviderError) as error:
        return _provider_error(error)
    return {"query": cleaned, "results": [r.model_dump(mode="json") for r in results]}


@mcp.tool()
def get_engagement_report(
    sources: Optional[list[str]] = None,
    top_n: int = 5,
    periods: Optional[list[dict]] = None,
) -> dict:
    if sources is not None and (not isinstance(sources, list) or not sources):
        return _error("invalid_input", "sources must be a non-empty list.")
    if periods is not None and not isinstance(periods, list):
        return _error("invalid_input", "periods must be a list.")
    if periods and len(periods) > MAX_PERIODS:
        return _error("invalid_input", f"At most {MAX_PERIODS} periods can be compared.")
    try:
        parsed = [
            Period(str(p["label"]), date.fromisoformat(p["start"]), date.fromisoformat(p["end"]))
            for p in (periods or [])
        ]
        with _workflow_lock:
            report = build_engagement_report(
                _provider(),
                sources=tuple(sources) if sources else ALL_SOURCES,
                top_n=top_n,
                periods=parsed,
            )
    except (KeyError, TypeError, ValueError):
        return _error(
            "invalid_input",
            "Invalid engagement request. Check sources, top_n, and period dates (YYYY-MM-DD).",
        )
    except (QuotaExceededError, YouTubeProviderError) as error:
        return _provider_error(error)
    return report.model_dump(mode="json")


if __name__ == "__main__":
    mcp.run(transport="stdio")
