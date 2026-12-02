from datetime import date, datetime
from typing import List, Optional
from pydantic import BaseModel, Field


LANGUAGE_TAG_PATTERN = r"[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8}){0,3}"


def language_matches(actual: str, requested: str) -> bool:
    actual, requested = actual.casefold(), requested.casefold()
    return actual == requested or actual.startswith(f"{requested}-")


class VideoMetadata(BaseModel):
    video_id: str
    title: str
    channel_id: str
    channel_title: str
    published_at: datetime
    duration_seconds: int
    tags: List[str] = Field(default_factory=list)
    category_id: Optional[str] = None
    description: Optional[str] = ""


class PlaylistMetadata(BaseModel):
    playlist_id: str
    title: str
    description: Optional[str] = None
    item_count: int
    privacy_status: str


class SubscribedChannel(BaseModel):
    channel_id: str
    channel_title: str
    subscribed_at: datetime
    categories: List[str] = Field(default_factory=list)  # YouTube topic labels


class UserLikesModel(BaseModel):
    total_liked: int
    videos: List[VideoMetadata]


class UserPlaylistsModel(BaseModel):
    total_playlists: int
    playlists: List[PlaylistMetadata]


class PeriodSummary(BaseModel):
    label: str
    start: date
    end: date
    total: int
    average_duration_seconds: float
    duration_preference: str
    top_channels: List[tuple[str, int]]
    top_categories: List[tuple[str, int]]


class AnalyticsReport(BaseModel):
    top_channels: List[tuple[str, int]]
    top_categories: List[tuple[str, int]]
    average_duration_seconds: float
    duration_preference: str
    total_analyzed: int
    monthly_trend: List[tuple[str, int]] = Field(default_factory=list)  # ("YYYY-MM", count)
    period_comparison: List[PeriodSummary] = Field(default_factory=list)


class SubscriptionPeriodSummary(BaseModel):
    label: str
    start: date
    end: date
    total: int
    top_categories: List[tuple[str, int]]


class SubscriptionReport(BaseModel):
    total_subscriptions: int
    top_categories: List[tuple[str, int]]
    monthly_trend: List[tuple[str, int]] = Field(default_factory=list)  # subscribe months
    period_comparison: List[SubscriptionPeriodSummary] = Field(default_factory=list)


class PlaylistSummary(BaseModel):
    playlist_id: str
    title: str
    video_count: int  # videos fetched and analysed (capped per playlist)
    average_duration_seconds: float
    duration_preference: str


class PlaylistsReport(BaseModel):
    total_playlists: int
    playlists: List[PlaylistSummary]
    combined: AnalyticsReport  # de-duplicated across all scanned playlists


class EngagementReport(BaseModel):
    likes: Optional[AnalyticsReport] = None
    subscriptions: Optional[SubscriptionReport] = None
    playlists: Optional[PlaylistsReport] = None
    quota_units_reserved: int  # worst-case units checked before any call


class RecommendationResult(BaseModel):
    video_id: str
    title: str
    channel_title: str
    similarity_score: float
    recommendation_reason: str