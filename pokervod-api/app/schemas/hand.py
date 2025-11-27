"""Hand-related Pydantic schemas"""
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime


class HandResponse(BaseModel):
    """Hand response schema"""
    model_config = ConfigDict(from_attributes=True)

    id: str
    video_id: str
    hand_number: int
    start_sec: float
    end_sec: float

    # Hand result
    winner: Optional[str] = None
    pot_size_bb: Optional[float] = None

    # Hand classification
    is_all_in: bool = False
    is_showdown: bool = False
    is_highlight: bool = False
    highlight_score: float = 0.0

    # Advanced fields
    hand_type: Optional[str] = None
    players_involved: Optional[List[str]] = None
    action_summary: Optional[str] = None
    board_cards: Optional[str] = None

    # PHH data
    phh_data: Optional[Dict[str, Any]] = None

    # Timestamps
    created_at: datetime

    # Generated fields
    duration_sec: Optional[float] = None
    jump_url: Optional[str] = None


class HandListResponse(BaseModel):
    """Paginated hand list response"""
    total: int = Field(..., description="Total number of hands")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Number of items per page")
    total_pages: int = Field(..., description="Total number of pages")
    items: List[HandResponse] = Field(..., description="Hand items")


class HandFilterParams(BaseModel):
    """Hand filtering parameters"""
    video_id: Optional[str] = None
    winner: Optional[str] = None
    min_pot_bb: Optional[float] = None
    max_pot_bb: Optional[float] = None
    is_all_in: Optional[bool] = None
    is_showdown: Optional[bool] = None
    is_highlight: Optional[bool] = None
    hand_type: Optional[str] = None
    player: Optional[str] = None

    # Pagination
    page: int = Field(1, ge=1, description="Page number")
    page_size: int = Field(20, ge=1, le=100, description="Items per page")

    # Sorting
    sort_by: str = Field("hand_number", description="Sort field")
    sort_order: str = Field("asc", pattern="^(asc|desc)$", description="Sort order")
