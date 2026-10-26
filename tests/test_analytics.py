from datetime import datetime, timezone

import pytest

from youtube_mcp.schemas import VideoMetadata
from youtube_mcp.services import analytics as a


def make_video(
    vid="v",
    channel_id="UC1",
    channel_title="Channel 1",
    duration=300,
    category_id="27",
):
    return VideoMetadata(
        video_id=vid,
        title="t",
        channel_id=channel_id,
        channel_title=channel_title,
        published_at=datetime(2024, 1, 1, tzinfo=timezone.utc),
        duration_seconds=duration,
        tags=[],
        category_id=category_id,
        description="",
    )


@pytest.mark.parametrize(
    "seconds, label",
    [
        (1, a.SHORT_LABEL),
        (599, a.SHORT_LABEL),
        (600, a.MEDIUM_LABEL),
        (1800, a.MEDIUM_LABEL),
        (1801, a.LONG_LABEL),
    ],
)
def test_duration_bucket_boundaries(seconds, label):
    assert a.duration_bucket(seconds) == label


def test_average_excludes_zero_durations():
    videos = [make_video(duration=0), make_video(duration=100), make_video(duration=300)]
    assert a.average_duration(videos) == 200.0


def test_average_of_empty_input_is_zero():
    assert a.average_duration([]) == 0.0


def test_top_channels_counts_by_channel_id_and_returns_title():
    videos = [
        make_video(channel_id="UC1", channel_title="Alpha"),
        make_video(channel_id="UC2", channel_title="Beta"),
        make_video(channel_id="UC1", channel_title="Alpha"),
    ]
    assert a.top_channels(videos, n=5) == [("Alpha", 2), ("Beta", 1)]


def test_top_channels_respects_n():
    videos = [
        make_video(channel_id="UC1", channel_title="A"),
        make_video(channel_id="UC1", channel_title="A"),
        make_video(channel_id="UC2", channel_title="B"),
    ]
    assert a.top_channels(videos, n=1) == [("A", 2)]


def test_top_channels_tie_keeps_input_order():
    videos = [
        make_video(channel_id="UC2", channel_title="B"),
        make_video(channel_id="UC1", channel_title="A"),
    ]
    assert a.top_channels(videos, n=2) == [("B", 1), ("A", 1)]


def test_top_categories_ignores_missing_category():
    videos = [
        make_video(category_id="10"),
        make_video(category_id=None),
        make_video(category_id="10"),
        make_video(category_id="27"),
    ]
    assert a.top_categories(videos, n=5) == [("10", 2), ("27", 1)]


def test_preference_is_most_common_bucket():
    videos = [make_video(duration=d) for d in (100, 200, 900)]
    assert a.duration_preference(videos) == a.SHORT_LABEL


def test_preference_tie_prefers_shorter_bucket():
    videos = [make_video(duration=240), make_video(duration=2400)]
    assert a.duration_preference(videos) == a.SHORT_LABEL


def test_preference_ignores_zero_duration_items():
    videos = [make_video(duration=0), make_video(duration=0), make_video(duration=2400)]
    assert a.duration_preference(videos) == a.LONG_LABEL


def test_preference_no_data():
    assert a.duration_preference([]) == a.NO_DATA_LABEL
    assert a.duration_preference([make_video(duration=0)]) == a.NO_DATA_LABEL


def test_build_report_empty_input():
    report = a.build_analytics_report([])
    assert report.top_channels == []
    assert report.top_categories == []
    assert report.average_duration_seconds == 0.0
    assert report.duration_preference == a.NO_DATA_LABEL
    assert report.total_analyzed == 0


def test_build_report_full():
    videos = [
        make_video(channel_id="UC1", channel_title="A", duration=300, category_id="27"),
        make_video(channel_id="UC1", channel_title="A", duration=900, category_id="27"),
        make_video(channel_id="UC2", channel_title="B", duration=3000, category_id="10"),
    ]
    report = a.build_analytics_report(videos, top_n=5)
    assert report.top_channels == [("A", 2), ("B", 1)]
    assert report.top_categories == [("27", 2), ("10", 1)]
    assert report.average_duration_seconds == pytest.approx(4200 / 3)
    assert report.duration_preference == a.SHORT_LABEL
    assert report.total_analyzed == 3


@pytest.mark.parametrize("bad_n", [0, -1])
def test_invalid_top_n_is_rejected(bad_n):
    with pytest.raises(ValueError):
        a.build_analytics_report([make_video()], top_n=bad_n)


def test_adapter_maps_provider_dict_to_metadata():
    item = {
        "id": "abc",
        "title": "Title",
        "description": "",
        "duration_seconds": 120,
        "language": "en",
        "channel_id": "UC9",
        "channel_title": "Nine",
        "published_at": "2024-05-01T12:00:00Z",
        "category_id": "27",
        "tags": ["x"],
    }
    video = a.video_metadata_from_provider(item)
    assert video.video_id == "abc"
    assert video.channel_id == "UC9"
    assert video.duration_seconds == 120
    assert video.category_id == "27"
    assert video.tags == ["x"]