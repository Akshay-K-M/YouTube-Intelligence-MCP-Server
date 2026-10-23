import json
from unittest.mock import Mock, patch

import pytest
from googleapiclient.errors import HttpError

from youtube_mcp.exceptions import (
    PrivateVideoError,
    RateLimitExceededError,
    VideoNotFoundError,
    YouTubeQuotaExceededError,
    YouTubeSignupRequiredError,
)
from youtube_mcp.providers.base import QuotaExceededError, QuotaTracker
from youtube_mcp.providers.mock_provider import MockProvider
from youtube_mcp.providers.youtube_provider import (
    RealYouTubeProvider,
    _map_http_error,
    parse_duration,
)


def test_parse_duration():
    # Verifies supported ISO 8601 duration forms.
    assert parse_duration("PT1H2M3S") == 3723
    assert parse_duration("PT45S") == 45
    assert parse_duration("PT10M") == 600


def test_parse_duration_rejects_invalid_input():
    # Verifies malformed or empty durations are rejected.
    with pytest.raises(ValueError):
        parse_duration("not-a-duration")


@pytest.mark.parametrize(
    ("reason", "exception_type"),
    [
        ("quotaExceeded", YouTubeQuotaExceededError),
        ("youtubeSignupRequired", YouTubeSignupRequiredError),
        ("videoNotFound", VideoNotFoundError),
        ("rateLimitExceeded", RateLimitExceededError),
        ("privateVideo", PrivateVideoError),
    ],
)
def test_http_error_maps_to_custom_exception(reason, exception_type):
    # Verifies known Google API reasons become safe custom exceptions.
    error = HttpError(
        resp=Mock(status=403, reason="forbidden"),
        content=json.dumps({"error": {"errors": [{"reason": reason}]}}).encode(),
    )
    assert isinstance(_map_http_error(error), exception_type)


def test_quota_rejection_happens_before_api_call():
    # Verifies the quota guard prevents request execution.
    tracker = QuotaTracker(daily_limit=0)
    with patch("youtube_mcp.providers.youtube_provider.oauth.get_credentials"), patch(
        "youtube_mcp.providers.youtube_provider.build"
    ) as build:
        client = build.return_value
        real_provider = RealYouTubeProvider(quota_tracker=tracker)
        with pytest.raises(QuotaExceededError):
            real_provider.get_video("mock-01")
    client.videos.assert_not_called()


def test_get_user_playlists_requests_first_page():
    # Verifies playlist reads request at most the first 50 results.
    request = Mock()
    request.execute.return_value = {"items": []}
    with patch(
        "youtube_mcp.providers.youtube_provider.oauth.get_credentials"
    ), patch("youtube_mcp.providers.youtube_provider.build") as build:
        client = build.return_value
        client.playlists.return_value.list.return_value = request
        provider = RealYouTubeProvider()
        assert provider.get_user_playlists() == {"items": []}
        client.playlists.return_value.list.assert_called_once_with(
            part="snippet", mine=True, maxResults=50
        )


def test_mock_provider_has_fixture_data_and_playlist_operations():
    # Verifies deterministic fixture search and in-memory playlist behavior.
    provider = MockProvider()
    assert len(provider.get_user_likes()["items"]) == 15
    assert len(provider.search_videos("python")) >= 7
    playlist_id = provider.create_playlist("Test")
    provider.add_video_to_playlist(playlist_id, "mock-01")
    assert provider.get_user_playlists()["items"][0]["video_ids"] == ["mock-01"]


@pytest.mark.parametrize(
    ("failure_mode", "exception_type"),
    [
        ("private", PrivateVideoError),
        ("deleted", VideoNotFoundError),
        ("quotaExceeded", YouTubeQuotaExceededError),
        ("youtubeSignupRequired", YouTubeSignupRequiredError),
    ],
)
def test_mock_provider_simulated_failures(failure_mode, exception_type):
    # Verifies each supported mock failure is deterministic and safe.
    provider = MockProvider(failure_mode=failure_mode)
    with pytest.raises(exception_type):
        provider.get_video("mock-01")
