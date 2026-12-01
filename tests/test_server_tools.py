from unittest.mock import Mock

import pytest

from youtube_mcp import server
from youtube_mcp.providers.base import QuotaExceededError, QuotaTracker
from youtube_mcp.providers.mock_provider import MockProvider


def _provider_with_candidates() -> MockProvider:
    # Creates a mock provider with valid YouTube-shaped fixture candidates.
    provider = MockProvider()
    provider.search_videos = Mock(
        return_value=[
            {
                "id": "abc12345678",
                "title": "Python fixture",
                "description": "Test video",
                "duration_seconds": 300,
                "language": "en",
                "channel_title": "Test channel",
            }
        ]
    )
    provider.create_playlist = Mock(return_value="playlist-1")
    provider.add_video_to_playlist = Mock()
    return provider


def test_propose_tool_returns_draft_without_writes(monkeypatch):
    # Verifies the proposal tool only searches and creates a draft.
    provider = _provider_with_candidates()
    monkeypatch.setattr(server, "_provider", lambda: provider)

    draft = server.propose_playlist("python", 10, 10)

    assert draft["draft_id"]
    provider.create_playlist.assert_not_called()
    provider.add_video_to_playlist.assert_not_called()


@pytest.mark.parametrize(
    ("draft_id", "confirmed"),
    [("missing-draft", True)],
)
def test_confirm_tool_rejects_unknown_draft(monkeypatch, draft_id, confirmed):
    # Verifies unknown drafts are rejected without API writes.
    provider = _provider_with_candidates()
    monkeypatch.setattr(server, "_provider", lambda: provider)

    with pytest.raises(ValueError, match="Unknown playlist draft"):
        server.confirm_and_create_playlist(draft_id, confirmed)

    provider.create_playlist.assert_not_called()
    provider.add_video_to_playlist.assert_not_called()


def test_confirm_tool_rejects_without_explicit_approval(monkeypatch):
    # Verifies false confirmation cannot create a playlist.
    provider = _provider_with_candidates()
    monkeypatch.setattr(server, "_provider", lambda: provider)
    draft = server.propose_playlist("python", 10, 10)

    with pytest.raises(ValueError, match="Explicit confirmation"):
        server.confirm_and_create_playlist(draft["draft_id"], False)

    provider.create_playlist.assert_not_called()
    provider.add_video_to_playlist.assert_not_called()


def test_confirm_tool_creates_approved_playlist(monkeypatch):
    # Verifies explicit approval creates a playlist and adds its videos.
    provider = _provider_with_candidates()
    monkeypatch.setattr(server, "_provider", lambda: provider)
    draft = server.propose_playlist("python", 10, 10)

    result = server.confirm_and_create_playlist(draft["draft_id"], True)

    assert result == {"playlist_id": "playlist-1", "video_count": 1}
    provider.create_playlist.assert_called_once()
    provider.add_video_to_playlist.assert_called_once_with(
        "playlist-1", "abc12345678"
    )


@pytest.mark.parametrize(
    ("topic", "total_minutes", "max_video_minutes", "message"),
    [
        ("", 10, 10, "topic"),
        ("python", -1, 10, "greater than 0"),
        ("python", 10, -1, "greater than 0"),
    ],
)
def test_propose_tool_rejects_invalid_inputs(
    monkeypatch, topic, total_minutes, max_video_minutes, message
):
    # Verifies invalid tool inputs return clear validation errors.
    monkeypatch.setattr(server, "_provider", lambda: _provider_with_candidates())

    with pytest.raises((ValueError, TypeError), match=message):
        server.propose_playlist(topic, total_minutes, max_video_minutes)


def test_propose_preflights_before_constructing_the_provider(monkeypatch):
    provider_factory = Mock()
    monkeypatch.setattr(server, "_provider", provider_factory)
    monkeypatch.setattr(server, "_quota", QuotaTracker(daily_limit=100))

    with pytest.raises(QuotaExceededError):
        server.propose_playlist("python", 10, 10)

    provider_factory.assert_not_called()
