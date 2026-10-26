from datetime import date

import pytest

from youtube_mcp.providers.base import QuotaExceededError, QuotaTracker
from youtube_mcp.providers.mock_provider import MockProvider
from youtube_mcp.services import engagement as e
from youtube_mcp.services.analytics import Period


def test_all_sources_on_mock():
    provider = MockProvider()
    pid = provider.create_playlist("Python picks")
    for video_id in ("mock-01", "mock-02", "mock-03"):
        provider.add_video_to_playlist(pid, video_id)

    report = e.build_engagement_report(provider, top_n=5)

    assert report.likes.total_analyzed == 15
    assert report.subscriptions.total_subscriptions == 5
    assert report.playlists.total_playlists == 1
    assert report.playlists.playlists[0].video_count == 3
    assert report.playlists.combined.total_analyzed == 3
    assert report.quota_units_reserved > 0


def test_subscription_categories_on_mock():
    report = e.build_engagement_report(MockProvider(), sources=("subscriptions",))
    assert report.likes is None
    assert report.playlists is None
    assert report.subscriptions.top_categories[0] == ("Knowledge", 2)


def test_subscription_period_on_mock():
    periods = [Period("2024", date(2024, 1, 1), date(2024, 12, 31))]
    report = e.build_engagement_report(
        MockProvider(), sources=("subscriptions",), periods=periods
    )
    # Mock subscribe dates: 2023-06-01, 2023-09-29, 2024-01-26, 2024-05-25, 2024-09-22
    assert report.subscriptions.period_comparison[0].total == 3


def test_likes_and_playlists_only():
    provider = MockProvider()
    pid = provider.create_playlist("Solo")
    provider.add_video_to_playlist(pid, "mock-05")
    report = e.build_engagement_report(provider, sources=("likes", "playlists"))
    assert report.subscriptions is None
    assert report.likes.total_analyzed == 15
    assert report.playlists.combined.total_analyzed == 1


def test_unknown_source_rejected():
    with pytest.raises(ValueError):
        e.build_engagement_report(MockProvider(), sources=("history",))


def test_empty_sources_rejected():
    with pytest.raises(ValueError):
        e.build_engagement_report(MockProvider(), sources=())


def test_rejected_before_any_call_when_budget_too_small():
    tracker = QuotaTracker(daily_limit=5)
    provider = MockProvider(quota_tracker=tracker)
    with pytest.raises(QuotaExceededError):
        e.build_engagement_report(provider)
    assert tracker.current_usage == 0  # nothing was spent