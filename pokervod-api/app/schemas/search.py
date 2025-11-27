"""Search-related Pydantic schemas"""
from pydantic import BaseModel, Field
from typing import Optional, List, Any, Dict
from enum import Enum


class SearchType(str, Enum):
    """Search result type"""
    VIDEO = "video"
    HAND = "hand"
    TOURNAMENT = "tournament"
    PLAYER = "player"


class SearchQuery(BaseModel):
    """Search query parameters"""
    q: str = Field(..., min_length=2, description="Search query")

    # Filters
    tournament_id: Optional[str] = None
    player: Optional[str] = None
    hand_type: Optional[str] = None
    min_pot_bb: Optional[float] = None
    max_pot_bb: Optional[float] = None
    date_from: Optional[str] = None
    date_to: Optional[str] = None

    # Pagination
    page: int = Field(1, ge=1, description="Page number")
    page_size: int = Field(20, ge=1, le=100, description="Items per page")

    # Sorting
    sort_by: str = Field("relevance", description="Sort by: relevance, date, pot_size")
    sort_order: str = Field("desc", pattern="^(asc|desc)$", description="Sort order")


class SearchResult(BaseModel):
    """Individual search result"""
    type: SearchType
    id: str
    title: str
    description: Optional[str] = None
    thumbnail_url: Optional[str] = None
    url: str

    # Type-specific fields
    video_id: Optional[str] = None
    hand_number: Optional[int] = None
    start_sec: Optional[float] = None
    tournament_name: Optional[str] = None
    players: Optional[List[str]] = None
    pot_size_bb: Optional[float] = None

    # Relevance
    score: float = 0.0


class SearchResponse(BaseModel):
    """Search response with results"""
    query: str
    total: int
    page: int
    page_size: int
    total_pages: int
    results: List[SearchResult]

    # Active filters
    filters: Dict[str, Any] = {}


class AutocompleteItem(BaseModel):
    """Autocomplete suggestion item"""
    type: SearchType
    value: str
    label: str
    description: Optional[str] = None
    icon: Optional[str] = None


class AutocompleteResponse(BaseModel):
    """Autocomplete response"""
    query: str
    suggestions: List[AutocompleteItem]


class TournamentListItem(BaseModel):
    """Tournament list item for filters"""
    id: str
    name: str
    event_count: int
    video_count: int


class PlayerListItem(BaseModel):
    """Player list item for filters"""
    name: str
    hand_count: int
    tournament_count: int


class HandTypeListItem(BaseModel):
    """Hand type for filters"""
    type: str
    label: str
    count: int
