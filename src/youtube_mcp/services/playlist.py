"""Draft and confirmation workflows for YouTube playlists."""

from __future__ import annotations

import re
from typing import Any, Optional
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator

from ..exceptions import PrivateVideoError, VideoNotFoundError
from ..providers.base import BaseYouTubeProvider, QuotaExceededError

_DRAFTS: dict[str, dict[str, Any]] = {}
_VIDEO_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{11}$")


class PlaylistConstraints(BaseModel):
    """Defines the limits used to build a playlist draft."""

    topic: str = Field(min_length=1, max_length=199)
    total_duration_seconds: int = Field(gt=0, le=86400)
    max_video_seconds: int = Field(gt=0, le=21600)
    language: Optional[str] = None

    @field_validator("topic")
    @classmethod
    def validate_topic(cls, value: str) -> str:
        # Rejects blank topics while preserving the user's search phrase.
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("topic must not be empty")
        return cleaned

    @field_validator("language")
    @classmethod
    def validate_language(cls, value: Optional[str]) -> Optional[str]:
        # Rejects blank language filters.
        if value is not None and not value.strip():
            raise ValueError("language must not be empty")
        return value.strip() if value is not None else None


def _valid_video_id(video_id: Any) -> bool:
    # Checks that a video identifier has YouTube's expected shape.
    return isinstance(video_id, str) and bool(_VIDEO_ID_PATTERN.fullmatch(video_id))


def _choose_videos(
    videos: list[dict[str, Any]], target: int
) -> list[dict[str, Any]]:
    # Selects a deterministic subset with the greatest duration not over target.
    best: dict[int, list[dict[str, Any]]] = {0: []}
    for video in videos:
        duration = video["duration_seconds"]
        for total in sorted(list(best), reverse=True):
            new_total = total + duration
            if new_total <= target and new_total not in best:
                best[new_total] = best[total] + [video]
    return best[max(best)]


def build_draft_playlist(
    provider: BaseYouTubeProvider,
    constraints: PlaylistConstraints,
    candidates: Optional[list[dict[str, Any]]] = None,
) -> dict[str, Any]:
    # Filters candidates and stores a write-free, quota-free playlist draft.
    if candidates is None:
        try:
            candidates = provider.search_videos(constraints.topic)
        except (PrivateVideoError, VideoNotFoundError):
            candidates = []

    filtered: list[dict[str, Any]] = []
    seen: set[str] = set()
    for video in candidates:
        video_id = video.get("id")
        if not _valid_video_id(video_id):
            raise ValueError("Video ID must be 11 characters: letters, digits, '_' or '-'.")
        duration = video.get("duration_seconds")
        if (
            video_id in seen
            or not isinstance(duration, int)
            or duration <= 0
            or duration > constraints.max_video_seconds
            or constraints.language
            and video.get("language") != constraints.language
        ):
            continue
        seen.add(video_id)
        filtered.append(dict(video))

    selected = _choose_videos(filtered, constraints.total_duration_seconds)
    draft_id = str(uuid4())
    _DRAFTS[draft_id] = {
        "topic": constraints.topic,
        "videos": selected,
        "total_duration_seconds": sum(
            video["duration_seconds"] for video in selected
        ),
    }
    return {
        "draft_id": draft_id,
        "videos": selected,
        "total_duration_seconds": _DRAFTS[draft_id]["total_duration_seconds"],
    }


def confirm_and_create(
    provider: BaseYouTubeProvider, draft_id: str, confirmed: bool
) -> dict[str, Any]:
    # Preflights quota, creates the approved playlist, and removes its draft.
    if confirmed is not True:
        raise ValueError("Explicit confirmation is required.")
    draft = _DRAFTS.get(draft_id)
    if draft is None:
        raise ValueError("Unknown playlist draft.")

    videos = draft["videos"]
    tracker = provider.quota_tracker
    cost = tracker.estimate_cost("write_playlist")
    cost += tracker.estimate_cost("write_playlist_item", len(videos))
    if cost > tracker.get_remaining_quota():
        raise QuotaExceededError(
            f"Workflow exceeds remaining budget of {tracker.get_remaining_quota()} units."
        )

    playlist_id = provider.create_playlist(
        f"YouTube playlist: {draft['topic']}",
        "Created from an approved playlist draft.",
    )
    for video in videos:
        if not _valid_video_id(video["id"]):
            raise ValueError("Draft contains an invalid video ID.")
        provider.add_video_to_playlist(playlist_id, video["id"])
    del _DRAFTS[draft_id]
    return {"playlist_id": playlist_id, "video_count": len(videos)}
