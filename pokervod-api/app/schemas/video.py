"""Video-related Pydantic schemas"""
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from datetime import datetime


class VideoBase(BaseModel):
    """Base video schema"""
    filename: str
    folder_path: Optional[str] = None
    tournament_id: Optional[str] = None
    tournament_name: Optional[str] = None
    event_name: Optional[str] = None
    day: Optional[int] = None
    table_number: Optional[int] = None


class VideoResponse(BaseModel):
    """Video response schema"""
    model_config = ConfigDict(from_attributes=True)

    id: str
    nas_path: str
    filename: str
    folder_path: Optional[str] = None

    # Video metadata
    size_bytes: Optional[int] = None
    duration_sec: Optional[float] = None
    resolution: Optional[str] = None
    codec: Optional[str] = None
    bitrate: Optional[int] = None

    # Tournament metadata
    tournament_id: Optional[str] = None
    tournament_name: Optional[str] = None
    event_name: Optional[str] = None
    day: Optional[int] = None
    table_number: Optional[int] = None
    stream_date: Optional[datetime] = None

    # Analysis status
    analysis_status: str
    hands_count: int

    # Timestamps
    created_at: datetime
    updated_at: datetime

    # Generated fields
    stream_url: Optional[str] = None
    thumbnail_url: Optional[str] = None


class VideoDetailResponse(VideoResponse):
    """Video detail with hands included"""
    hands: List["HandResponse"] = []


class VideoListResponse(BaseModel):
    """Paginated video list response"""
    total: int = Field(..., description="Total number of videos")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Number of items per page")
    total_pages: int = Field(..., description="Total number of pages")
    items: List[VideoResponse] = Field(..., description="Video items")


class VideoFilterParams(BaseModel):
    """Video filtering parameters"""
    tournament_id: Optional[str] = None
    day: Optional[int] = None
    table_number: Optional[int] = None
    analysis_status: Optional[str] = None
    search: Optional[str] = None

    # Pagination
    page: int = Field(1, ge=1, description="Page number")
    page_size: int = Field(20, ge=1, le=100, description="Items per page")

    # Sorting
    sort_by: str = Field("created_at", description="Sort field")
    sort_order: str = Field("desc", pattern="^(asc|desc)$", description="Sort order")


# Avoid circular imports
from app.schemas.hand import HandResponse
VideoDetailResponse.model_rebuild()
