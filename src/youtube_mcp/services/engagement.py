"""Engagement analytics across liked videos, subscriptions, and playlists (FR-4)."""

import math
from collections import Counter
from datetime import date, datetime, timezone
from typing import Any, Iterable, List, Optional, Sequence, Tuple

from ..schemas import (
    EngagementReport,
    PlaylistSummary,
    PlaylistsReport,
    SubscribedChannel,
    SubscriptionPeriodSummary,
    SubscriptionReport,
    VideoMetadata,
)
from .analytics import (
    DEFAULT_TOP_N,
    Period,
    average_duration,
    build_analytics_report,
    duration_preference,
    get_likes_report,
    video_metadata_from_provider,
)

SOURCE_LIKES = "likes"
SOURCE_SUBSCRIPTIONS = "subscriptions"
SOURCE_PLAYLISTS = "playlists"
ALL_SOURCES: Tuple[str, ...] = (SOURCE_LIKES, SOURCE_SUBSCRIPTIONS, SOURCE_PLAYLISTS)
MAX_PLAYLISTS_DEFAULT = 10
PAGE_SIZE = 50


def _pages(count: int) -> int:
    return math.ceil(count / PAGE_SIZE) if count > 0 else 0


def _utc_date(value: datetime) -> date:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).date()


def _check_top_n(n: int) -> None:
    if not isinstance(n, int) or n < 1:
        raise ValueError("top_n must be a positive integer")


def _check_positive(name: str, value: int) -> None:
    if not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be a positive integer")


def _validate_periods(periods: Sequence[Period]) -> None:
    for period in periods:
        if period.start > period.end:
            raise ValueError(f"Period '{period.label}' starts after it ends")


def _top_categories(channels: Iterable[SubscribedChannel], n: int) -> List[Tuple[str, int]]:
    counts = Counter(cat for channel in channels for cat in channel.categories)
    return counts.most_common(n)


def estimate_quota(
    sources: Sequence[str],
    max_likes: int,
    max_subscriptions: int,
    max_playlists: int,
    max_items_per_playlist: int,
) -> int:
    """Worst-case read units for the requested sources. Used for the pre-flight check."""
    units = 0
    if SOURCE_LIKES in sources:
        units += _pages(max_likes)
    if SOURCE_SUBSCRIPTIONS in sources:
        # Subscription pages plus channel topic batches (up to one batch per 50 channels).
        units += 2 * _pages(max_subscriptions)
    if SOURCE_PLAYLISTS in sources:
        # Playlist listing pages, plus per playlist: playlistItems pages and videos batches.
        units += _pages(max_playlists)
        units += max_playlists * 2 * _pages(max_items_per_playlist)
    return units


def subscription_report(
    channels: Iterable[SubscribedChannel],
    top_n: int = DEFAULT_TOP_N,
    periods: Optional[Sequence[Period]] = None,
) -> SubscriptionReport:
    """Summarizes subscriptions: categories, subscribe-month trend, and period comparison."""
    _check_top_n(top_n)
    periods = list(periods or [])
    _validate_periods(periods)
    items = list(channels)

    month_counts = Counter(f"{_utc_date(c.subscribed_at):%Y-%m}" for c in items)
    summaries: List[SubscriptionPeriodSummary] = []
    for period in periods:
        window = [c for c in items if period.start <= _utc_date(c.subscribed_at) <= period.end]
        summaries.append(
            SubscriptionPeriodSummary(
                label=period.label,
                start=period.start,
                end=period.end,
                total=len(window),
                top_categories=_top_categories(window, top_n),
            )
        )
    return SubscriptionReport(
        total_subscriptions=len(items),
        top_categories=_top_categories(items, top_n),
        monthly_trend=sorted(month_counts.items()),
        period_comparison=summaries,
    )


def playlist_report(
    entries: Iterable[Tuple[str, str, Iterable[VideoMetadata]]],
    top_n: int = DEFAULT_TOP_N,
    periods: Optional[Sequence[Period]] = None,
) -> PlaylistsReport:
    """Summarizes each playlist and one de-duplicated combined analytics report.

    Each entry is (playlist_id, title, videos).
    """
    _check_top_n(top_n)
    periods = list(periods or [])
    _validate_periods(periods)

    summaries: List[PlaylistSummary] = []
    unique: dict[str, VideoMetadata] = {}
    total = 0
    for playlist_id, title, videos in entries:
        total += 1
        video_list = list(videos)
        summaries.append(
            PlaylistSummary(
                playlist_id=playlist_id,
                title=title,
                video_count=len(video_list),
                average_duration_seconds=average_duration(video_list),
                duration_preference=duration_preference(video_list),
            )
        )
        for video in video_list:
            unique.setdefault(video.video_id, video)

    return PlaylistsReport(
        total_playlists=total,
        playlists=summaries,
        combined=build_analytics_report(list(unique.values()), top_n=top_n, periods=periods),
    )


def build_engagement_report(
    provider: Any,
    sources: Sequence[str] = ALL_SOURCES,
    max_likes: int = 500,
    max_subscriptions: int = 500,
    max_playlists: int = MAX_PLAYLISTS_DEFAULT,
    max_items_per_playlist: int = 200,
    top_n: int = DEFAULT_TOP_N,
    periods: Optional[Sequence[Period]] = None,
) -> EngagementReport:
    """Runs FR-4 over the selected sources and returns one EngagementReport."""
    if not sources or set(sources) - set(ALL_SOURCES):
        raise ValueError(f"sources must be a non-empty subset of {ALL_SOURCES}")
    _check_positive("max_likes", max_likes)
    _check_positive("max_subscriptions", max_subscriptions)
    _check_positive("max_playlists", max_playlists)
    _check_positive("max_items_per_playlist", max_items_per_playlist)
    _check_top_n(top_n)
    periods = list(periods or [])
    _validate_periods(periods)

    reserved = estimate_quota(
        sources, max_likes, max_subscriptions, max_playlists, max_items_per_playlist
    )
    # Rejects the whole request before any API call if the worst case won't fit.
    provider.quota_tracker.check_budget("read_list", reserved)

    likes = None
    if SOURCE_LIKES in sources:
        likes = get_likes_report(
            provider, max_results=max_likes, top_n=top_n, periods=periods
        )

    subscriptions = None
    if SOURCE_SUBSCRIPTIONS in sources:
        raw_subs = provider.get_user_subscriptions(max_results=max_subscriptions)["items"]
        channels = [SubscribedChannel(**item) for item in raw_subs]
        subscriptions = subscription_report(channels, top_n=top_n, periods=periods)

    playlists = None
    if SOURCE_PLAYLISTS in sources:
        entries = []
        for pl in provider.get_user_playlists(max_results=max_playlists)["items"]:
            raw_videos = provider.get_playlist_videos(
                pl["id"], max_items=max_items_per_playlist
            )
            videos = [video_metadata_from_provider(v) for v in raw_videos]
            entries.append((pl["id"], pl["title"], videos))
        playlists = playlist_report(entries, top_n=top_n, periods=periods)

    return EngagementReport(
        likes=likes,
        subscriptions=subscriptions,
        playlists=playlists,
        quota_units_reserved=reserved,
    )