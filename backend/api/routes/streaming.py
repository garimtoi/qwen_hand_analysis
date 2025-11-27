"""
HLS Streaming API Routes

Provides HLS streaming endpoints that integrate with nginx-vod-module.
Maps PostgreSQL file records to HLS URLs for video streaming.
"""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import RedirectResponse, JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import os

from backend.api.database import get_db
from backend.models.ott_models import File

router = APIRouter(prefix="/api/streaming", tags=["Streaming"])

# nginx-vod-module base URL (configurable via environment)
NGINX_VOD_BASE_URL = os.getenv('NGINX_VOD_BASE_URL', 'http://localhost:5080')


# ============================================================
# Helper Functions
# ============================================================

def generate_hls_url(file_path: str, playlist: str = 'master.m3u8') -> str:
    """
    Generate HLS URL from file path

    Args:
        file_path: NAS file path (e.g., '/media/WSOP/2025/Day1/table1.mp4')
        playlist: Playlist type ('master.m3u8' or 'index.m3u8')

    Returns:
        HLS URL (e.g., 'http://localhost:5080/hls/WSOP/2025/Day1/table1.mp4/master.m3u8')
    """
    # Remove /media prefix if present
    if file_path.startswith('/media/'):
        file_path = file_path[7:]
    elif file_path.startswith('media/'):
        file_path = file_path[6:]

    # Remove leading slash
    file_path = file_path.lstrip('/')

    # Construct HLS URL
    return f"{NGINX_VOD_BASE_URL}/hls/{file_path}/{playlist}"


def generate_dash_url(file_path: str) -> Optional[str]:
    """
    Generate DASH URL from file path (future support)

    Args:
        file_path: NAS file path

    Returns:
        DASH URL or None if not supported
    """
    # TODO: Implement DASH support
    return None


def generate_thumbnail_url(file_path: str, time_sec: int = 0) -> str:
    """
    Generate thumbnail URL from file path

    Args:
        file_path: NAS file path
        time_sec: Thumbnail timestamp in seconds

    Returns:
        Thumbnail URL (e.g., 'http://localhost:5080/thumb/WSOP/.../thumb-00001.jpg')
    """
    # Remove /media prefix
    if file_path.startswith('/media/'):
        file_path = file_path[7:]
    elif file_path.startswith('media/'):
        file_path = file_path[6:]

    file_path = file_path.lstrip('/')

    # nginx-vod-module thumbnail format
    thumb_index = time_sec // 10 + 1  # Assuming 10s interval
    return f"{NGINX_VOD_BASE_URL}/thumb/{file_path}/thumb-{thumb_index:05d}.jpg"


# ============================================================
# Streaming Endpoints
# ============================================================

@router.get("/test/{file_id}")
async def test_hls_streaming(
    file_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Test HLS URL generation for a file

    Returns HLS URLs and metadata without redirecting

    Example:
        GET /api/streaming/test/wsop-2025-day1-table1
    """
    # Query file from database
    result = await db.execute(
        select(File).where(File.id == file_id)
    )
    file = result.scalar_one_or_none()

    if not file:
        raise HTTPException(status_code=404, detail=f"File not found: {file_id}")

    # Generate streaming URLs
    hls_master_url = generate_hls_url(file.nas_path, 'master.m3u8')
    hls_index_url = generate_hls_url(file.nas_path, 'index.m3u8')
    dash_url = generate_dash_url(file.nas_path)
    thumbnail_url = generate_thumbnail_url(file.nas_path, time_sec=0)

    return {
        "file_id": file.id,
        "filename": file.filename,
        "nas_path": file.nas_path,
        "duration_sec": file.duration_sec or 0,
        "resolution": file.resolution,
        "streaming": {
            "hls_master": hls_master_url,
            "hls_index": hls_index_url,
            "dash": dash_url,
        },
        "thumbnails": {
            "default": thumbnail_url,
            "base_url": f"{NGINX_VOD_BASE_URL}/thumb/{file.nas_path.lstrip('/media/')}/thumb-{{index:05d}}.jpg",
        },
        "metadata": {
            "codec": file.codec,
            "fps": file.fps,
            "bitrate_kbps": file.bitrate_kbps,
        }
    }


@router.get("/manifest/{file_id}")
async def get_hls_manifest(
    file_id: str,
    playlist: str = Query(default='master.m3u8', regex='^(master|index)\\.m3u8$'),
    db: AsyncSession = Depends(get_db)
):
    """
    Get HLS manifest for a file (redirects to nginx-vod-module)

    Args:
        file_id: File ID from database
        playlist: Playlist type ('master.m3u8' or 'index.m3u8')

    Returns:
        Redirect to HLS manifest URL

    Example:
        GET /api/streaming/manifest/wsop-2025-day1-table1
        GET /api/streaming/manifest/wsop-2025-day1-table1?playlist=index.m3u8
    """
    # Query file from database
    result = await db.execute(
        select(File).where(File.id == file_id)
    )
    file = result.scalar_one_or_none()

    if not file:
        raise HTTPException(status_code=404, detail=f"File not found: {file_id}")

    # Generate HLS URL
    hls_url = generate_hls_url(file.nas_path, playlist)

    # Redirect to nginx-vod-module
    return RedirectResponse(url=hls_url, status_code=302)


@router.get("/segment/{file_id}/{segment_name}")
async def get_hls_segment(
    file_id: str,
    segment_name: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Get HLS segment for a file (redirects to nginx-vod-module)

    Args:
        file_id: File ID from database
        segment_name: Segment name (e.g., 'seg-1.ts')

    Returns:
        Redirect to HLS segment URL

    Example:
        GET /api/streaming/segment/wsop-2025-day1-table1/seg-1.ts
    """
    # Query file from database
    result = await db.execute(
        select(File).where(File.id == file_id)
    )
    file = result.scalar_one_or_none()

    if not file:
        raise HTTPException(status_code=404, detail=f"File not found: {file_id}")

    # Validate segment name (security)
    if not segment_name.endswith('.ts') or '/' in segment_name or '\\' in segment_name:
        raise HTTPException(status_code=400, detail="Invalid segment name")

    # Generate segment URL
    file_path = file.nas_path.lstrip('/media/').lstrip('media/').lstrip('/')
    segment_url = f"{NGINX_VOD_BASE_URL}/hls/{file_path}/{segment_name}"

    # Redirect to nginx-vod-module
    return RedirectResponse(url=segment_url, status_code=302)


@router.get("/thumbnail/{file_id}")
async def get_thumbnail(
    file_id: str,
    time_sec: int = Query(default=0, ge=0, description="Thumbnail timestamp in seconds"),
    db: AsyncSession = Depends(get_db)
):
    """
    Get thumbnail for a file at specific timestamp

    Args:
        file_id: File ID from database
        time_sec: Timestamp in seconds (default: 0)

    Returns:
        Redirect to thumbnail URL

    Example:
        GET /api/streaming/thumbnail/wsop-2025-day1-table1?time_sec=120
    """
    # Query file from database
    result = await db.execute(
        select(File).where(File.id == file_id)
    )
    file = result.scalar_one_or_none()

    if not file:
        raise HTTPException(status_code=404, detail=f"File not found: {file_id}")

    # Generate thumbnail URL
    thumbnail_url = generate_thumbnail_url(file.nas_path, time_sec)

    # Redirect to nginx-vod-module
    return RedirectResponse(url=thumbnail_url, status_code=302)


@router.get("/info/{file_id}")
async def get_streaming_info(
    file_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Get comprehensive streaming information for a file

    Returns all available streaming URLs and metadata

    Example:
        GET /api/streaming/info/wsop-2025-day1-table1
    """
    # Query file from database
    result = await db.execute(
        select(File).where(File.id == file_id)
    )
    file = result.scalar_one_or_none()

    if not file:
        raise HTTPException(status_code=404, detail=f"File not found: {file_id}")

    # Generate all URLs
    hls_master_url = generate_hls_url(file.nas_path, 'master.m3u8')
    hls_index_url = generate_hls_url(file.nas_path, 'index.m3u8')

    return {
        "file_id": file.id,
        "filename": file.filename,
        "nas_path": file.nas_path,
        "event_id": file.event_id,
        "streaming": {
            "protocol": "HLS",
            "urls": {
                "master_playlist": hls_master_url,
                "media_playlist": hls_index_url,
                "segment_pattern": f"{NGINX_VOD_BASE_URL}/hls/{file.nas_path.lstrip('/media/')}/seg-{{n}}.ts",
            },
            "features": {
                "adaptive_bitrate": True,
                "seeking": True,
                "thumbnail_preview": True,
            }
        },
        "metadata": {
            "duration_sec": file.duration_sec,
            "resolution": file.resolution,
            "codec": file.codec,
            "fps": file.fps,
            "bitrate_kbps": file.bitrate_kbps,
            "size_bytes": file.size_bytes,
        },
        "player_config": {
            "recommended_player": "video.js with videojs-contrib-hls",
            "crossOrigin": "anonymous",
            "preload": "metadata",
            "controls": True,
        }
    }


@router.get("/health")
async def streaming_health_check():
    """
    Health check for streaming service

    Verifies nginx-vod-module is accessible
    """
    import httpx

    try:
        # Check nginx-vod-module health
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{NGINX_VOD_BASE_URL}/health", timeout=5.0)
            nginx_healthy = response.status_code == 200
    except Exception as e:
        nginx_healthy = False

    return {
        "status": "healthy" if nginx_healthy else "degraded",
        "nginx_vod_module": {
            "status": "up" if nginx_healthy else "down",
            "base_url": NGINX_VOD_BASE_URL,
        }
    }
