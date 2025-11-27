#!/usr/bin/env python3
"""
10시간 GCS 영상 전체 분석 스크립트 (로그 파일 출력 포함)

Usage:
    python scripts/run_analysis_with_log.py

실시간 로그 확인 (별도 터미널):
    Get-Content -Path "analysis_log.txt" -Wait -Tail 50
"""

import asyncio
import sys
import logging
from pathlib import Path
from datetime import datetime

# 프로젝트 루트 추가
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
load_dotenv()

# 로그 파일 경로
LOG_FILE = Path(__file__).parent.parent / "analysis_log.txt"

# 로깅 설정 - 콘솔 + 파일 동시 출력
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    datefmt='%H:%M:%S',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(LOG_FILE, mode='w', encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)

from backend.api.services.long_video_analyzer import LongVideoAnalyzer


async def analyze_full_video():
    """10시간 GCS 영상 전체 분석"""

    analyzer = LongVideoAnalyzer(
        chunk_minutes=30,
        overlap_seconds=120,
        chunk_delay_seconds=5,  # Rate Limit 방지
        max_retries=3
    )
    gcs_uri = "gs://wsop-archive-raw/WSOP 2025 Main Event Day 1B & $100K PLO Final Table.mp4"

    logger.info("=" * 70)
    logger.info("Full 10-Hour GCS Video Analysis")
    logger.info("=" * 70)
    logger.info(f"Video: {gcs_uri}")
    logger.info(f"Chunk: {analyzer.chunk_duration // 60}min + {analyzer.overlap}s overlap")
    logger.info(f"Log file: {LOG_FILE}")
    logger.info("=" * 70)

    def progress_callback(current, total, message):
        percent = (current / total) * 100
        logger.info(f"[{current}/{total}] {percent:.0f}% - {message}")

    try:
        start = datetime.now()
        hands = await analyzer.analyze(
            video_path=gcs_uri,
            tournament_id="WSOP2025",
            day=1,
            table=1,
            progress_callback=progress_callback
        )
        elapsed = (datetime.now() - start).total_seconds()

        logger.info("")
        logger.info("=" * 70)
        logger.info("Analysis Complete!")
        logger.info("=" * 70)
        logger.info(f"Total LIVE hands: {len(hands)}")
        logger.info(f"Elapsed time: {elapsed/60:.1f} minutes")
        logger.info("")

        # 핸드 요약
        for h in hands:
            winner = h.winner or "Unknown"
            method = h.win_method or ""
            start_min = int(h.start_sec // 60)
            start_sec = int(h.start_sec % 60)
            end_min = int(h.end_sec // 60)
            end_sec = int(h.end_sec % 60)
            logger.info(f"  Hand {h.hand_number:3d}: {start_min:02d}:{start_sec:02d} - {end_min:02d}:{end_sec:02d} | Winner: {winner} ({method})")

        logger.info("")
        logger.info("=" * 70)

        return hands

    except Exception as e:
        logger.error(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
        return []


if __name__ == "__main__":
    print(f"\n[INFO] Log file: {LOG_FILE}")
    print(f"[INFO] Monitor with: Get-Content -Path \"{LOG_FILE}\" -Wait -Tail 50\n")
    asyncio.run(analyze_full_video())
