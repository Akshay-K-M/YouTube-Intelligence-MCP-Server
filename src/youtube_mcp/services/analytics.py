"""Engagement analytics over a user's liked videos (FR-4)."""

from collections import Counter
from datetime import date, datetime, timezone
from typing import Any, Dict, Iterable, List, NamedTuple, Optional, Sequence, Tuple

from ..schemas import AnalyticsReport, PeriodSummary, VideoMetadata

SHORT_MAX_SECONDS = 600      # under 10 minutes
MEDIUM_MAX_SECONDS = 1800    # 10 to 30 minutes, inclusive
SHORT_LABEL = "Short (<10m)"
MEDIUM_LABEL = "Medium (10-30m)"
LONG_LABEL = "Long (>30m)"
NO_DATA_LABEL = "No data"
DEFAULT_TOP_N = 5
_BUCKET_ORDER = (SHORT_LABEL, MEDIUM_LABEL, LONG_LABEL)


class Period(NamedTuple):
    """An inclusive date window for period comparison."""
    label: str
    start: date
    end: date


def _validate_top_n(n: int) -> None:
    if not isinstance(n, int) or n < 1:
        raise ValueError("top_n must be a positive integer")


def _counted_durations(videos: Iterable[VideoMetadata]) -> List[int]:
    # Zero-duration items (live or upcoming) are excluded from duration stats.
    return [v.duration_seconds for v in videos if v.duration_seconds > 0]


def _utc_date(value: datetime) -> date:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).date()


def duration_bucket(seconds: int) -> str:
    """Maps a duration in seconds to a preference label."""
    if seconds < SHORT_MAX_SECONDS:
        return SHORT_LABEL
    if seconds <= MEDIUM_MAX_SECONDS:
        return MEDIUM_LABEL
    return LONG_LABEL


def top_channels(
    videos: Iterable[VideoMetadata], n: int = DEFAULT_TOP_N
) -> List[Tuple[str, int]]:
    """Returns (channel_title, video_count) pairs, most frequent first."""
    _validate_top_n(n)
    counts: Counter = Counter()
    names: Dict[str, str] = {}
    for video in videos:
        counts[video.channel_id] += 1
        names.setdefault(video.channel_id, video.channel_title)
    return [(names[cid], count) for cid, count in counts.most_common(n)]


def top_categories(
    videos: Iterable[VideoMetadata], n: int = DEFAULT_TOP_N
) -> List[Tuple[str, int]]:
    """Returns (category_id, video_count) pairs, most frequent first."""
    _validate_top_n(n)
    counts = Counter(v.category_id for v in videos if v.category_id)
    return counts.most_common(n)


def average_duration(videos: Iterable[VideoMetadata]) -> float:
    """Mean duration in seconds, ignoring zero-duration items. Returns 0.0 if none."""
    durations = _counted_durations(videos)
    if not durations:
        return 0.0
    return sum(durations) / len(durations)


def duration_preference(videos: Iterable[VideoMetadata]) -> str:
    """Most common duration bucket. Ties go to the shorter bucket."""
    durations = _counted_durations(videos)
    if not durations:
        return NO_DATA_LABEL
    buckets = Counter(duration_bucket(d) for d in durations)
    return max(
        _BUCKET_ORDER,
        key=lambda label: (buckets[label], -_BUCKET_ORDER.index(label)),
    )


def monthly_trend(videos: Iterable[VideoMetadata]) -> List[Tuple[str, int]]:
    """Counts videos per publish month as ("YYYY-MM", count), oldest first.

    Only months that contain at least one video are returned.
    """
    counts = Counter(f"{_utc_date(v.published_at):%Y-%m}" for v in videos)
    return sorted(counts.items())


def summarize_period(
    videos: Iterable[VideoMetadata], period: Period, top_n: int = DEFAULT_TOP_N
) -> PeriodSummary:
    """Summarizes the videos whose publish date falls inside the period."""
    _validate_top_n(top_n)
    items = [
        v for v in videos
        if period.start <= _utc_date(v.published_at) <= period.end
    ]
    return PeriodSummary(
        label=period.label,
        start=period.start,
        end=period.end,
        total=len(items),
        average_duration_seconds=average_duration(items),
        duration_preference=duration_preference(items),
        top_channels=top_channels(items, top_n),
        top_categories=top_categories(items, top_n),
    )


def compare_periods(
    videos: Iterable[VideoMetadata],
    periods: Sequence[Period],
    top_n: int = DEFAULT_TOP_N,
) -> List[PeriodSummary]:
    """Returns one summary per period, in the order given."""
    for period in periods:
        if period.start > period.end:
            raise ValueError(f"Period '{period.label}' starts after it ends")
    items = list(videos)
    return [summarize_period(items, period, top_n) for period in periods]


def build_analytics_report(
    videos: Iterable[VideoMetadata],
    top_n: int = DEFAULT_TOP_N,
    periods: Optional[Sequence[Period]] = None,
) -> AnalyticsReport:
    """Builds the FR-4 report from normalized video metadata.

    Pass `periods` to include a period-by-period comparison.
    """
    _validate_top_n(top_n)
    items = list(videos)
    return AnalyticsReport(
        top_channels=top_channels(items, top_n),
        top_categories=top_categories(items, top_n),
        average_duration_seconds=average_duration(items),
        duration_preference=duration_preference(items),
        total_analyzed=len(items),
        monthly_trend=monthly_trend(items),
        period_comparison=compare_periods(items, periods or [], top_n),
    )


def video_metadata_from_provider(item: Dict[str, Any]) -> VideoMetadata:
    """Converts a normalized provider dict into VideoMetadata.

    This is the only place that knows the provider's dict shape.
    """
    return VideoMetadata(
        video_id=item["id"],
        title=item.get("title", ""),
        channel_id=item.get("channel_id", ""),
        channel_title=item.get("channel_title", ""),
        published_at=item["published_at"],
        duration_seconds=item.get("duration_seconds", 0),
        tags=item.get("tags", []),
        category_id=item.get("category_id"),
        description=item.get("description", ""),
    )


def get_likes_report(
    provider: Any,
    max_results: int = 500,
    top_n: int = DEFAULT_TOP_N,
    periods: Optional[Sequence[Period]] = None,
) -> AnalyticsReport:
    """Fetches the user's liked videos from a provider and returns the FR-4 report.

    This is the function the MCP tool should call.
    """
    items = provider.get_user_likes(max_results=max_results)["items"]
    videos = [video_metadata_from_provider(item) for item in items]
    return build_analytics_report(videos, top_n=top_n, periods=periods)