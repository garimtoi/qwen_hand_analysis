#!/usr/bin/env python3
"""
NAS Directory Scanner CLI

Scans NAS directory and saves video file metadata to PostgreSQL

Usage:
    python scripts/scan_nas.py --path "\\\\GGPWSOP\\docker\\GGPNAs\\ARCHIVE\\2025\\WSOP"
    python scripts/scan_nas.py --path "/mnt/nas/archive" --event-id "wsop-2025-day1"
    python scripts/scan_nas.py --path "D:\\Videos" --max-depth 3
"""

import os
import sys
import argparse
import asyncio
from datetime import datetime
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from backend.api.services.ott_file_service import get_ott_file_service
from backend.models.ott_models import Base


def parse_args():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(
        description='Scan NAS directory and save video metadata to PostgreSQL'
    )

    parser.add_argument(
        '--path',
        type=str,
        required=True,
        help='Directory path to scan (NAS path or local path)'
    )

    parser.add_argument(
        '--event-id',
        type=str,
        help='Event ID to associate files with (optional)'
    )

    parser.add_argument(
        '--recursive',
        action='store_true',
        default=True,
        help='Scan subdirectories recursively (default: True)'
    )

    parser.add_argument(
        '--max-depth',
        type=int,
        default=10,
        help='Maximum recursion depth (default: 10)'
    )

    parser.add_argument(
        '--db-url',
        type=str,
        default='postgresql+asyncpg://postgres:postgres@localhost:5432/pokervod',
        help='PostgreSQL database URL'
    )

    parser.add_argument(
        '--create-tables',
        action='store_true',
        help='Create database tables if not exist'
    )

    return parser.parse_args()


async def create_tables(engine):
    """Create database tables"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("[*] Database tables created")


async def scan_nas_directory(args):
    """
    Scan NAS directory and save to PostgreSQL

    Args:
        args: Command line arguments
    """
    print("=" * 80)
    print("NAS Directory Scanner")
    print("=" * 80)
    print(f"Path: {args.path}")
    print(f"Event ID: {args.event_id or 'None'}")
    print(f"Recursive: {args.recursive}")
    print(f"Max Depth: {args.max_depth}")
    print(f"Database: {args.db_url.split('@')[1] if '@' in args.db_url else args.db_url}")
    print("=" * 80)
    print()

    # Validate path
    if not os.path.exists(args.path):
        print(f"[ERROR] Directory not found: {args.path}")
        sys.exit(1)

    # Create async engine
    engine = create_async_engine(
        args.db_url,
        echo=False,
        pool_pre_ping=True
    )

    # Create tables if requested
    if args.create_tables:
        await create_tables(engine)

    # Create async session
    async_session = sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False
    )

    # Get OTT File Service
    service = get_ott_file_service()

    # Scan directory
    start_time = datetime.now()

    try:
        async with async_session() as session:
            print(f"[*] Starting scan at {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
            print()

            registered_count = await service.scan_nas_directory(
                session=session,
                base_path=args.path,
                event_id=args.event_id,
                recursive=args.recursive,
                max_depth=args.max_depth
            )

            # Get statistics
            stats = await service.get_file_stats(session, event_id=args.event_id)

            end_time = datetime.now()
            elapsed = (end_time - start_time).total_seconds()

            print()
            print("=" * 80)
            print("Scan Complete")
            print("=" * 80)
            print(f"Files Registered: {registered_count}")
            print(f"Total Files in DB: {stats['total_files']}")
            print(f"Total Size: {format_size(stats['total_size_bytes'])}")
            print(f"Total Duration: {format_duration(stats['total_duration_sec'])}")
            print(f"Analyzed Files: {stats['analyzed_files']}")
            print(f"Elapsed Time: {elapsed:.1f}s")
            print("=" * 80)

    except KeyboardInterrupt:
        print("\n[*] Scan interrupted by user")
        sys.exit(1)

    except Exception as e:
        print(f"\n[ERROR] Scan failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

    finally:
        await engine.dispose()


def format_size(size_bytes: int) -> str:
    """Format file size in human-readable format"""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 ** 2:
        return f"{size_bytes / 1024:.2f} KB"
    elif size_bytes < 1024 ** 3:
        return f"{size_bytes / (1024 ** 2):.2f} MB"
    elif size_bytes < 1024 ** 4:
        return f"{size_bytes / (1024 ** 3):.2f} GB"
    else:
        return f"{size_bytes / (1024 ** 4):.2f} TB"


def format_duration(duration_sec: float) -> str:
    """Format duration in human-readable format"""
    if duration_sec < 60:
        return f"{duration_sec:.1f}s"
    elif duration_sec < 3600:
        minutes = int(duration_sec / 60)
        seconds = int(duration_sec % 60)
        return f"{minutes}m {seconds}s"
    else:
        hours = int(duration_sec / 3600)
        minutes = int((duration_sec % 3600) / 60)
        return f"{hours}h {minutes}m"


def main():
    """Main entry point"""
    args = parse_args()

    # Run async scan
    asyncio.run(scan_nas_directory(args))


if __name__ == '__main__':
    main()
