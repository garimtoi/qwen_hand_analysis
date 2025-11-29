"""
Thumbnail API Routes

Serves multi-candidate thumbnails for OTT video files.
Supports random selection and hover cycling (Netflix-style).

Endpoints:
    GET /api/thumbnails/{file_id}          - Get random thumbnail
    GET /api/thumbnails/{file_id}/{index}  - Get specific thumbnail
    GET /api/thumbnails/{file_id}/list     - List available thumbnails
"""

import random
from pathlib import Path
from typing import Optional, List

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel


router = APIRouter(prefix="/api/thumbnails")

# Thumbnail directory - NAS storage
# API serves thumbnails from NAS where they are copied after generation
import os
THUMBNAIL_DIR = Path(os.getenv("THUMBNAIL_DIR", r"\\10.10.100.122\docker\GGPNAs\thumbnails"))
DEFAULT_THUMBNAIL_COUNT = 5


class ThumbnailInfo(BaseModel):
    """Thumbnail metadata"""
    file_id: str
    index: int
    url: str


class ThumbnailList(BaseModel):
    """List of available thumbnails for a file"""
    file_id: str
    count: int
    thumbnails: List[ThumbnailInfo]


def get_thumbnail_path(file_id: str, index: int) -> Optional[Path]:
    """Get path to a specific thumbnail"""
    thumb_dir = THUMBNAIL_DIR / str(file_id)
    thumb_path = thumb_dir / f"thumb_{index}.jpg"

    if thumb_path.exists():
        return thumb_path
    return None


def get_available_thumbnails(file_id: str) -> List[int]:
    """Get list of available thumbnail indices for a file"""
    thumb_dir = THUMBNAIL_DIR / str(file_id)

    if not thumb_dir.exists():
        return []

    indices = []
    for thumb_file in thumb_dir.glob("thumb_*.jpg"):
        try:
            # Extract index from filename (thumb_0.jpg -> 0)
            index = int(thumb_file.stem.split("_")[1])
            indices.append(index)
        except (ValueError, IndexError):
            continue

    return sorted(indices)


@router.get("/{file_id}", response_class=FileResponse)
async def get_random_thumbnail(
    file_id: str,
    seed: Optional[int] = Query(None, description="Random seed for consistent selection")
):
    """
    Get a random thumbnail for a video file.

    Use `seed` parameter to get consistent results (e.g., same thumbnail per session).
    """
    available = get_available_thumbnails(file_id)

    if not available:
        raise HTTPException(
            status_code=404,
            detail=f"No thumbnails found for file {file_id}"
        )

    # Select random index (with optional seed for consistency)
    if seed is not None:
        random.seed(seed)

    index = random.choice(available)
    thumb_path = get_thumbnail_path(file_id, index)

    return FileResponse(
        path=str(thumb_path),
        media_type="image/jpeg",
        headers={
            "Cache-Control": "public, max-age=86400",  # Cache for 1 day
            "X-Thumbnail-Index": str(index),
            "Access-Control-Allow-Origin": "*",
            "Cross-Origin-Resource-Policy": "cross-origin"
        }
    )


@router.get("/{file_id}/list", response_model=ThumbnailList)
async def list_thumbnails(file_id: str):
    """
    List all available thumbnails for a video file.

    Useful for implementing hover cycling on the frontend.
    """
    available = get_available_thumbnails(file_id)

    if not available:
        raise HTTPException(
            status_code=404,
            detail=f"No thumbnails found for file {file_id}"
        )

    thumbnails = [
        ThumbnailInfo(
            file_id=file_id,
            index=i,
            url=f"/api/thumbnails/{file_id}/{i}"
        )
        for i in available
    ]

    return ThumbnailList(
        file_id=file_id,
        count=len(thumbnails),
        thumbnails=thumbnails
    )


@router.get("/{file_id}/{index}", response_class=FileResponse)
async def get_thumbnail_by_index(file_id: str, index: int):
    """
    Get a specific thumbnail by index.

    Index ranges from 0 to 4 (5 thumbnails per video):
    - 0: 25% of video
    - 1: 40% of video
    - 2: 55% of video
    - 3: 70% of video
    - 4: 90% of video
    """
    thumb_path = get_thumbnail_path(file_id, index)

    if not thumb_path:
        raise HTTPException(
            status_code=404,
            detail=f"Thumbnail {index} not found for file {file_id}"
        )

    return FileResponse(
        path=str(thumb_path),
        media_type="image/jpeg",
        headers={
            "Cache-Control": "public, max-age=86400",  # Cache for 1 day
            "X-Thumbnail-Index": str(index),
            "Access-Control-Allow-Origin": "*",
            "Cross-Origin-Resource-Policy": "cross-origin"
        }
    )
