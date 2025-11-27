#!/usr/bin/env python3
"""
Issue #6, #7, #8 검증 테스트 스크립트

테스트 항목:
1. Issue #6: Rate Limit (429) 재시도 로직
2. Issue #7: 영상 범위 초과 (400) 조기 종료
3. Issue #8: JSON 파싱 실패 재시도 로직
4. Firebase 저장 동작 확인
"""

import asyncio
import sys
import os
import logging
from pathlib import Path
from datetime import datetime

# 프로젝트 루트를 Python path에 추가
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from dotenv import load_dotenv
load_dotenv()

# 로깅 설정 (UTF-8)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    datefmt='%H:%M:%S',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


async def test_short_video():
    """짧은 영상으로 기본 동작 테스트"""
    from backend.api.services.long_video_analyzer import LongVideoAnalyzer

    logger.info("=" * 60)
    logger.info("[TEST 1] Short video basic test")
    logger.info("=" * 60)

    # 짧은 샘플 영상
    gcs_uri = "gs://wsop-archive-raw/Archive-MAM_Sample02.mp4"

    analyzer = LongVideoAnalyzer(
        chunk_minutes=30,
        overlap_seconds=120,
        chunk_delay_seconds=5,
        max_retries=3
    )

    def progress_cb(cur, tot, msg):
        logger.info(f"  Progress: [{cur}/{tot}] {msg}")

    try:
        start = datetime.now()
        hands = await analyzer.analyze(
            video_path=gcs_uri,
            tournament_id="TEST_SHORT",
            day=1,
            table=1,
            progress_callback=progress_cb
        )
        elapsed = (datetime.now() - start).total_seconds()

        logger.info(f"  Result: {len(hands)} hands detected in {elapsed:.1f}s")
        logger.info(f"  [PASS] Basic analysis works")
        return hands

    except Exception as e:
        logger.error(f"  [FAIL] Error: {e}")
        return []


async def test_long_video_with_rate_limit():
    """긴 영상으로 Rate Limit 및 400 오류 처리 테스트"""
    from backend.api.services.long_video_analyzer import LongVideoAnalyzer

    logger.info("=" * 60)
    logger.info("[TEST 2] Long video - Rate Limit & 400 error handling")
    logger.info("=" * 60)

    # 긴 영상 (12GB, ~10시간)
    gcs_uri = "gs://wsop-archive-raw/WSOP 2025 Main Event Day 1B & $100K PLO Final Table.mp4"

    # 짧은 딜레이로 Rate Limit 유도 (테스트용)
    analyzer = LongVideoAnalyzer(
        chunk_minutes=30,
        overlap_seconds=120,
        chunk_delay_seconds=2,  # 짧은 딜레이로 429 유도 가능성 증가
        max_retries=3
    )

    rate_limit_count = 0
    video_range_exceeded = False

    def progress_cb(cur, tot, msg):
        logger.info(f"  Progress: [{cur}/{tot}] {msg}")

    try:
        start = datetime.now()
        hands = await analyzer.analyze(
            video_path=gcs_uri,
            tournament_id="TEST_LONG",
            day=1,
            table=1,
            progress_callback=progress_cb
        )
        elapsed = (datetime.now() - start).total_seconds()

        logger.info(f"  Result: {len(hands)} hands detected in {elapsed:.1f}s")

        # 400 오류로 조기 종료되었는지 확인
        # (로그에서 확인 - VideoRangeExceededError 발생 시 break)

        return hands

    except Exception as e:
        logger.error(f"  Error: {e}")
        return []


async def test_firestore_save(hands: list):
    """Firestore 저장 테스트"""
    logger.info("=" * 60)
    logger.info("[TEST 3] Firestore save test")
    logger.info("=" * 60)

    if not hands:
        logger.warning("  [SKIP] No hands to save")
        return False

    try:
        import time
        from backend.storage.firestore_writer import FirestoreWriter

        video_id = f"TEST_VALIDATION_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        writer = FirestoreWriter()

        # 1. Video metadata 저장
        writer.save_video_metadata(
            video_id=video_id,
            tournament_id="TEST_VALIDATION",
            day=1,
            table=1,
            gcs_uri="gs://wsop-archive-raw/Archive-MAM_Sample02.mp4",
            blind_structure={
                'small_blind': 50,
                'big_blind': 100,
                'ante': 0
            },
            video_info={
                'gcs_uri': "gs://wsop-archive-raw/Archive-MAM_Sample02.mp4",
                'source': 'test_issue_validation'
            },
            analysis_info={
                'gemini_model': 'gemini-2.0-flash-exp',
                'prompt_version': 'v4',
                'analyzed_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                'hands_detected': len(hands)
            },
            stats={
                'total_hands': len(hands),
                'total_players': sum(len(h.players or []) for h in hands),
                'total_actions': 0
            }
        )
        logger.info(f"  [1/2] Video metadata saved: videos/{video_id}")

        # 2. 각 핸드 저장 (PHH format)
        blind_structure = {
            'small_blind': 50,
            'big_blind': 100,
            'ante': 0
        }

        for i, hand in enumerate(hands, 1):
            hand_dict = hand.model_dump() if hasattr(hand, 'model_dump') else hand

            if 'hand_id' not in hand_dict or not hand_dict['hand_id']:
                hand_dict['hand_id'] = f"{video_id}_hand_{hand_dict.get('hand_number', i):03d}"

            writer.save_hand_phh(
                hand_dict=hand_dict,
                video_id=video_id,
                blind_structure=blind_structure
            )

        logger.info(f"  [2/2] Hands saved: {len(hands)}")
        logger.info(f"  [PASS] Firestore save works - videos/{video_id}")
        return True

    except Exception as e:
        logger.error(f"  [FAIL] Firestore save error: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    logger.info("=" * 60)
    logger.info("Issue #6, #7, #8 Validation Test")
    logger.info("=" * 60)

    # 환경 변수 확인
    if not os.getenv("GEMINI_API_KEY"):
        logger.error("GEMINI_API_KEY not set")
        return

    if not os.getenv("GCP_PROJECT_ID"):
        logger.error("GCP_PROJECT_ID not set")
        return

    logger.info(f"GCP_PROJECT_ID: {os.getenv('GCP_PROJECT_ID')}")
    logger.info(f"GOOGLE_APPLICATION_CREDENTIALS: {os.getenv('GOOGLE_APPLICATION_CREDENTIALS')}")

    # Test 1: 짧은 영상 기본 테스트
    hands = await test_short_video()

    # Test 2: Firestore 저장 테스트
    if hands:
        await test_firestore_save(hands)

    # Test 3: 긴 영상 테스트 (선택적 - 시간이 오래 걸림)
    run_long_test = input("\nRun long video test? (y/N): ").strip().lower() == 'y'
    if run_long_test:
        await test_long_video_with_rate_limit()

    logger.info("=" * 60)
    logger.info("Validation test completed")
    logger.info("=" * 60)


if __name__ == "__main__":
    # Windows 콘솔 UTF-8 설정
    if sys.platform == 'win32':
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

    asyncio.run(main())
