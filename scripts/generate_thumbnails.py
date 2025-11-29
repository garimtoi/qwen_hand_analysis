#!/usr/bin/env python3
"""
Batch Thumbnail Generator for OTT Platform (Multi-Candidate Version)

Extracts multiple thumbnail candidates from each video at different time points.
Supports Netflix-style hover preview with thumbnail cycling.

Usage:
    python scripts/generate_thumbnails.py --all              # Generate all missing thumbnails
    python scripts/generate_thumbnails.py --file-id 1422     # Generate for specific file
    python scripts/generate_thumbnails.py --catalog mpp      # Generate for catalog
    python scripts/generate_thumbnails.py --force            # Regenerate all (overwrite)
    python scripts/generate_thumbnails.py --dry-run          # Preview without generating
    python scripts/generate_thumbnails.py --count 5          # Number of thumbnails per video

Output Structure:
    output/thumbnails/{file_id}/
        ├── thumb_0.jpg   # 25% of video
        ├── thumb_1.jpg   # 40% of video
        ├── thumb_2.jpg   # 55% of video
        ├── thumb_3.jpg   # 70% of video
        └── thumb_4.jpg   # 90% of video

Requirements:
    - FFmpeg installed (winget install ffmpeg)
    - Database with File records
    - NAS accessible via SMB path
"""

import os
import sys
import shutil
import argparse
import subprocess
import logging
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Tuple

# Optional: OpenCV for boring thumbnail detection
try:
    import cv2
    import numpy as np
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False

# Fix Windows console encoding
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import create_engine, select, update
from sqlalchemy.orm import Session

from backend.models.ott_models import File, Event, Tournament

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

# Thumbnail settings
# Local temp directory for FFmpeg output (FFmpeg can't write directly to UNC paths)
THUMBNAIL_TEMP_DIR = Path("output/thumbnails")
# Final NAS storage path
THUMBNAIL_NAS_DIR = Path(os.getenv("THUMBNAIL_DIR", r"\\10.10.100.122\docker\GGPNAs\thumbnails"))
THUMBNAIL_WIDTH = 1280   # 720p HD
THUMBNAIL_HEIGHT = 720
THUMBNAIL_QUALITY = 85
DEFAULT_THUMBNAIL_COUNT = 5

# Time percentages for thumbnail extraction
# Skip first 25% (intros/setup) and last 10% (outros/credits)
THUMBNAIL_PERCENTAGES = [0.25, 0.40, 0.55, 0.70, 0.90]

# Boring thumbnail detection settings
BORING_THRESHOLD = 0.65  # Top 10 histogram bins占比 > 65% = boring
EDGE_THRESHOLD = 20      # Low edge count = boring (only pure countdown/solid colors, reduced for poker tables)


def copy_thumbnails_to_nas(temp_dir: Path, file_id: str) -> Tuple[int, List[str]]:
    """
    Copy generated thumbnails from local temp directory to NAS.

    Args:
        temp_dir: Local directory with generated thumbnails
        file_id: File ID for thumbnail folder name

    Returns:
        Tuple of (copied_count, messages)
    """
    nas_dir = THUMBNAIL_NAS_DIR / str(file_id)
    messages = []
    copied = 0

    try:
        # Create NAS directory
        nas_dir.mkdir(parents=True, exist_ok=True)

        # Copy each thumbnail
        for thumb_file in temp_dir.glob("thumb_*.jpg"):
            dest = nas_dir / thumb_file.name
            shutil.copy2(thumb_file, dest)
            copied += 1
            messages.append(f"  → NAS: {thumb_file.name} copied")

        if copied > 0:
            messages.append(f"  [NAS] {copied} thumbnails copied to {nas_dir}")

    except Exception as e:
        messages.append(f"  [NAS ERROR] Failed to copy: {str(e)}")

    return copied, messages


def is_boring_thumbnail(image_path: Path, hist_threshold: float = BORING_THRESHOLD, edge_threshold: int = EDGE_THRESHOLD) -> Tuple[bool, str]:
    """
    Detect boring thumbnails (countdown screens, waiting screens, solid colors).

    Uses two methods:
    1. Histogram concentration: Boring images have pixels concentrated in few intensity values
    2. Edge detection: Boring images have few edges (countdown numbers, solid backgrounds)

    Args:
        image_path: Path to thumbnail image
        hist_threshold: Threshold for histogram concentration (default 0.65)
        edge_threshold: Minimum edge pixels percentage (default 50)

    Returns:
        Tuple of (is_boring: bool, reason: str)
    """
    if not CV2_AVAILABLE:
        return False, "cv2 not available"

    if not image_path.exists():
        return False, "file not found"

    try:
        img = cv2.imread(str(image_path))
        if img is None:
            return False, "failed to read image"

        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        # Method 1: Histogram concentration analysis
        hist = cv2.calcHist([gray], [0], None, [256], [0, 256])
        hist = hist.flatten() / hist.sum()
        top_bins = np.sort(hist)[-10:].sum()  # Top 10 intensity bins

        if top_bins > hist_threshold:
            return True, f"histogram concentrated ({top_bins:.2f} > {hist_threshold})"

        # Method 2: Edge detection (Canny)
        edges = cv2.Canny(gray, 100, 200)
        edge_ratio = np.count_nonzero(edges) / edges.size * 100

        if edge_ratio < edge_threshold / 10:  # Very few edges = likely countdown/solid
            return True, f"low edge content ({edge_ratio:.1f}%)"

        return False, "OK"

    except Exception as e:
        return False, f"error: {str(e)}"


def check_ffmpeg() -> bool:
    """Check if FFmpeg is available"""
    try:
        result = subprocess.run(
            ["ffmpeg", "-version"],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            version = result.stdout.split('\n')[0]
            logger.info(f"FFmpeg found: {version}")
            return True
    except FileNotFoundError:
        logger.error("FFmpeg not found. Install with: winget install ffmpeg")
    except subprocess.TimeoutExpired:
        logger.error("FFmpeg check timed out")
    return False


def get_thumbnail_times(duration_sec: float, count: int = DEFAULT_THUMBNAIL_COUNT) -> List[int]:
    """
    Calculate multiple thumbnail extraction times for poker videos.

    Strategy:
    - Extract thumbnails at 25%, 40%, 55%, 70%, 90% of video duration
    - Skip first 25% (intros/setup) and last 10% (outros/credits)
    - Minimum 5 seconds between extraction points

    Args:
        duration_sec: Video duration in seconds
        count: Number of thumbnails to extract (default 5)

    Returns:
        List of thumbnail extraction times in seconds
    """
    if duration_sec is None or duration_sec <= 0:
        return [10]  # Default to 10 seconds if no duration

    # Use predefined percentages or generate evenly spaced ones
    if count == DEFAULT_THUMBNAIL_COUNT:
        percentages = THUMBNAIL_PERCENTAGES
    else:
        # Generate evenly spaced percentages between 25% and 90%
        percentages = [0.25 + (0.65 * i / (count - 1)) for i in range(count)]

    times = []
    for pct in percentages[:count]:
        time_sec = max(5, int(duration_sec * pct))
        times.append(time_sec)

    return times


def get_thumbnail_time(duration_sec: float) -> int:
    """
    Legacy function for single thumbnail extraction.
    Returns the first (10%) thumbnail time.
    """
    times = get_thumbnail_times(duration_sec, 1)
    return times[0]


def generate_thumbnail(
    nas_path: str,
    output_path: Path,
    time_sec: int,
    width: int = THUMBNAIL_WIDTH,
    height: int = THUMBNAIL_HEIGHT,
    quality: int = THUMBNAIL_QUALITY
) -> Tuple[bool, str]:
    """
    Generate thumbnail using FFmpeg.

    Args:
        nas_path: Path to video file on NAS
        output_path: Path to save thumbnail
        time_sec: Time position to extract frame
        width: Thumbnail width
        height: Thumbnail height
        quality: JPEG quality (1-100)

    Returns:
        Tuple of (success, message)
    """
    # Ensure output directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # FFmpeg command with scaling and padding for exact dimensions
    cmd = [
        "ffmpeg",
        "-ss", str(time_sec),           # Seek to timestamp (before -i for speed)
        "-i", nas_path,                  # Input file
        "-vf", f"scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:black",
        "-vframes", "1",                 # Extract 1 frame
        "-q:v", str(max(1, min(31, int((100 - quality) * 31 / 100)))),  # Quality (1=best, 31=worst)
        "-y",                            # Overwrite output
        str(output_path)
    ]

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60  # 60 second timeout
        )

        if result.returncode == 0 and output_path.exists():
            size_kb = output_path.stat().st_size / 1024
            return True, f"Generated ({size_kb:.1f}KB)"
        else:
            error = result.stderr[-200:] if result.stderr else "Unknown error"
            return False, f"FFmpeg error: {error}"

    except subprocess.TimeoutExpired:
        return False, "Timeout (>60s)"
    except Exception as e:
        return False, str(e)


def generate_multi_thumbnails(
    nas_path: str,
    output_dir: Path,
    duration_sec: float,
    file_id: str,
    count: int = DEFAULT_THUMBNAIL_COUNT,
    width: int = THUMBNAIL_WIDTH,
    height: int = THUMBNAIL_HEIGHT,
    quality: int = THUMBNAIL_QUALITY
) -> Tuple[int, int, List[str]]:
    """
    Generate multiple thumbnails for a single video.

    Pipeline:
    1. Generate thumbnails to local temp directory (FFmpeg can't write to UNC)
    2. Filter out boring thumbnails (countdown, waiting screens)
    3. Copy remaining thumbnails to NAS

    Args:
        nas_path: Path to video file on NAS
        output_dir: Local temp directory for FFmpeg output
        duration_sec: Video duration in seconds
        file_id: File ID for NAS folder name
        count: Number of thumbnails to generate
        width: Thumbnail width
        height: Thumbnail height
        quality: JPEG quality (1-100)

    Returns:
        Tuple of (success_count, fail_count, messages)
    """
    # Ensure output directory exists
    output_dir.mkdir(parents=True, exist_ok=True)

    # Get extraction times
    times = get_thumbnail_times(duration_sec, count)

    success_count = 0
    fail_count = 0
    messages = []

    for i, time_sec in enumerate(times):
        output_path = output_dir / f"thumb_{i}.jpg"

        success, message = generate_thumbnail(
            nas_path=nas_path,
            output_path=output_path,
            time_sec=time_sec,
            width=width,
            height=height,
            quality=quality
        )

        if success:
            success_count += 1
            messages.append(f"  thumb_{i}.jpg @ {time_sec}s: OK")
        else:
            fail_count += 1
            messages.append(f"  thumb_{i}.jpg @ {time_sec}s: FAIL - {message}")

    # Post-processing: Filter out boring thumbnails (countdown, waiting screens)
    if CV2_AVAILABLE:
        filtered_count = 0
        for i in range(count):
            thumb_path = output_dir / f"thumb_{i}.jpg"
            if thumb_path.exists():
                is_boring, reason = is_boring_thumbnail(thumb_path)
                if is_boring:
                    thumb_path.unlink()  # Delete boring thumbnail
                    filtered_count += 1
                    messages.append(f"  thumb_{i}.jpg: FILTERED ({reason})")

        if filtered_count > 0:
            messages.append(f"  [FILTER] Removed {filtered_count} boring thumbnail(s)")

    # Step 3: Copy remaining thumbnails to NAS
    copied, copy_msgs = copy_thumbnails_to_nas(output_dir, file_id)
    messages.extend(copy_msgs)

    return success_count, fail_count, messages


def get_files_to_process(
    session: Session,
    file_id: Optional[str] = None,
    catalog_id: Optional[str] = None,
    force: bool = False,
    count: int = DEFAULT_THUMBNAIL_COUNT
) -> List[File]:
    """
    Get list of files to generate thumbnails for.

    Args:
        session: Database session
        file_id: Specific file ID (optional)
        catalog_id: Filter by catalog (optional)
        force: Include files with existing thumbnails
        count: Expected number of thumbnails per file

    Returns:
        List of File objects
    """
    query = select(File)

    if file_id:
        query = query.where(File.id == file_id)
    elif catalog_id:
        query = (
            query
            .join(Event, File.event_id == Event.id)
            .join(Tournament, Event.tournament_id == Tournament.id)
            .where(Tournament.catalog_id == catalog_id)
        )

    result = session.execute(query)
    files = result.scalars().all()

    if not force:
        # Filter out files with complete thumbnail sets
        files_to_process = []
        for f in files:
            thumb_dir = THUMBNAIL_TEMP_DIR / str(f.id)
            # Check if directory exists and has all thumbnails
            if thumb_dir.exists():
                existing = len(list(thumb_dir.glob("thumb_*.jpg")))
                if existing < count:
                    files_to_process.append(f)
            else:
                files_to_process.append(f)
        files = files_to_process

    return files


def main():
    parser = argparse.ArgumentParser(
        description="Generate multi-candidate thumbnails for OTT video files",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    python scripts/generate_thumbnails.py --all
    python scripts/generate_thumbnails.py --file-id 1422
    python scripts/generate_thumbnails.py --catalog mpp --force
    python scripts/generate_thumbnails.py --dry-run
    python scripts/generate_thumbnails.py --all --count 3
        """
    )

    parser.add_argument("--all", action="store_true", help="Process all files with missing thumbnails")
    parser.add_argument("--file-id", type=str, help="Process specific file ID")
    parser.add_argument("--catalog", type=str, help="Process files in specific catalog")
    parser.add_argument("--force", action="store_true", help="Regenerate existing thumbnails")
    parser.add_argument("--dry-run", action="store_true", help="Preview without generating")
    parser.add_argument("--limit", type=int, help="Limit number of files to process")
    parser.add_argument("--count", type=int, default=DEFAULT_THUMBNAIL_COUNT,
                        help=f"Number of thumbnails per video (default: {DEFAULT_THUMBNAIL_COUNT})")

    args = parser.parse_args()

    # Validate arguments
    if not any([args.all, args.file_id, args.catalog]):
        parser.print_help()
        print("\nError: Must specify --all, --file-id, or --catalog")
        sys.exit(1)

    # Check FFmpeg
    if not args.dry_run and not check_ffmpeg():
        sys.exit(1)

    # Ensure thumbnail directories exist
    THUMBNAIL_TEMP_DIR.mkdir(parents=True, exist_ok=True)

    # Connect to database (SQLite fallback for development)
    use_sqlite = os.getenv('USE_SQLITE_FALLBACK', 'true').lower() == 'true'

    if use_sqlite:
        # Use SQLite for development
        sqlite_path = Path(__file__).parent.parent / 'data' / 'pokervod.db'
        sync_url = f"sqlite:///{sqlite_path}"
        logger.info(f"Using SQLite: {sqlite_path}")
    else:
        # Use PostgreSQL
        pg_url = os.getenv(
            'DATABASE_URL',
            'postgresql://pokervod:password@localhost:5432/pokervod'
        )
        sync_url = pg_url.replace('+asyncpg', '').replace('postgresql://', 'postgresql+psycopg2://')
        logger.info(f"Using PostgreSQL: {sync_url.split('@')[-1]}")

    engine = create_engine(sync_url)

    logger.info(f"Temp directory: {THUMBNAIL_TEMP_DIR.absolute()}")
    logger.info(f"NAS directory: {THUMBNAIL_NAS_DIR}")
    logger.info(f"Settings: {THUMBNAIL_WIDTH}x{THUMBNAIL_HEIGHT}, quality={THUMBNAIL_QUALITY}")
    logger.info(f"Thumbnails per video: {args.count}")
    logger.info(f"Boring filter: {'enabled (OpenCV)' if CV2_AVAILABLE else 'disabled (install opencv-python)'}")

    with Session(engine) as session:
        # Get files to process
        files = get_files_to_process(
            session,
            file_id=args.file_id,
            catalog_id=args.catalog,
            force=args.force,
            count=args.count
        )

        if args.limit:
            files = files[:args.limit]

        total = len(files)
        logger.info(f"Found {total} files to process")

        if args.dry_run:
            print(f"\n[DRY RUN] Would generate {args.count} thumbnails each for:")
            for f in files[:20]:  # Show first 20
                times = get_thumbnail_times(f.duration_sec, args.count)
                times_str = ", ".join([f"{t}s" for t in times])
                print(f"  - {f.id}: {f.filename}")
                print(f"    Duration: {f.duration_sec:.0f}s → Thumbnails at: {times_str}")
            if total > 20:
                print(f"  ... and {total - 20} more")
            print(f"\nTotal thumbnails to generate: {total * args.count}")
            sys.exit(0)

        # Process files
        total_success = 0
        total_fail = 0
        files_success = 0
        files_partial = 0
        files_fail = 0

        for i, file in enumerate(files, 1):
            # Skip files with no duration info
            if file.duration_sec is None or file.duration_sec <= 0:
                logger.warning(f"[{i}/{total}] Skipping {file.id}: {file.filename} (no duration info)")
                files_fail += 1
                continue

            output_dir = THUMBNAIL_TEMP_DIR / str(file.id)
            times = get_thumbnail_times(file.duration_sec, args.count)

            logger.info(f"[{i}/{total}] Processing {file.id}: {file.filename}")
            logger.info(f"  NAS path: {file.nas_path}")
            logger.info(f"  Duration: {file.duration_sec:.0f}s")
            logger.info(f"  Extracting {args.count} thumbnails at: {[f'{t}s' for t in times]}")

            success, fail, messages = generate_multi_thumbnails(
                nas_path=file.nas_path,
                output_dir=output_dir,
                duration_sec=file.duration_sec,
                file_id=str(file.id),
                count=args.count
            )

            total_success += success
            total_fail += fail

            for msg in messages:
                if "OK" in msg:
                    logger.info(msg)
                else:
                    logger.error(msg)

            if fail == 0:
                files_success += 1
                logger.info(f"  [OK] All {success} thumbnails generated")
            elif success == 0:
                files_fail += 1
                logger.error(f"  [FAIL] All {fail} thumbnails failed")
            else:
                files_partial += 1
                logger.warning(f"  [PARTIAL] {success} OK, {fail} failed")

        # Summary
        print("\n" + "="*60)
        print(f"Multi-Thumbnail Generation Complete")
        print("="*60)
        print(f"  Files processed:    {total}")
        print(f"    - Complete:       {files_success}")
        print(f"    - Partial:        {files_partial}")
        print(f"    - Failed:         {files_fail}")
        print(f"  Thumbnails:")
        print(f"    - Total expected: {total * args.count}")
        print(f"    - Success:        {total_success}")
        print(f"    - Failed:         {total_fail}")
        print(f"  Temp directory:     {THUMBNAIL_TEMP_DIR.absolute()}")
        print(f"  NAS directory:      {THUMBNAIL_NAS_DIR}")
        print("="*60)


if __name__ == "__main__":
    main()
