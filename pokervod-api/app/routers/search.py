"""Search endpoints"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from app.database import get_db
from app.schemas.search import (
    SearchQuery,
    SearchResponse,
    AutocompleteResponse,
    TournamentListItem,
    PlayerListItem,
    HandTypeListItem
)
from app.services.search_service import SearchService

router = APIRouter()


@router.get("", response_model=SearchResponse)
async def search(
    q: str = Query(..., min_length=2, description="Search query"),
    tournament_id: Optional[str] = None,
    player: Optional[str] = None,
    hand_type: Optional[str] = None,
    min_pot_bb: Optional[float] = None,
    max_pot_bb: Optional[float] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    sort_by: str = Query("relevance"),
    sort_order: str = Query("desc", regex="^(asc|desc)$"),
    db: AsyncSession = Depends(get_db)
):
    """
    Universal search endpoint

    Search across videos, hands, tournaments, and players

    - **q**: Search query (minimum 2 characters)
    - **tournament_id**: Filter by tournament
    - **player**: Filter by player name
    - **hand_type**: Filter by hand type
    - **min_pot_bb**: Minimum pot size
    - **max_pot_bb**: Maximum pot size
    - **date_from**: Start date (YYYY-MM-DD)
    - **date_to**: End date (YYYY-MM-DD)
    """
    search_service = SearchService(db)

    query = SearchQuery(
        q=q,
        tournament_id=tournament_id,
        player=player,
        hand_type=hand_type,
        min_pot_bb=min_pot_bb,
        max_pot_bb=max_pot_bb,
        date_from=date_from,
        date_to=date_to,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order
    )

    result = await search_service.search(query)
    return result


@router.get("/autocomplete", response_model=AutocompleteResponse)
async def autocomplete(
    q: str = Query(..., min_length=1, description="Search query"),
    db: AsyncSession = Depends(get_db)
):
    """
    Autocomplete suggestions

    - **q**: Partial search query
    """
    search_service = SearchService(db)
    result = await search_service.autocomplete(q)
    return result


@router.get("/tournaments", response_model=list[TournamentListItem])
async def list_tournaments(
    db: AsyncSession = Depends(get_db)
):
    """
    Get list of tournaments for filters

    Returns tournaments with video counts
    """
    search_service = SearchService(db)
    result = await search_service.list_tournaments()
    return result


@router.get("/players", response_model=list[PlayerListItem])
async def list_players(
    limit: int = Query(100, ge=1, le=500),
    db: AsyncSession = Depends(get_db)
):
    """
    Get list of players for filters

    - **limit**: Maximum number of players to return
    """
    search_service = SearchService(db)
    result = await search_service.list_players(limit)
    return result


@router.get("/hand-types", response_model=list[HandTypeListItem])
async def list_hand_types(
    db: AsyncSession = Depends(get_db)
):
    """
    Get list of hand types for filters

    Returns predefined hand types with counts
    """
    search_service = SearchService(db)
    result = await search_service.list_hand_types()
    return result
