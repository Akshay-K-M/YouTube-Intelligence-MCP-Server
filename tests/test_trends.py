from datetime import date, datetime, timezone

import pytest

from youtube_mcp.schemas import VideoMetadata
from youtube_mcp.services import analytics as a


def make_video(published=datetime(2024, 1, 15, tzinfo=timezone.utc),
               duration=300, channel_id="UC1", channel_title="A", category_id="27"):
    return VideoMetadata(
        video_id="v",
        title="t",
        channel_id=channel_id,
        channel_title=channel_title,
        published_at=published,
        duration_seconds=duration,
        tags=[],
        category_id=category_id,
        description="",
    )


def test_monthly_trend_groups_by_publish_month_oldest_first():
    videos = [
        make_video(published=datetime(2024, 3, 2, tzinfo=timezone.utc)),
        make_video(published=datetime(2024, 1, 9, tzinfo=timezone.utc)),
        make_video(published=datetime(2024, 1, 30, tzinfo=timezone.utc)),
    ]
    assert a.monthly_trend(videos) == [("2024-01", 2), ("2024-03", 1)]


def test_monthly_trend_empty():
    assert a.monthly_trend([]) == []


def test_monthly_trend_handles_naive_datetimes_as_utc():
    videos = [make_video(published=datetime(2024, 5, 1))]
    assert a.monthly_trend(videos) == [("2024-05", 1)]


def test_summarize_period_is_inclusive_on_both_ends():
    period = a.Period("H1", date(2024, 1, 1), date(2024, 6, 30))
    videos = [
        make_video(published=datetime(2024, 1, 1, tzinfo=timezone.utc)),
        make_video(published=datetime(2024, 6, 30, 23, 59, tzinfo=timezone.utc)),
        make_video(published=datetime(2024, 7, 1, tzinfo=timezone.utc)),
    ]
    summary = a.summarize_period(videos, period)
    assert summary.total == 2


def test_compare_periods_returns_one_summary_per_period_in_order():
    videos = [
        make_video(published=datetime(2024, 2, 1, tzinfo=timezone.utc), duration=240),
        make_video(published=datetime(2024, 8, 1, tzinfo=timezone.utc), duration=2400),
        make_video(published=datetime(2024, 9, 1, tzinfo=timezone.utc), duration=2400),
    ]
    periods = [
        a.Period("H1", date(2024, 1, 1), date(2024, 6, 30)),
        a.Period("H2", date(2024, 7, 1), date(2024, 12, 31)),
    ]
    summaries = a.compare_periods(videos, periods)
    assert [s.label for s in summaries] == ["H1", "H2"]
    assert [s.total for s in summaries] == [1, 2]
    assert summaries[0].duration_preference == a.SHORT_LABEL
    assert summaries[1].duration_preference == a.LONG_LABEL


def test_compare_periods_rejects_reversed_window():
    period = a.Period("bad", date(2024, 6, 1), date(2024, 1, 1))
    with pytest.raises(ValueError):
        a.compare_periods([make_video()], [period])


def test_empty_period_reports_zeros():
    period = a.Period("none", date(2020, 1, 1), date(2020, 12, 31))
    summary = a.summarize_period([make_video()], period)
    assert summary.total == 0
    assert summary.average_duration_seconds == 0.0
    assert summary.duration_preference == a.NO_DATA_LABEL


def test_build_report_without_periods_has_empty_comparison():
    report = a.build_analytics_report([make_video()])
    assert report.period_comparison == []
    assert report.monthly_trend == [("2024-01", 1)]