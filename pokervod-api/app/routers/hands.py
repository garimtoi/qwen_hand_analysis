"""Hand endpoints"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from app.database import get_db
from app.models.hand import Hand
from app.schemas.hand import HandResponse, HandListResponse, HandFilterParams
from app.services.video_service import VideoService

router = APIRouter()


@router.get("", response_model=HandListResponse)
async def list_hands(
    video_id: Optional[str] = None,
    winner: Optional[str] = None,
    min_pot_bb: Optional[float] = None,
    max_pot_bb: Optional[float] = None,
    is_all_in: Optional[bool] = None,
    is_showdown: Optional[bool] = None,
    is_highlight: Optional[bool] = None,
    hand_type: Optional[str] = None,
    player: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    sort_by: str = Query("hand_number"),
    sort_order: str = Query("asc", regex="^(asc|desc)$"),
    db: AsyncSession = Depends(get_db)
):
    """
    Get list of hands with filtering and pagination

    - **video_id**: Filter by video
    - **winner**: Filter by winner name
    - **min_pot_bb**: Minimum pot size in BB
    - **max_pot_bb**: Maximum pot size in BB
    - **is_all_in**: Filter all-in hands
    - **is_showdown**: Filter showdown hands
    - **is_highlight**: Filter highlighted hands
    - **hand_type**: Filter by hand type (bluff, cooler, etc.)
    - **player**: Filter hands involving specific player
    """
    from app.services.search_service import SearchService

    search_service = SearchService(db)

    filters = HandFilterParams(
        video_id=video_id,
        winner=winner,
        min_pot_bb=min_pot_bb,
        max_pot_bb=max_pot_bb,
        is_all_in=is_all_in,
        is_showdown=is_showdown,
        is_highlight=is_highlight,
        hand_type=hand_type,
        player=player,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order
    )

    result = await search_service.filter_hands(filters)
    return HandListResponse(**result)


@router.get("/{hand_id}", response_model=HandResponse)
async def get_hand(
    hand_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Get hand details

    - **hand_id**: Hand ID
    """
    from sqlalchemy import select

    result = await db.execute(
        select(Hand).where(Hand.id == hand_id)
    )
    hand = result.scalar_one_or_none()

    if not hand:
        raise HTTPException(status_code=404, detail="Hand not found")

    # Add generated fields
    hand_dict = hand.to_dict()
    hand_dict["duration_sec"] = hand.end_sec - hand.start_sec

    return HandResponse(**hand_dict)


@router.get("/{hand_id}/jump")
async def get_hand_jump_url(
    hand_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Get video jump URL for hand

    - **hand_id**: Hand ID

    Returns URL to jump directly to hand in video player
    """
    from sqlalchemy import select
    from app.services.stream_service import StreamService

    result = await db.execute(
        select(Hand).where(Hand.id == hand_id)
    )
    hand = result.scalar_one_or_none()

    if not hand:
        raise HTTPException(status_code=404, detail="Hand not found")

    # Get video
    video_service = VideoService(db)
    video = await video_service.get_video(hand.video_id)

    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    # Generate jump URL
    stream_service = StreamService()
    hls_url = stream_service.get_hls_url(video.nas_path)

    return {
        "hand_id": hand_id,
        "video_id": hand.video_id,
        "hls_url": hls_url,
        "start_sec": hand.start_sec,
        "end_sec": hand.end_sec,
        "jump_url": f"/watch/{video.id}?t={int(hand.start_sec)}"
    }
