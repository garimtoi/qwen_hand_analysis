#!/usr/bin/env python3
"""
긴 영상 (10시간+) 분석 CLI 스크립트

Gemini API의 90분 제한을 우회하여 장시간 포커 영상을 분석합니다.

Usage:
    # 기본 사용
    python scripts/analyze_long_video.py gs://bucket/10hour_video.mp4 \\
        --tournament-id WSOP2025 --day 7 --table 1

    # 옵션 지정
    python scripts/analyze_long_video.py /path/to/video.mp4 \\
        --tournament-id WSOP2025 --day 1 --table 1 \\
        --chunk-minutes 30 --overlap-seconds 120 \\
        --save-firestore --save-local

    # 예상 시간/비용 확인만
    python scripts/analyze_long_video.py /path/to/video.mp4 --estimate-only

Requirements:
    - FFmpeg 설치 필요 (winget install ffmpeg)
    - GEMINI_API_KEY 환경 변수 설정
    - GCS 영상의 경우 gsutil 설치 및 인증 필요
"""

import argparse
import asyncio
import sys
import os
from pathlib import Path
from datetime import datetime

# 프로젝트 루트를 Python path에 추가
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from dotenv import load_dotenv
load_dotenv()


def parse_args():
    parser = argparse.ArgumentParser(
        description="10시간+ 포커 영상 분석 (Gemini API)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    # GCS 영상 분석
    python scripts/analyze_long_video.py gs://wsop-archive/final_table.mp4 \\
        --tournament-id WSOP2025 --day 7 --table 1

    # 로컬 영상 분석
    python scripts/analyze_long_video.py ./videos/tournament.mp4 \\
        --tournament-id LOCAL2025 --day 1 --table 1 \\
        --save-local

    # 비용/시간 예측만
    python scripts/analyze_long_video.py ./videos/10hour.mp4 --estimate-only
        """
    )

    parser.add_argument(
        "video_path",
        help="영상 경로 (GCS URI 또는 로컬 파일)"
    )

    parser.add_argument(
        "--tournament-id", "-t",
        required=False,
        default="UNKNOWN",
        help="토너먼트 ID (예: WSOP2025)"
    )

    parser.add_argument(
        "--day", "-d",
        type=int,
        default=1,
        help="대회 일차 (기본: 1)"
    )

    parser.add_argument(
        "--table",
        type=int,
        default=1,
        help="테이블 번호 (기본: 1)"
    )

    parser.add_argument(
        "--chunk-minutes",
        type=int,
        default=30,
        help="청크 길이 (분, 기본: 30)"
    )

    parser.add_argument(
        "--overlap-seconds",
        type=int,
        default=120,
        help="청크 간 오버랩 (초, 기본: 120)"
    )

    parser.add_argument(
        "--small-blind",
        type=int,
        default=50,
        help="스몰 블라인드 (기본: 50)"
    )

    parser.add_argument(
        "--big-blind",
        type=int,
        default=100,
        help="빅 블라인드 (기본: 100)"
    )

    parser.add_argument(
        "--save-firestore",
        action="store_true",
        help="Firestore에 저장"
    )

    parser.add_argument(
        "--save-local",
        action="store_true",
        help="로컬 JSONL 파일로 저장"
    )

    parser.add_argument(
        "--output-dir",
        default="./output",
        help="로컬 출력 디렉토리 (기본: ./output)"
    )

    parser.add_argument(
        "--estimate-only",
        action="store_true",
        help="분석 예상 시간/비용만 출력 (실제 분석 안 함)"
    )

    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="상세 로그 출력"
    )

    return parser.parse_args()


def print_estimate(video_path: str, chunk_minutes: int):
    """분석 예상 시간 및 비용 출력"""
    from backend.api.services.long_video_analyzer import estimate_analysis_time

    try:
        estimate = estimate_analysis_time(video_path, chunk_minutes)
    except RuntimeError as e:
        print(f"[ERROR] 영상 정보를 읽을 수 없습니다: {e}")
        return

    print("\n" + "=" * 60)
    print("📊 분석 예상 정보")
    print("=" * 60)
    print(f"영상 길이:     {estimate['video_duration_hours']}시간 ({estimate['video_duration_seconds']}초)")
    print(f"청크 수:       {estimate['num_chunks']}개 ({estimate['chunk_size_minutes']}분 + {estimate['overlap_seconds']}초 오버랩)")
    print(f"예상 소요시간: ~{estimate['estimated_time_minutes']}분")
    print(f"예상 비용:     ~${estimate['estimated_cost_usd']}")
    print("=" * 60 + "\n")


def progress_callback(current: int, total: int, message: str):
    """진행 상황 콜백"""
    percent = (current / total) * 100
    bar_len = 30
    filled = int(bar_len * current / total)
    bar = "█" * filled + "░" * (bar_len - filled)
    print(f"\r[{bar}] {percent:.0f}% ({current}/{total}) {message}", end="", flush=True)
    if current == total:
        print()  # 완료 시 줄바꿈


async def main():
    args = parse_args()

    # 로깅 설정
    import logging
    level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format='%(asctime)s [%(levelname)s] %(message)s',
        datefmt='%H:%M:%S'
    )

    # 환경 변수 확인
    if not os.getenv("GEMINI_API_KEY"):
        print("[ERROR] GEMINI_API_KEY 환경 변수가 설정되지 않았습니다.")
        print("        .env 파일을 확인하거나 환경 변수를 설정하세요.")
        sys.exit(1)

    # GCS 영상이 아니고 로컬 파일인 경우 존재 확인
    if not args.video_path.startswith("gs://"):
        if not Path(args.video_path).exists():
            print(f"[ERROR] 영상 파일을 찾을 수 없습니다: {args.video_path}")
            sys.exit(1)

    print("\n" + "=" * 60)
    print("🎰 Long Video Analyzer - 10시간+ 포커 영상 분석")
    print("=" * 60)
    print(f"영상: {args.video_path}")
    print(f"토너먼트: {args.tournament_id} Day {args.day} Table {args.table}")
    print(f"청크: {args.chunk_minutes}분 + {args.overlap_seconds}초 오버랩")
    print(f"블라인드: {args.small_blind}/{args.big_blind}")
    print("=" * 60 + "\n")

    # 예상 시간만 출력
    if args.estimate_only:
        if args.video_path.startswith("gs://"):
            print("[WARNING] GCS 영상은 예상 시간 계산을 위해 다운로드가 필요합니다.")
            print("          --estimate-only 없이 실행하면 다운로드 후 계산됩니다.")
        else:
            print_estimate(args.video_path, args.chunk_minutes)
        return

    # 로컬 파일이면 예상 정보 먼저 출력
    if not args.video_path.startswith("gs://"):
        print_estimate(args.video_path, args.chunk_minutes)

    # 분석 실행
    from backend.api.services.long_video_analyzer import analyze_long_video

    start_time = datetime.now()

    try:
        hands = await analyze_long_video(
            video_path=args.video_path,
            tournament_id=args.tournament_id,
            day=args.day,
            table=args.table,
            chunk_minutes=args.chunk_minutes,
            overlap_seconds=args.overlap_seconds,
            progress_callback=progress_callback
        )
    except RuntimeError as e:
        print(f"\n[ERROR] 분석 실패: {e}")
        sys.exit(1)

    elapsed = (datetime.now() - start_time).total_seconds()

    print("\n" + "=" * 60)
    print("✅ 분석 완료!")
    print("=" * 60)
    print(f"검출된 핸드: {len(hands)}개")
    print(f"소요 시간:   {elapsed/60:.1f}분")
    print("=" * 60 + "\n")

    # 결과 저장
    video_id = f"{args.tournament_id}_day{args.day}_table{args.table}"

    # Firestore 저장
    if args.save_firestore:
        print("[*] Firestore에 저장 중...")
        try:
            from backend.storage.firestore_writer import FirestoreWriterPHH

            writer = FirestoreWriterPHH()
            writer.save_video_and_hands(
                video_id=video_id,
                hands=hands,
                gcs_uri=args.video_path if args.video_path.startswith("gs://") else None,
                tournament_id=args.tournament_id,
                day=args.day,
                table=args.table,
                small_blind=args.small_blind,
                big_blind=args.big_blind
            )
            print(f"    └─ Firestore 저장 완료: videos/{video_id}")
        except Exception as e:
            print(f"    └─ Firestore 저장 실패: {e}")

    # 로컬 JSONL 저장
    if args.save_local:
        print("[*] 로컬 JSONL 파일로 저장 중...")
        try:
            from backend.parsers.jsonl_converter import save_hands_to_jsonl

            output_dir = Path(args.output_dir) / video_id
            output_dir.mkdir(parents=True, exist_ok=True)

            save_hands_to_jsonl(hands, str(output_dir))
            print(f"    └─ 저장 완료: {output_dir}/hands.jsonl")
        except Exception as e:
            print(f"    └─ 로컬 저장 실패: {e}")

    # 저장 옵션이 없으면 결과 요약 출력
    if not args.save_firestore and not args.save_local:
        print("[INFO] 저장 옵션이 지정되지 않았습니다.")
        print("       --save-firestore 또는 --save-local 옵션을 사용하세요.")
        print("\n[*] 검출된 핸드 요약:")
        for hand in hands[:5]:
            winner = hand.winner or "Unknown"
            method = hand.win_method or "Unknown"
            print(f"    Hand #{hand.hand_number}: {hand.start_sec:.0f}s ~ {hand.end_sec:.0f}s, Winner: {winner} ({method})")
        if len(hands) > 5:
            print(f"    ... 외 {len(hands) - 5}개 핸드")


if __name__ == "__main__":
    asyncio.run(main())
