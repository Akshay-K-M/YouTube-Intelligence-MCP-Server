from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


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


class UserLikesModel(BaseModel):
    total_liked: int
    videos: List[VideoMetadata]


class UserPlaylistsModel(BaseModel):
    total_playlists: int
    playlists: List[PlaylistMetadata]


class AnalyticsReport(BaseModel):
    top_channels: List[tuple[str, int]]
    top_categories: List[tuple[str, int]]
    average_duration_seconds: float
    duration_preference: str  # e.g., "Short (<10m)", "Medium (10-30m)", "Long (>30m)"
    total_analyzed: int


class RecommendationResult(BaseModel):
    video_id: str
    title: str
    channel_title: str
    similarity_score: float
    recommendation_reason: str