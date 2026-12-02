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
    # Verifies playlist reads request the fields needed for normalization.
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
            part="snippet,contentDetails,status", mine=True, maxResults=50
        )


def test_search_videos_enriches_durations_with_one_batched_call():
    # Verifies search results are enriched with duration and channel metadata.
    search_request = Mock()
    search_request.execute.return_value = {
        "items": [
            {
                "id": {"videoId": "video000001"},
                "snippet": {"title": "First", "description": "One"},
            },
            {
                "id": {"videoId": "video000002"},
                "snippet": {"title": "Second", "description": "Two"},
            },
        ]
    }
    videos_request = Mock()
    videos_request.execute.return_value = {
        "items": [
            {
                "id": "video000001",
                "snippet": {
                    "title": "First",
                    "description": "One",
                    "defaultLanguage": "en",
                    "channelTitle": "Channel One",
                },
                "contentDetails": {"duration": "PT1M"},
            },
            {
                "id": "video000002",
                "snippet": {
                    "title": "Second",
                    "description": "Two",
                    "defaultAudioLanguage": "es",
                    "channelTitle": "Channel Two",
                },
                "contentDetails": {"duration": "PT1H2M3S"},
            },
        ]
    }
    with patch(
        "youtube_mcp.providers.youtube_provider.oauth.get_credentials"
    ), patch("youtube_mcp.providers.youtube_provider.build") as build:
        client = build.return_value
        client.search.return_value.list.return_value = search_request
        client.videos.return_value.list.return_value = videos_request
        provider = RealYouTubeProvider()
        results = provider.search_videos("topic")

    assert [video["duration_seconds"] for video in results] == [60, 3723]
    assert [video["language"] for video in results] == ["en", "es"]
    assert [video["channel_title"] for video in results] == [
        "Channel One",
        "Channel Two",
    ]
    client.videos.return_value.list.assert_called_once_with(
        part="snippet,contentDetails", id="video000001,video000002"
    )


def test_mock_provider_has_fixture_data_and_playlist_operations():
    # Verifies deterministic fixture search and in-memory playlist behavior.
    provider = MockProvider()
    assert len(provider.get_user_likes()["items"]) == 15
    assert len(provider.search_videos("python")) >= 7
    playlist_id = provider.create_playlist("Test")
    provider.add_video_to_playlist(playlist_id, "mock-01")

    playlists = provider.get_user_playlists()["items"]
    assert playlists[0]["id"] == playlist_id
    assert playlists[0]["item_count"] == 1

    videos = provider.get_playlist_videos(playlist_id)
    assert [v["id"] for v in videos] == ["mock-01"]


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


def test_get_public_videos_batches_and_omits_unavailable_videos():
    with patch("youtube_mcp.providers.youtube_provider.oauth.get_credentials"), patch(
        "youtube_mcp.providers.youtube_provider.build"
    ) as build:
        videos = build.return_value.videos.return_value
        videos.list.return_value.execute.return_value = {"items": [
            {
                "id": "fixture0001", "status": {"privacyStatus": "public"},
                "contentDetails": {"duration": "PT2M"}, "snippet": {"defaultAudioLanguage": "en-GB"},
            },
            {"id": "fixture0002", "status": {"privacyStatus": "private"}},
        ]}
        provider = RealYouTubeProvider()
        result = provider.get_public_videos(["fixture0001", "fixture0002", "fixture0003"])

    videos.list.assert_called_once_with(
        part="snippet,contentDetails,status", id="fixture0001,fixture0002,fixture0003"
    )
    assert [(video["id"], video["language"], video["duration_seconds"]) for video in result] == [
        ("fixture0001", "en-GB", 120)
    ]
    assert provider.quota_tracker.current_usage == 1


def test_playlist_contains_video_reads_only_the_interrupted_item():
    with patch("youtube_mcp.providers.youtube_provider.oauth.get_credentials"), patch(
        "youtube_mcp.providers.youtube_provider.build"
    ) as build:
        playlist_items = build.return_value.playlistItems.return_value
        playlist_items.list.return_value.execute.return_value = {"items": [{"id": "playlist-item"}]}
        provider = RealYouTubeProvider()
        assert provider.playlist_contains_video("playlist-1", "fixture0001")

    playlist_items.list.assert_called_once_with(
        part="contentDetails", playlistId="playlist-1", videoId="fixture0001", maxResults=1
    )
    playlist_items.insert.assert_not_called()
