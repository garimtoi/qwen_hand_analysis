#!/usr/bin/env python3
"""
10시간 GCS 영상 전체 분석 스크립트
"""

import asyncio
import sys
import logging
from pathlib import Path

# 프로젝트 루트 추가
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
load_dotenv()

# 로깅 설정
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    datefmt='%H:%M:%S',
    handlers=[logging.StreamHandler(sys.stdout)]
)

from backend.api.services.long_video_analyzer import LongVideoAnalyzer


async def analyze_full_video():
    """10시간 GCS 영상 전체 분석"""

    analyzer = LongVideoAnalyzer(chunk_minutes=30, overlap_seconds=120)
    gcs_uri = "gs://wsop-archive-raw/WSOP 2025 Main Event Day 1B & $100K PLO Final Table.mp4"

    print("=" * 70)
    print("Full 10-Hour GCS Video Analysis")
    print("=" * 70)
    print(f"Video: {gcs_uri}")
    print(f"Chunk: {analyzer.chunk_duration // 60}min + {analyzer.overlap}s overlap")
    print("=" * 70)

    def progress_callback(current, total, message):
        percent = (current / total) * 100
        print(f"[{current}/{total}] {percent:.0f}% - {message}")

    try:
        hands = await analyzer.analyze(
            video_path=gcs_uri,
            tournament_id="WSOP2025",
            day=1,
            table=1,
            progress_callback=progress_callback
        )

        print("\n" + "=" * 70)
        print("Analysis Complete!")
        print("=" * 70)
        print(f"Total LIVE hands: {len(hands)}")
        print()

        # 핸드 요약
        for h in hands:
            winner = h.winner or "Unknown"
            method = h.win_method or ""
            start_min = int(h.start_sec // 60)
            start_sec = int(h.start_sec % 60)
            end_min = int(h.end_sec // 60)
            end_sec = int(h.end_sec % 60)
            print(f"  Hand {h.hand_number:3d}: {start_min:02d}:{start_sec:02d} - {end_min:02d}:{end_sec:02d} | Winner: {winner} ({method})")

        print("\n" + "=" * 70)

        return hands

    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
        return []


if __name__ == "__main__":
    asyncio.run(analyze_full_video())
