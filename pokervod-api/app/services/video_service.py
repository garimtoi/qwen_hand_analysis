"""Video service - business logic for video operations"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_, desc, asc
from typing import Optional, Dict, Any

from app.models.video import Video
from app.models.hand import Hand
from app.schemas.video import VideoFilterParams, VideoResponse, VideoDetailResponse
from app.schemas.hand import HandResponse


class VideoService:
    """Video service for CRUD operations"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def list_videos(self, filters: VideoFilterParams) -> Dict[str, Any]:
        """
        List videos with filtering, pagination, and sorting

        Returns:
            {
                "total": int,
                "page": int,
                "page_size": int,
                "total_pages": int,
                "items": List[VideoResponse]
            }
        """
        # Build query
        query = select(Video)

        # Apply filters
        if filters.tournament_id:
            query = query.where(Video.tournament_id == filters.tournament_id)

        if filters.day is not None:
            query = query.where(Video.day == filters.day)

        if filters.table_number is not None:
            query = query.where(Video.table_number == filters.table_number)

        if filters.analysis_status:
            query = query.where(Video.analysis_status == filters.analysis_status)

        if filters.search:
            search_pattern = f"%{filters.search}%"
            query = query.where(
                or_(
                    Video.filename.ilike(search_pattern),
                    Video.tournament_name.ilike(search_pattern),
                    Video.event_name.ilike(search_pattern)
                )
            )

        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.db.execute(count_query)
        total = total_result.scalar()

        # Apply sorting
        sort_column = getattr(Video, filters.sort_by, Video.created_at)
        if filters.sort_order == "desc":
            query = query.order_by(desc(sort_column))
        else:
            query = query.order_by(asc(sort_column))

        # Apply pagination
        offset = (filters.page - 1) * filters.page_size
        query = query.offset(offset).limit(filters.page_size)

        # Execute query
        result = await self.db.execute(query)
        videos = result.scalars().all()

        # Calculate total pages
        total_pages = (total + filters.page_size - 1) // filters.page_size

        return {
            "total": total,
            "page": filters.page,
            "page_size": filters.page_size,
            "total_pages": total_pages,
            "items": [VideoResponse.model_validate(v) for v in videos]
        }

    async def get_video(self, video_id: str) -> Optional[VideoDetailResponse]:
        """Get video by ID with hands"""
        result = await self.db.execute(
            select(Video).where(Video.id == video_id)
        )
        video = result.scalar_one_or_none()

        if not video:
            return None

        # Get hands for this video
        hands_result = await self.db.execute(
            select(Hand)
            .where(Hand.video_id == video_id)
            .order_by(Hand.hand_number)
        )
        hands = hands_result.scalars().all()

        # Convert to response
        video_dict = video.to_dict()
        video_dict["hands"] = [HandResponse.model_validate(h) for h in hands]

        return VideoDetailResponse(**video_dict)

    async def get_video_hands(
        self,
        video_id: str,
        page: int = 1,
        page_size: int = 50
    ) -> Dict[str, Any]:
        """Get paginated hands for a video"""
        # Count total hands
        count_query = select(func.count()).where(Hand.video_id == video_id)
        total_result = await self.db.execute(count_query)
        total = total_result.scalar()

        # Get hands with pagination
        offset = (page - 1) * page_size
        query = (
            select(Hand)
            .where(Hand.video_id == video_id)
            .order_by(Hand.hand_number)
            .offset(offset)
            .limit(page_size)
        )

        result = await self.db.execute(query)
        hands = result.scalars().all()

        total_pages = (total + page_size - 1) // page_size

        return {
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": total_pages,
            "items": [HandResponse.model_validate(h) for h in hands]
        }

    async def create_video(self, video_data: Dict[str, Any]) -> Video:
        """Create new video record"""
        video = Video(**video_data)
        self.db.add(video)
        await self.db.commit()
        await self.db.refresh(video)
        return video

    async def update_video(self, video_id: str, updates: Dict[str, Any]) -> Optional[Video]:
        """Update video record"""
        result = await self.db.execute(
            select(Video).where(Video.id == video_id)
        )
        video = result.scalar_one_or_none()

        if not video:
            return None

        for key, value in updates.items():
            setattr(video, key, value)

        await self.db.commit()
        await self.db.refresh(video)
        return video
