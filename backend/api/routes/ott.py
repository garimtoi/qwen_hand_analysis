"""
OTT Platform API Routes

Catalog, SubCatalog, Tournament, Event, File, Hand, Player, Search APIs
Matches frontend/lib/api/ott.ts endpoints

Updated: SubCatalog routes added for folder-based categorization
Reloaded: 2025-11-30 05:20
"""

import os
from pathlib import Path
from typing import List, Optional
from urllib.parse import quote
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, desc
from sqlalchemy.orm import selectinload

from backend.api.database import get_db
from backend.models.ott_models import Catalog, SubCatalog, Tournament, Event, File, Hand, Player
from backend.api.services.search_service import SearchService

# Development fallback: public HLS test stream (Big Buck Bunny)
# Set USE_DEV_HLS_FALLBACK=false in production when HLS server is available
DEV_FALLBACK_HLS = "https://test-streams.mux.dev/x36xhzz/x36xhzz.m3u8"
USE_DEV_FALLBACK = os.getenv("USE_DEV_HLS_FALLBACK", "true").lower() == "true"

router = APIRouter(prefix="/ott", tags=["OTT"])


def _get_content_disposition(filename: str, disposition: str = "inline") -> str:
    """
    Generate RFC 5987 compliant Content-Disposition header for non-ASCII filenames.
    Uses UTF-8 encoding with percent-encoding for special characters.
    """
    # Try ASCII-only first (faster path for simple filenames)
    try:
        filename.encode('ascii')
        return f'{disposition}; filename="{filename}"'
    except UnicodeEncodeError:
        # Use RFC 5987 format: filename*=UTF-8''percent-encoded-filename
        encoded = quote(filename, safe='')
        return f"{disposition}; filename*=UTF-8''{encoded}"


# ============================================================
# Catalog APIs
# ============================================================

@router.get("/catalogs")
async def get_catalogs(db: AsyncSession = Depends(get_db)):
    """Get all catalogs with tournament and subcatalog counts"""
    result = await db.execute(
        select(Catalog)
        .options(selectinload(Catalog.tournaments))
        .options(selectinload(Catalog.subcatalogs))
    )
    catalogs = result.scalars().all()

    return [
        {
            "id": c.id,
            "name": c.name,
            "description": c.description,
            "tournament_count": len(c.tournaments) if c.tournaments else 0,
            "subcatalog_count": len(c.subcatalogs) if c.subcatalogs else 0,
            "created_at": c.created_at.isoformat() if c.created_at else None,
            "updated_at": c.updated_at.isoformat() if c.updated_at else None,
        }
        for c in catalogs
    ]


@router.get("/catalogs/{catalog_id}")
async def get_catalog(catalog_id: str, db: AsyncSession = Depends(get_db)):
    """Get single catalog by ID"""
    result = await db.execute(
        select(Catalog)
        .options(selectinload(Catalog.tournaments))
        .options(selectinload(Catalog.subcatalogs))
        .where(Catalog.id == catalog_id)
    )
    catalog = result.scalar_one_or_none()

    if not catalog:
        raise HTTPException(status_code=404, detail="Catalog not found")

    return {
        "id": catalog.id,
        "name": catalog.name,
        "description": catalog.description,
        "tournament_count": len(catalog.tournaments) if catalog.tournaments else 0,
        "subcatalog_count": len(catalog.subcatalogs) if catalog.subcatalogs else 0,
        "created_at": catalog.created_at.isoformat() if catalog.created_at else None,
        "updated_at": catalog.updated_at.isoformat() if catalog.updated_at else None,
    }


@router.get("/catalogs/{catalog_id}/tournaments")
async def get_catalog_tournaments(catalog_id: str, db: AsyncSession = Depends(get_db)):
    """Get tournaments for a catalog"""
    result = await db.execute(
        select(Tournament)
        .options(selectinload(Tournament.events))
        .where(Tournament.catalog_id == catalog_id)
        .order_by(desc(Tournament.year), Tournament.name)
    )
    tournaments = result.scalars().all()

    return [
        {
            "id": t.id,
            "catalog_id": t.catalog_id,
            "name": t.name,
            "year": t.year,
            "location": t.location,
            "start_date": t.start_date.isoformat() if t.start_date else None,
            "end_date": t.end_date.isoformat() if t.end_date else None,
            "event_count": len(t.events) if t.events else t.event_count or 0,
            "created_at": t.created_at.isoformat() if t.created_at else None,
        }
        for t in tournaments
    ]


@router.get("/catalogs/{catalog_id}/files")
async def get_catalog_files(
    catalog_id: str,
    limit: int = Query(12, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    """
    Get files directly for a catalog (flattened - no tree navigation).
    Joins through Tournament -> Event -> File to get all files in a catalog.
    Ordered by newest first.
    """
    # Join File -> Event -> Tournament to filter by catalog_id
    result = await db.execute(
        select(File)
        .join(Event, File.event_id == Event.id)
        .join(Tournament, Event.tournament_id == Tournament.id)
        .where(Tournament.catalog_id == catalog_id)
        .order_by(desc(File.created_at), File.filename)
        .limit(limit)
        .offset(offset)
    )
    files = result.scalars().all()

    # Get total count
    count_result = await db.execute(
        select(func.count(File.id))
        .join(Event, File.event_id == Event.id)
        .join(Tournament, Event.tournament_id == Tournament.id)
        .where(Tournament.catalog_id == catalog_id)
    )
    total = count_result.scalar() or 0

    return {
        "catalog_id": catalog_id,
        "files": [_file_to_dict(f) for f in files],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/catalogs/{catalog_id}/subcatalogs")
async def get_catalog_subcatalogs(catalog_id: str, db: AsyncSession = Depends(get_db)):
    """Get subcatalogs for a catalog"""
    result = await db.execute(
        select(SubCatalog)
        .options(selectinload(SubCatalog.tournaments))
        .where(SubCatalog.catalog_id == catalog_id)
        .order_by(SubCatalog.display_order, SubCatalog.name)
    )
    subcatalogs = result.scalars().all()

    return [_subcatalog_to_dict(sc) for sc in subcatalogs]


# ============================================================
# SubCatalog APIs
# ============================================================

@router.get("/subcatalogs/{subcatalog_id}")
async def get_subcatalog(subcatalog_id: str, db: AsyncSession = Depends(get_db)):
    """Get single subcatalog by ID"""
    result = await db.execute(
        select(SubCatalog)
        .options(selectinload(SubCatalog.tournaments))
        .where(SubCatalog.id == subcatalog_id)
    )
    subcatalog = result.scalar_one_or_none()

    if not subcatalog:
        raise HTTPException(status_code=404, detail="SubCatalog not found")

    return _subcatalog_to_dict(subcatalog)


@router.get("/subcatalogs/{subcatalog_id}/tournaments")
async def get_subcatalog_tournaments(subcatalog_id: str, db: AsyncSession = Depends(get_db)):
    """Get tournaments for a subcatalog"""
    result = await db.execute(
        select(Tournament)
        .options(selectinload(Tournament.events))
        .where(Tournament.subcatalog_id == subcatalog_id)
        .order_by(desc(Tournament.year), Tournament.name)
    )
    tournaments = result.scalars().all()

    return [
        {
            "id": t.id,
            "catalog_id": t.catalog_id,
            "subcatalog_id": t.subcatalog_id,
            "name": t.name,
            "year": t.year,
            "location": t.location,
            "start_date": t.start_date.isoformat() if t.start_date else None,
            "end_date": t.end_date.isoformat() if t.end_date else None,
            "event_count": len(t.events) if t.events else t.event_count or 0,
            "created_at": t.created_at.isoformat() if t.created_at else None,
        }
        for t in tournaments
    ]


@router.get("/subcatalogs/{subcatalog_id}/files")
async def get_subcatalog_files(
    subcatalog_id: str,
    limit: int = Query(12, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    """
    Get files directly for a subcatalog (flattened - no tree navigation).
    Joins through Tournament -> Event -> File to get all files in a subcatalog.
    Ordered by newest first.
    """
    # Join File -> Event -> Tournament to filter by subcatalog_id
    result = await db.execute(
        select(File)
        .join(Event, File.event_id == Event.id)
        .join(Tournament, Event.tournament_id == Tournament.id)
        .where(Tournament.subcatalog_id == subcatalog_id)
        .order_by(desc(File.created_at), File.filename)
        .limit(limit)
        .offset(offset)
    )
    files = result.scalars().all()

    # Get total count
    count_result = await db.execute(
        select(func.count(File.id))
        .join(Event, File.event_id == Event.id)
        .join(Tournament, Event.tournament_id == Tournament.id)
        .where(Tournament.subcatalog_id == subcatalog_id)
    )
    total = count_result.scalar() or 0

    return {
        "subcatalog_id": subcatalog_id,
        "files": [_file_to_dict(f) for f in files],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


# ============================================================
# Tournament APIs
# ============================================================

@router.get("/tournaments/{tournament_id}")
async def get_tournament(tournament_id: str, db: AsyncSession = Depends(get_db)):
    """Get single tournament by ID"""
    result = await db.execute(
        select(Tournament)
        .options(selectinload(Tournament.events))
        .where(Tournament.id == tournament_id)
    )
    tournament = result.scalar_one_or_none()

    if not tournament:
        raise HTTPException(status_code=404, detail="Tournament not found")

    return {
        "id": tournament.id,
        "catalog_id": tournament.catalog_id,
        "name": tournament.name,
        "year": tournament.year,
        "location": tournament.location,
        "start_date": tournament.start_date.isoformat() if tournament.start_date else None,
        "end_date": tournament.end_date.isoformat() if tournament.end_date else None,
        "event_count": len(tournament.events) if tournament.events else tournament.event_count or 0,
        "created_at": tournament.created_at.isoformat() if tournament.created_at else None,
    }


@router.get("/tournaments/{tournament_id}/events")
async def get_tournament_events(tournament_id: str, db: AsyncSession = Depends(get_db)):
    """Get events for a tournament"""
    result = await db.execute(
        select(Event)
        .options(selectinload(Event.files))
        .where(Event.tournament_id == tournament_id)
        .order_by(Event.day, Event.session)
    )
    events = result.scalars().all()

    return [
        {
            "id": e.id,
            "tournament_id": e.tournament_id,
            "name": e.name,
            "day": e.day,
            "session": e.session,
            "file_count": len(e.files) if e.files else e.file_count or 0,
            "created_at": e.created_at.isoformat() if e.created_at else None,
        }
        for e in events
    ]


# ============================================================
# Event APIs
# ============================================================

@router.get("/events/{event_id}")
async def get_event(event_id: str, db: AsyncSession = Depends(get_db)):
    """Get single event by ID"""
    result = await db.execute(
        select(Event)
        .options(selectinload(Event.files))
        .where(Event.id == event_id)
    )
    event = result.scalar_one_or_none()

    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    return {
        "id": event.id,
        "tournament_id": event.tournament_id,
        "name": event.name,
        "day": event.day,
        "session": event.session,
        "file_count": len(event.files) if event.files else event.file_count or 0,
        "created_at": event.created_at.isoformat() if event.created_at else None,
    }


@router.get("/events/{event_id}/files")
async def get_event_files(event_id: str, db: AsyncSession = Depends(get_db)):
    """Get files for an event"""
    result = await db.execute(
        select(File)
        .where(File.event_id == event_id)
        .order_by(File.filename)
    )
    files = result.scalars().all()

    return [_file_to_dict(f) for f in files]


# ============================================================
# File APIs
# ============================================================

@router.get("/files/{file_id}")
async def get_file(file_id: str, db: AsyncSession = Depends(get_db)):
    """Get single file by ID"""
    result = await db.execute(
        select(File).where(File.id == file_id)
    )
    file = result.scalar_one_or_none()

    if not file:
        raise HTTPException(status_code=404, detail="File not found")

    return _file_to_dict(file)


def get_nas_file_path(nas_path: str) -> Optional[Path]:
    """
    NAS 경로를 로컬 접근 가능한 경로로 변환

    DB의 nas_path 형식: \\\\10.10.100.122\\docker\\GGPNAs/ARCHIVE/...
    """
    if not nas_path:
        return None

    # UNC 경로 정규화 (Windows 형식으로)
    file_path = nas_path.replace('/', '\\')

    # 이미 UNC 형식이면 그대로 사용
    if file_path.startswith('\\\\'):
        return Path(file_path)

    return None


@router.get("/files/{file_id}/stream")
async def get_file_stream(file_id: str, db: AsyncSession = Depends(get_db)):
    """Get stream info for a file"""
    result = await db.execute(
        select(File).where(File.id == file_id)
    )
    file = result.scalar_one_or_none()

    if not file:
        raise HTTPException(status_code=404, detail="File not found")

    # Direct MP4 streaming URL (NAS path accessible via API)
    # Frontend VideoPlayer will use this URL directly
    mp4_url = f"/ott/files/{file_id}/video"

    # Check if file exists on NAS
    nas_file_path = get_nas_file_path(file.nas_path)
    file_exists = nas_file_path and nas_file_path.exists() if nas_file_path else False

    # Use fallback HLS for development if NAS not accessible
    if USE_DEV_FALLBACK and not file_exists:
        hls_url = DEV_FALLBACK_HLS
        is_fallback = True
    else:
        hls_url = mp4_url  # Use direct MP4 URL
        is_fallback = False

    return {
        "hls_url": hls_url,
        "dash_url": None,
        "duration_sec": file.duration_sec or 0,
        "resolution": file.resolution or "unknown",
        "nas_path": file.nas_path,
        "is_fallback": is_fallback,
        "file_exists": file_exists,
    }


@router.get("/files/{file_id}/video")
async def stream_video_file(file_id: str, request: Request, db: AsyncSession = Depends(get_db)):
    """
    Stream video file directly from NAS with Range request support

    Supports:
    - Progressive download
    - Range requests for seeking (required for video playback)
    """
    result = await db.execute(
        select(File).where(File.id == file_id)
    )
    file = result.scalar_one_or_none()

    if not file:
        raise HTTPException(status_code=404, detail="File not found")

    # Get NAS file path
    nas_file_path = get_nas_file_path(file.nas_path)
    if not nas_file_path or not nas_file_path.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Video file not found on NAS: {file.nas_path}"
        )

    file_size = nas_file_path.stat().st_size

    # Determine content type based on extension
    ext = nas_file_path.suffix.lower()
    content_types = {
        '.mp4': 'video/mp4',
        '.avi': 'video/x-msvideo',
        '.mkv': 'video/x-matroska',
        '.mov': 'video/quicktime',
        '.webm': 'video/webm',
    }
    content_type = content_types.get(ext, 'video/mp4')

    # Handle Range header for seeking
    range_header = request.headers.get('range')

    if range_header:
        # Parse Range header: "bytes=start-end"
        range_match = range_header.replace('bytes=', '').split('-')
        start = int(range_match[0]) if range_match[0] else 0
        end = int(range_match[1]) if range_match[1] else file_size - 1

        # Ensure valid range
        if start >= file_size:
            raise HTTPException(status_code=416, detail="Range not satisfiable")
        end = min(end, file_size - 1)

        chunk_size = end - start + 1

        def iter_file():
            with open(nas_file_path, 'rb') as f:
                f.seek(start)
                remaining = chunk_size
                while remaining > 0:
                    read_size = min(8192, remaining)
                    data = f.read(read_size)
                    if not data:
                        break
                    remaining -= len(data)
                    yield data

        return StreamingResponse(
            iter_file(),
            status_code=206,
            media_type=content_type,
            headers={
                'Content-Range': f'bytes {start}-{end}/{file_size}',
                'Accept-Ranges': 'bytes',
                'Content-Length': str(chunk_size),
                'Content-Disposition': _get_content_disposition(nas_file_path.name, "inline"),
            }
        )
    else:
        # Full file response - use ASCII-safe filename for FileResponse
        # FileResponse internally sets Content-Disposition, so we override with headers
        return FileResponse(
            path=nas_file_path,
            media_type=content_type,
            headers={
                'Accept-Ranges': 'bytes',
                'Content-Length': str(file_size),
                'Content-Disposition': _get_content_disposition(nas_file_path.name, "inline"),
            }
        )


@router.get("/files/{file_id}/hands")
async def get_file_hands(file_id: str, db: AsyncSession = Depends(get_db)):
    """Get hands for a file"""
    result = await db.execute(
        select(Hand)
        .where(Hand.file_id == file_id)
        .order_by(Hand.start_sec)
    )
    hands = result.scalars().all()

    return [_hand_to_dict(h) for h in hands]


@router.post("/files/{file_id}/analyze")
async def trigger_file_analysis(file_id: str, db: AsyncSession = Depends(get_db)):
    """Trigger analysis for a file"""
    result = await db.execute(
        select(File).where(File.id == file_id)
    )
    file = result.scalar_one_or_none()

    if not file:
        raise HTTPException(status_code=404, detail="File not found")

    # Queue analysis job (simplified - in production use proper job queue)
    file.analysis_status = 'analyzing'
    await db.commit()

    return {"job_id": f"job_{file_id}"}


# ============================================================
# Hand APIs
# ============================================================

@router.get("/hands/{hand_id}")
async def get_hand(hand_id: int, db: AsyncSession = Depends(get_db)):
    """Get single hand by ID"""
    result = await db.execute(
        select(Hand).where(Hand.id == hand_id)
    )
    hand = result.scalar_one_or_none()

    if not hand:
        raise HTTPException(status_code=404, detail="Hand not found")

    return _hand_to_dict(hand)


# ============================================================
# Search APIs (Enhanced with Full-Text Search)
# ============================================================

@router.get("/search")
async def search_hands(
    q: Optional[str] = Query(None, description="Full-text search query (player names, tags, etc)"),
    player: Optional[str] = Query(None, description="Filter by specific player name"),
    tournament_id: Optional[str] = Query(None, description="Filter by tournament ID"),
    min_pot_bb: Optional[float] = Query(None, description="Minimum pot size in big blinds"),
    max_pot_bb: Optional[float] = Query(None, description="Maximum pot size in big blinds"),
    is_all_in: Optional[bool] = Query(None, description="Filter by all-in hands"),
    is_showdown: Optional[bool] = Query(None, description="Filter by showdown hands"),
    tags: Optional[str] = Query(None, description="Comma-separated tags (e.g., 'bluff,hero_call')"),
    start_date: Optional[date] = Query(None, description="Filter hands after this date (YYYY-MM-DD)"),
    end_date: Optional[date] = Query(None, description="Filter hands before this date (YYYY-MM-DD)"),
    sort_by: str = Query(
        default="relevance",
        description="Sort order: relevance, pot_size, date, highlight_score"
    ),
    limit: int = Query(default=50, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    """
    Search hands with full-text search and advanced filters

    Examples:
    - /ott/search?q=phil+ivey&min_pot_bb=100
    - /ott/search?player=Negreanu&is_all_in=true&sort_by=pot_size
    - /ott/search?tags=bluff,hero_call&start_date=2025-01-01
    - /ott/search?tournament_id=wsop-2025&min_pot_bb=50&max_pot_bb=500
    """
    search_service = SearchService(db)

    # Parse tags from comma-separated string
    tag_list = tags.split(",") if tags else None

    result = await search_service.search_hands(
        query=q,
        player=player,
        tournament_id=tournament_id,
        min_pot_bb=min_pot_bb,
        max_pot_bb=max_pot_bb,
        is_all_in=is_all_in,
        is_showdown=is_showdown,
        tags=tag_list,
        start_date=start_date,
        end_date=end_date,
        sort_by=sort_by,
        limit=limit,
        offset=offset,
    )

    return result


@router.get("/search/suggest")
async def get_search_suggestions(
    q: str = Query(..., min_length=2, description="Partial query for autocomplete"),
    limit: int = Query(default=10, le=20),
    db: AsyncSession = Depends(get_db)
):
    """
    Get autocomplete suggestions for search

    Uses trigram similarity for fuzzy matching on:
    - Player names
    - Tournament names

    Example: /ott/search/suggest?q=phil
    """
    search_service = SearchService(db)
    suggestions = await search_service.get_suggestions(q, limit)
    return {"suggestions": suggestions}


@router.get("/search/players")
async def search_players(
    q: Optional[str] = Query(None, description="Player name or partial name"),
    min_hands: Optional[int] = Query(None, description="Minimum total hands played"),
    country: Optional[str] = Query(None, description="Filter by country"),
    limit: int = Query(default=50, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    """
    Search players with full-text search

    Example: /ott/search/players?q=ivey&min_hands=100
    """
    search_service = SearchService(db)
    result = await search_service.search_players(
        query=q,
        min_hands=min_hands,
        country=country,
        limit=limit,
        offset=offset,
    )
    return result


@router.get("/search/tournaments")
async def search_tournaments(
    q: Optional[str] = Query(None, description="Tournament name or location"),
    year: Optional[int] = Query(None, description="Filter by year"),
    catalog_id: Optional[str] = Query(None, description="Filter by catalog"),
    limit: int = Query(default=50, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    """
    Search tournaments with full-text search

    Example: /ott/search/tournaments?q=wsop&year=2025
    """
    search_service = SearchService(db)
    result = await search_service.search_tournaments(
        query=q,
        year=year,
        catalog_id=catalog_id,
        limit=limit,
        offset=offset,
    )
    return result


@router.get("/search/stats")
async def get_search_stats(db: AsyncSession = Depends(get_db)):
    """
    Get search statistics

    Returns statistics about searchable entities (hands, files, players)
    """
    search_service = SearchService(db)
    stats = await search_service.get_search_stats()
    return stats


# ============================================================
# Highlights APIs
# ============================================================

@router.get("/highlights")
async def get_highlights(
    limit: int = Query(default=20, le=50),
    min_score: float = Query(default=0.8),
    db: AsyncSession = Depends(get_db)
):
    """Get highlighted hands"""
    result = await db.execute(
        select(Hand)
        .where(Hand.highlight_score >= min_score)
        .order_by(desc(Hand.highlight_score))
        .limit(limit)
    )
    hands = result.scalars().all()

    return [_hand_to_dict(h) for h in hands]


# ============================================================
# Player APIs
# ============================================================

@router.get("/players")
async def get_players(
    limit: int = Query(default=50, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    """Get players list"""
    result = await db.execute(
        select(Player)
        .order_by(desc(Player.total_hands))
        .limit(limit)
        .offset(offset)
    )
    players = result.scalars().all()

    return [_player_to_dict(p) for p in players]


@router.get("/players/{player_name}/hands")
async def get_player_hands(
    player_name: str,
    limit: int = Query(default=50, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    """Get hands for a player"""
    result = await db.execute(
        select(Hand)
        .where(Hand.players.any(player_name))
        .order_by(desc(Hand.created_at))
        .limit(limit)
        .offset(offset)
    )
    hands = result.scalars().all()

    return [_hand_to_dict(h) for h in hands]


@router.get("/players/{player_name}/stats")
async def get_player_stats(player_name: str, db: AsyncSession = Depends(get_db)):
    """Get player statistics"""
    result = await db.execute(
        select(Player).where(Player.name == player_name)
    )
    player = result.scalar_one_or_none()

    if not player:
        raise HTTPException(status_code=404, detail="Player not found")

    # Get recent hands
    hands_result = await db.execute(
        select(Hand)
        .where(Hand.players.any(player_name))
        .order_by(desc(Hand.created_at))
        .limit(10)
    )
    recent_hands = hands_result.scalars().all()

    # Calculate additional stats
    total_hands = player.total_hands or 0
    showdown_rate = (player.total_wins / total_hands * 100) if total_hands > 0 else 0
    all_in_rate = (player.total_all_ins / total_hands * 100) if total_hands > 0 else 0

    return {
        "player": _player_to_dict(player),
        "tournaments_played": 0,  # Would need join through hands
        "biggest_pot_bb": 0,  # Would need aggregation
        "showdown_rate": showdown_rate,
        "all_in_rate": all_in_rate,
        "recent_hands": [_hand_to_dict(h) for h in recent_hands],
    }


# ============================================================
# Helper Functions
# ============================================================

def _subcatalog_to_dict(subcatalog: SubCatalog) -> dict:
    """Convert SubCatalog model to dict"""
    return {
        "id": subcatalog.id,
        "catalog_id": subcatalog.catalog_id,
        "name": subcatalog.name,
        "description": subcatalog.description,
        "display_order": subcatalog.display_order or 0,
        "tournament_count": len(subcatalog.tournaments) if subcatalog.tournaments else subcatalog.tournament_count or 0,
        "file_count": subcatalog.file_count or 0,
        "created_at": subcatalog.created_at.isoformat() if subcatalog.created_at else None,
        "updated_at": subcatalog.updated_at.isoformat() if subcatalog.updated_at else None,
    }


def _file_to_dict(file: File) -> dict:
    """Convert File model to dict"""
    return {
        "id": file.id,
        "event_id": file.event_id,
        "nas_path": file.nas_path,
        "filename": file.filename,
        "size_bytes": file.size_bytes or 0,
        "duration_sec": file.duration_sec or 0,
        "resolution": file.resolution,
        "codec": file.codec,
        "fps": file.fps,
        "bitrate_kbps": file.bitrate_kbps,
        "analysis_status": file.analysis_status or 'pending',
        "analysis_error": file.analysis_error,
        "analyzed_at": file.analyzed_at.isoformat() if file.analyzed_at else None,
        "hands_count": file.hands_count or 0,
        "view_count": file.view_count or 0,
        "last_viewed_at": file.last_viewed_at.isoformat() if file.last_viewed_at else None,
        "created_at": file.created_at.isoformat() if file.created_at else None,
        "updated_at": file.updated_at.isoformat() if file.updated_at else None,
    }


def _hand_to_dict(hand: Hand) -> dict:
    """Convert Hand model to dict"""
    return {
        "id": hand.id,
        "file_id": hand.file_id,
        "phh_hand_id": hand.phh_hand_id,
        "hand_number": hand.hand_number or 0,
        "start_sec": hand.start_sec,
        "end_sec": hand.end_sec,
        "winner": hand.winner,
        "pot_size_bb": hand.pot_size_bb,
        "is_all_in": hand.is_all_in or False,
        "is_showdown": hand.is_showdown or False,
        "players": hand.players or [],
        "cards_shown": hand.cards_shown,
        "board": hand.board,
        "highlight_score": hand.highlight_score or 0.0,
        "tags": hand.tags or [],
        "created_at": hand.created_at.isoformat() if hand.created_at else None,
    }


def _player_to_dict(player: Player) -> dict:
    """Convert Player model to dict"""
    return {
        "name": player.name,
        "display_name": player.display_name,
        "country": player.country,
        "total_hands": player.total_hands or 0,
        "total_wins": player.total_wins or 0,
        "total_all_ins": player.total_all_ins or 0,
        "avg_pot_bb": player.avg_pot_bb or 0.0,
        "first_seen_at": player.first_seen_at.isoformat() if player.first_seen_at else None,
        "last_seen_at": player.last_seen_at.isoformat() if player.last_seen_at else None,
    }
