"""
OTT File Service

Manages video file metadata in PostgreSQL
Integrates with NAS Scanner for directory ingestion
Thread-safe singleton pattern
"""

import os
import threading
from typing import Optional, List, Dict, Any
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_
from sqlalchemy.exc import IntegrityError

from backend.models.ott_models import File, Event, Tournament, Catalog
from backend.api.services.nas_scanner import get_nas_scanner, FileMetadata


class OTTFileService:
    """
    OTT File Service

    CRUD operations for video file metadata
    NAS directory scanning and ingestion
    """

    def __init__(self):
        """Initialize OTT File Service"""
        self.scanner = get_nas_scanner()

    async def scan_nas_directory(
        self,
        session: AsyncSession,
        base_path: str,
        event_id: Optional[str] = None,
        recursive: bool = True,
        max_depth: int = 10
    ) -> int:
        """
        Scan NAS directory and save files to PostgreSQL

        Args:
            session: SQLAlchemy async session
            base_path: Directory path to scan
            event_id: Event ID to associate files with
            recursive: Scan subdirectories
            max_depth: Maximum recursion depth

        Returns:
            Number of files registered (new + updated)
        """
        print(f"[*] Scanning NAS directory: {base_path}")

        # Scan directory
        try:
            file_metadata_list = self.scanner.scan_directory(
                path=base_path,
                recursive=recursive,
                max_depth=max_depth
            )
        except Exception as e:
            print(f"[ERROR] Failed to scan directory: {e}")
            raise

        print(f"[*] Found {len(file_metadata_list)} video files")

        # Save to database
        registered_count = 0
        for metadata in file_metadata_list:
            try:
                file_obj = await self._create_or_update_file(
                    session,
                    metadata,
                    event_id
                )
                if file_obj:
                    registered_count += 1

            except Exception as e:
                print(f"[WARNING] Failed to save file {metadata.filename}: {e}")
                continue

        # Commit transaction
        try:
            await session.commit()
            print(f"[*] Successfully registered {registered_count} files")
        except Exception as e:
            await session.rollback()
            print(f"[ERROR] Failed to commit transaction: {e}")
            raise

        return registered_count

    async def _create_or_update_file(
        self,
        session: AsyncSession,
        metadata: FileMetadata,
        event_id: Optional[str] = None
    ) -> Optional[File]:
        """
        Create or update file record

        Args:
            session: SQLAlchemy async session
            metadata: File metadata from scanner
            event_id: Event ID to associate with

        Returns:
            File object or None
        """
        # Generate file ID from NAS path
        file_id = self._generate_file_id(metadata.nas_path)

        # Check if file exists
        result = await session.execute(
            select(File).where(File.nas_path == metadata.nas_path)
        )
        existing_file = result.scalar_one_or_none()

        if existing_file:
            # Update existing file
            existing_file.filename = metadata.filename
            existing_file.size_bytes = metadata.size_bytes
            existing_file.duration_sec = metadata.duration_sec
            existing_file.resolution = metadata.resolution
            existing_file.codec = metadata.codec
            existing_file.fps = metadata.fps
            existing_file.bitrate_kbps = metadata.bitrate_kbps
            existing_file.updated_at = datetime.utcnow()

            return existing_file

        else:
            # Create new file
            file_obj = File(
                id=file_id,
                event_id=event_id,
                nas_path=metadata.nas_path,
                filename=metadata.filename,
                size_bytes=metadata.size_bytes,
                duration_sec=metadata.duration_sec,
                resolution=metadata.resolution,
                codec=metadata.codec,
                fps=metadata.fps,
                bitrate_kbps=metadata.bitrate_kbps,
                analysis_status='pending'
            )

            session.add(file_obj)
            return file_obj

    def _generate_file_id(self, nas_path: str) -> str:
        r"""
        Generate unique file ID from NAS path

        Example:
            \\GGPWSOP\docker\GGPNAs\ARCHIVE\2025\WSOP\day1\video.mp4
            -> 2025_WSOP_day1_video_mp4

        Args:
            nas_path: NAS file path

        Returns:
            File ID
        """
        # Remove base path and normalize
        path = nas_path.replace('\\', '/').replace('//', '/')

        # Split path and filter empty parts
        parts = [p for p in path.split('/') if p]

        # Take last N parts for ID
        if len(parts) >= 3:
            relevant_parts = parts[-3:]  # Take last 3 parts
        else:
            relevant_parts = parts

        # Join with underscore and remove extension
        file_id = '_'.join(relevant_parts).replace('.', '_')

        # Limit length
        if len(file_id) > 200:
            file_id = file_id[:200]

        return file_id

    async def get_file_by_id(
        self,
        session: AsyncSession,
        file_id: str
    ) -> Optional[File]:
        """
        Get file by ID

        Args:
            session: SQLAlchemy async session
            file_id: File ID

        Returns:
            File object or None
        """
        result = await session.execute(
            select(File).where(File.id == file_id)
        )
        return result.scalar_one_or_none()

    async def get_file_by_path(
        self,
        session: AsyncSession,
        nas_path: str
    ) -> Optional[File]:
        """
        Get file by NAS path

        Args:
            session: SQLAlchemy async session
            nas_path: NAS file path

        Returns:
            File object or None
        """
        result = await session.execute(
            select(File).where(File.nas_path == nas_path)
        )
        return result.scalar_one_or_none()

    async def search_files(
        self,
        session: AsyncSession,
        event_id: Optional[str] = None,
        tournament_id: Optional[str] = None,
        catalog_id: Optional[str] = None,
        status: Optional[str] = None,
        filename_pattern: Optional[str] = None,
        min_duration: Optional[float] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[File]:
        """
        Search files with filters

        Args:
            session: SQLAlchemy async session
            event_id: Filter by event
            tournament_id: Filter by tournament
            catalog_id: Filter by catalog
            status: Filter by analysis status
            filename_pattern: Filter by filename (case-insensitive)
            min_duration: Minimum duration in seconds
            limit: Maximum results
            offset: Result offset

        Returns:
            List of File objects
        """
        query = select(File)

        # Apply filters
        conditions = []

        if event_id:
            conditions.append(File.event_id == event_id)

        if tournament_id:
            # Join with events and tournaments
            query = query.join(Event).join(Tournament)
            conditions.append(Tournament.id == tournament_id)

        if catalog_id:
            # Join with events, tournaments, and catalogs
            query = query.join(Event).join(Tournament).join(Catalog)
            conditions.append(Catalog.id == catalog_id)

        if status:
            conditions.append(File.analysis_status == status)

        if filename_pattern:
            conditions.append(File.filename.ilike(f"%{filename_pattern}%"))

        if min_duration is not None:
            conditions.append(File.duration_sec >= min_duration)

        # Apply all conditions
        if conditions:
            query = query.where(and_(*conditions))

        # Order by created_at desc
        query = query.order_by(File.created_at.desc())

        # Apply pagination
        query = query.limit(limit).offset(offset)

        # Execute query
        result = await session.execute(query)
        return list(result.scalars().all())

    async def update_analysis_status(
        self,
        session: AsyncSession,
        file_id: str,
        status: str,
        error: Optional[str] = None
    ) -> Optional[File]:
        """
        Update file analysis status

        Args:
            session: SQLAlchemy async session
            file_id: File ID
            status: New status (pending, analyzing, completed, failed)
            error: Error message (if failed)

        Returns:
            Updated File object or None
        """
        file_obj = await self.get_file_by_id(session, file_id)

        if not file_obj:
            return None

        file_obj.analysis_status = status

        if status == 'completed':
            file_obj.analyzed_at = datetime.utcnow()
            file_obj.analysis_error = None
        elif status == 'failed':
            file_obj.analysis_error = error

        await session.commit()
        return file_obj

    async def get_file_stats(
        self,
        session: AsyncSession,
        event_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Get file statistics

        Args:
            session: SQLAlchemy async session
            event_id: Filter by event (optional)

        Returns:
            Statistics dictionary
        """
        query = select(
            func.count(File.id).label('total_files'),
            func.sum(File.size_bytes).label('total_size'),
            func.sum(File.duration_sec).label('total_duration'),
            func.count(func.nullif(File.analysis_status == 'completed', False)).label('analyzed_files'),
        )

        if event_id:
            query = query.where(File.event_id == event_id)

        result = await session.execute(query)
        row = result.first()

        return {
            'total_files': row.total_files or 0,
            'total_size_bytes': row.total_size or 0,
            'total_duration_sec': row.total_duration or 0.0,
            'analyzed_files': row.analyzed_files or 0
        }


# =====================================================
# Singleton Pattern
# =====================================================

_service_instance: Optional[OTTFileService] = None
_service_lock = threading.Lock()


def get_ott_file_service() -> OTTFileService:
    """
    Get OTT File Service singleton instance

    Thread-safe double-checked locking

    Returns:
        OTTFileService instance
    """
    global _service_instance

    if _service_instance is None:
        with _service_lock:
            if _service_instance is None:
                _service_instance = OTTFileService()

    return _service_instance


def reset_ott_file_service():
    """Reset singleton (for testing)"""
    global _service_instance
    with _service_lock:
        _service_instance = None
