"""
Archive-MAM_Sample02.mp4 분석 테스트

새로 구현된 최적화 기능 테스트:
1. File URI Caching
2. Context Caching
3. Resumable Upload
"""

import os
import sys
import time
from pathlib import Path
from dotenv import load_dotenv

# 프로젝트 루트 경로 추가
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# .env 파일 로드
load_dotenv(project_root / ".env")

from backend.api.services.gemini_service import get_gemini_service

def test_sample02_analysis():
    """Sample02 영상 분석 테스트"""

    print("=" * 80)
    print("Archive-MAM_Sample02.mp4 Analysis Test")
    print("=" * 80)

    # 영상 경로
    video_path = "//10.10.100.210/media contents2/02_Members/Aiden.Kim/10_TournamentDB/Archive-MAM_Sample02.mp4"

    # 파일 존재 확인
    if not os.path.exists(video_path):
        print(f"[ERROR] Video not found: {video_path}")
        return

    # 파일 정보
    file_size_gb = os.path.getsize(video_path) / (1024**3)
    print(f"\n[*] Video: {os.path.basename(video_path)}")
    print(f"[*] Size: {file_size_gb:.2f} GB")

    # Gemini 서비스 초기화 (모든 최적화 활성화)
    print(f"\n[*] Initializing GeminiService...")
    print(f"[*] File URI Caching: Enabled")
    print(f"[*] Context Caching: Enabled")
    print(f"[*] Resumable Upload: Enabled")

    service = get_gemini_service()

    # 분석 시작
    print(f"\n{'='*80}")
    print("Starting Analysis...")
    print(f"{'='*80}")

    start_time = time.time()

    try:
        # V2 + Refinement 분석
        hands = service.analyze_with_refinement(
            video_path=video_path,
            video_duration_sec=600,  # 10분 가정
            tournament_id="TEST-SAMPLE02",
            day=1,
            table_no=1,
            use_refinement=True
        )

        total_time = time.time() - start_time

        print(f"\n{'='*80}")
        print("Analysis Complete!")
        print(f"{'='*80}")
        print(f"\n[OK] Total hands detected: {len(hands)}")
        print(f"[OK] Total time: {total_time:.2f} seconds ({total_time/60:.2f} minutes)")

        # 결과 출력
        if hands:
            print(f"\n[*] First 3 hands:")
            for i, hand in enumerate(hands[:3], 1):
                print(f"\n  Hand {i}:")
                print(f"    Hand ID: {hand.hand_id}")
                print(f"    Timestamp: {hand.timestamp_start}")
                if hand.players:
                    print(f"    Players: {len(hand.players)}")

        # 성능 분석
        print(f"\n{'='*80}")
        print("Performance Analysis")
        print(f"{'='*80}")
        print(f"\n[*] File size: {file_size_gb:.2f} GB")
        print(f"[*] Total time: {total_time:.2f}s ({total_time/60:.2f}m)")
        print(f"[*] Processing speed: {file_size_gb / (total_time/60):.2f} GB/min")

        # 캐시 정보 출력
        print(f"\n{'='*80}")
        print("Cache Status")
        print(f"{'='*80}")

        # File URI Cache 확인
        from backend.api.services.file_cache_service import get_file_cache_service
        file_cache = get_file_cache_service()
        cache_info = file_cache.get_cache_info(video_path)

        if cache_info:
            print(f"\n[FILE_CACHE] Cached!")
            print(f"  URI: {cache_info['file_uri'][:50]}...")
            print(f"  Expires: {cache_info['expires_at']}")
            print(f"  Remaining: {cache_info['remaining_hours']:.1f}h")
        else:
            print(f"\n[FILE_CACHE] Not cached")

        # Context Cache 확인
        from backend.api.services.context_cache_service import get_context_cache_service
        context_cache = get_context_cache_service()
        context_cache.list_caches()

        print(f"\n{'='*80}")
        print("Test Complete!")
        print(f"{'='*80}")

        # 다음 테스트 안내
        print(f"\n[TIP] Run this script again within 48 hours to see:")
        print(f"  - File URI Cache: Upload time 0 seconds!")
        print(f"  - Context Cache: Analysis cost 75% reduction!")

    except Exception as e:
        print(f"\n[ERROR] Analysis failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    test_sample02_analysis()
