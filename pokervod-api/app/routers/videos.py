"""Video endpoints"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import Optional

from app.database import get_db
from app.models.video import Video
from app.schemas.video import VideoResponse, VideoListResponse, VideoDetailResponse, VideoFilterParams
from app.services.video_service import VideoService
from app.services.stream_service import StreamService

router = APIRouter()


@router.get("", response_model=VideoListResponse)
async def list_videos(
    tournament_id: Optional[str] = None,
    day: Optional[int] = None,
    table_number: Optional[int] = None,
    analysis_status: Optional[str] = None,
    search: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    sort_by: str = Query("created_at"),
    sort_order: str = Query("desc", regex="^(asc|desc)$"),
    db: AsyncSession = Depends(get_db)
):
    """
    Get list of videos with filtering and pagination

    - **tournament_id**: Filter by tournament
    - **day**: Filter by day number
    - **table_number**: Filter by table number
    - **analysis_status**: Filter by analysis status (pending, processing, completed, failed)
    - **search**: Search in filename and tournament name
    - **page**: Page number (starts at 1)
    - **page_size**: Items per page (max 100)
    """
    video_service = VideoService(db)

    filters = VideoFilterParams(
        tournament_id=tournament_id,
        day=day,
        table_number=table_number,
        analysis_status=analysis_status,
        search=search,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order
    )

    result = await video_service.list_videos(filters)

    # Add stream URLs
    stream_service = StreamService()
    for item in result["items"]:
        item.stream_url = stream_service.get_hls_url(item.nas_path)

    return VideoListResponse(**result)


@router.get("/{video_id}", response_model=VideoDetailResponse)
async def get_video(
    video_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Get video details with hands

    - **video_id**: Video ID
    """
    video_service = VideoService(db)
    video = await video_service.get_video(video_id)

    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    # Add stream URL
    stream_service = StreamService()
    video.stream_url = stream_service.get_hls_url(video.nas_path)

    return video


@router.get("/{video_id}/hands")
async def get_video_hands(
    video_id: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db)
):
    """
    Get hands for a specific video

    - **video_id**: Video ID
    - **page**: Page number
    - **page_size**: Items per page (max 200 for hands)
    """
    from app.services.video_service import VideoService

    video_service = VideoService(db)
    result = await video_service.get_video_hands(video_id, page, page_size)

    if result["total"] == 0:
        # Check if video exists
        video = await video_service.get_video(video_id)
        if not video:
            raise HTTPException(status_code=404, detail="Video not found")

    return result


@router.post("/{video_id}/analyze")
async def trigger_analysis(
    video_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Trigger hand analysis for a video (background task)

    - **video_id**: Video ID
    """
    video_service = VideoService(db)
    video = await video_service.get_video(video_id)

    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    # TODO: Trigger background analysis task
    # For MVP, return placeholder response

    return {
        "status": "analyzing",
        "message": f"Analysis started for video {video_id}",
        "video_id": video_id
    }


@router.get("/{video_id}/stream")
async def get_stream_url(
    video_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Get HLS stream URL for video

    - **video_id**: Video ID
    """
    video_service = VideoService(db)
    video = await video_service.get_video(video_id)

    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    stream_service = StreamService()
    hls_url = stream_service.get_hls_url(video.nas_path)

    return {
        "video_id": video_id,
        "hls_url": hls_url,
        "dash_url": None,  # Future feature
        "duration_sec": video.duration_sec
    }
