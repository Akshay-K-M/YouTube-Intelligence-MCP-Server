from datetime import date

import pytest

from youtube_mcp.providers.base import QuotaExceededError, QuotaTracker
from youtube_mcp.providers.mock_provider import MockProvider
from youtube_mcp.services import analytics as a


def test_pipeline_on_mock_likes_report():
    provider = MockProvider()
    report = a.get_likes_report(provider, max_results=50, top_n=5)

    assert report.total_analyzed == 15
    assert report.top_categories == [("27", 8), ("10", 7)]
    assert [count for _, count in report.top_channels] == [3, 3, 3, 2, 2]
    assert report.duration_preference == a.MEDIUM_LABEL

    counted = [240, 540, 600, 900, 1200, 1800, 1801, 2400, 3600,
               240, 540, 600, 900, 1200]
    assert report.average_duration_seconds == pytest.approx(sum(counted) / len(counted))


def test_pipeline_channel_names_come_from_channel_title():
    report = a.get_likes_report(MockProvider(), top_n=5)
    names = {name for name, _ in report.top_channels}
    assert all(name.startswith("Mock ") for name in names)


def test_report_rejected_when_quota_is_insufficient():
    provider = MockProvider(quota_tracker=QuotaTracker(daily_limit=0))
    with pytest.raises(QuotaExceededError):
        a.get_likes_report(provider)


def test_pipeline_monthly_trend_covers_all_fixtures():
    report = a.get_likes_report(MockProvider(), max_results=50)
    assert sum(count for _, count in report.monthly_trend) == 15
    assert report.monthly_trend[0][0] == "2024-01"
    assert report.monthly_trend[-1][0] == "2025-02"


def test_pipeline_period_comparison_halves_of_2024():
    periods = [
        a.Period("H1 2024", date(2024, 1, 1), date(2024, 6, 30)),
        a.Period("H2 2024", date(2024, 7, 1), date(2024, 12, 31)),
    ]
    report = a.get_likes_report(MockProvider(), max_results=50, periods=periods)
    h1, h2 = report.period_comparison
    assert h1.total == 7
    assert h2.total == 6