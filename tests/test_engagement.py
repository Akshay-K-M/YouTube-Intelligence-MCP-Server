from datetime import date, datetime, timezone

import pytest

from youtube_mcp.schemas import SubscribedChannel, VideoMetadata
from youtube_mcp.services import engagement as e
from youtube_mcp.services.analytics import Period

UTC = timezone.utc


def sub(cid, when, cats):
    return SubscribedChannel(
        channel_id=cid, channel_title=cid, subscribed_at=when, categories=cats
    )


def vid(vid_id, duration=300, channel_id="UC1", published=datetime(2024, 1, 15, tzinfo=UTC)):
    return VideoMetadata(
        video_id=vid_id,
        title="t",
        channel_id=channel_id,
        channel_title=channel_id,
        published_at=published,
        duration_seconds=duration,
        tags=[],
        category_id="27",
        description="",
    )


def test_subscription_categories_and_trend():
    channels = [
        sub("a", datetime(2024, 1, 5, tzinfo=UTC), ["Knowledge"]),
        sub("b", datetime(2024, 1, 9, tzinfo=UTC), ["Knowledge", "Technology"]),
        sub("c", datetime(2024, 3, 2, tzinfo=UTC), []),
    ]
    report = e.subscription_report(channels, top_n=5)
    assert report.total_subscriptions == 3
    assert report.top_categories == [("Knowledge", 2), ("Technology", 1)]
    assert report.monthly_trend == [("2024-01", 2), ("2024-03", 1)]


def test_subscription_period_comparison_is_inclusive():
    channels = [
        sub("a", datetime(2024, 1, 1, tzinfo=UTC), ["Music"]),
        sub("b", datetime(2024, 6, 30, 23, 59, tzinfo=UTC), ["Music"]),
        sub("c", datetime(2024, 7, 1, tzinfo=UTC), ["Music"]),
    ]
    periods = [Period("H1", date(2024, 1, 1), date(2024, 6, 30))]
    report = e.subscription_report(channels, periods=periods)
    assert report.period_comparison[0].total == 2


def test_subscription_rejects_reversed_period():
    period = Period("bad", date(2024, 6, 1), date(2024, 1, 1))
    with pytest.raises(ValueError):
        e.subscription_report([], periods=[period])


def test_playlist_report_summarizes_each_and_dedupes_combined():
    entries = [
        ("PL1", "First", [vid("v1", 300), vid("v2", 2400)]),
        ("PL2", "Second", [vid("v1", 300)]),  # v1 appears in both playlists
    ]
    report = e.playlist_report(entries, top_n=5)
    assert report.total_playlists == 2
    assert [p.video_count for p in report.playlists] == [2, 1]
    assert report.playlists[0].average_duration_seconds == pytest.approx(1350)
    assert report.combined.total_analyzed == 2  # de-duplicated by video_id


def test_playlist_report_empty_playlist():
    report = e.playlist_report([("PL1", "Empty", [])])
    assert report.playlists[0].video_count == 0
    assert report.playlists[0].duration_preference == "No data"


def test_estimate_quota_per_source():
    assert e.estimate_quota(("likes",), 500, 500, 10, 200) == 10
    assert e.estimate_quota(("subscriptions",), 500, 500, 10, 200) == 20
    # playlists: 1 listing page + 10 playlists * (4 items pages + 4 video batches)
    assert e.estimate_quota(("playlists",), 500, 500, 10, 200) == 81


def test_estimate_quota_zero_when_source_not_selected():
    assert e.estimate_quota((), 500, 500, 10, 200) == 0