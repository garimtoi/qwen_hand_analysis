"""
Context Caching 기능 테스트

1. Context Cache 생성 테스트
2. Context Cache 재사용 테스트
3. Context Cache 메타데이터 검증
4. Refinement에서 Context Cache 재사용 테스트
"""

import os
import sys
import time
from pathlib import Path

# 프로젝트 루트 경로 추가
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from backend.api.services.gemini_service import GeminiService
from backend.api.services.context_cache_service import get_context_cache_service


def test_context_caching():
    """Context Caching 종합 테스트"""

    print("=" * 80)
    print("Context Caching Test")
    print("=" * 80)

    # 샘플 영상 경로
    video_path = "//10.10.100.210/media contents2/02_Members/Aiden.Kim/10_TournamentDB/Archive-MAM_Sample.mp4"

    if not os.path.exists(video_path):
        print(f"[ERROR] Video not found: {video_path}")
        return

    print(f"\n[*] Video: {os.path.basename(video_path)}")
    print(f"[*] Size: {os.path.getsize(video_path) / (1024**3):.2f} GB")

    # Context Cache 서비스 초기화
    cache_service = get_context_cache_service()

    # 기존 캐시 정리 (테스트 전 깨끗한 상태)
    print(f"\n[*] Clearing existing caches...")
    cache_service.clear_all()

    # Gemini 서비스 초기화 (Context Caching 활성화)
    print(f"\n[*] Initializing GeminiService with Context Caching enabled...")
    service = GeminiService(use_cache=True, use_context_cache=True)

    # ========================================
    # TEST 1: 첫 분석 (Context Cache 생성)
    # ========================================
    print(f"\n{'='*80}")
    print("TEST 1: First Analysis (Context Cache Creation)")
    print(f"{'='*80}")

    start_time = time.time()

    try:
        # 1. 영상 업로드
        print(f"\n[1/3] Uploading video...")
        upload_start = time.time()
        video_file = service.upload_video(video_path)
        upload_time = time.time() - upload_start
        print(f"[OK] Upload completed in {upload_time:.2f}s")

        # 2. V2 분석 (Context Cache 생성)
        print(f"\n[2/3] Running V2 analysis (creating Context Cache)...")
        analysis_start = time.time()
        hands, cached_content = service.analyze_video_v2(
            video_file=video_file,
            video_duration_sec=600,  # 10분
            tournament_id="TEST",
            day=1,
            table_no=1
        )
        analysis_time = time.time() - analysis_start
        print(f"[OK] Analysis completed in {analysis_time:.2f}s")
        print(f"[OK] Found {len(hands)} hands")

        # Context Cache 확인
        if cached_content:
            print(f"\n[CONTEXT_CACHE] Cache created successfully!")
            print(f"[CONTEXT_CACHE] Cache name: {cached_content.name}")
            print(f"[CONTEXT_CACHE] Display name: {cached_content.display_name}")
        else:
            print(f"\n[WARNING] Context Cache not created")

        # 3. Refinement (Context Cache 재사용)
        print(f"\n[3/3] Running Refinement (reusing Context Cache)...")
        refinement_start = time.time()
        additional_hands = service.refine_hands(
            video_file=video_file,
            initial_hands=hands,
            video_duration_sec=600,
            expected_hands=10,
            cached_content=cached_content
        )
        refinement_time = time.time() - refinement_start
        print(f"[OK] Refinement completed in {refinement_time:.2f}s")
        print(f"[OK] Found {len(additional_hands)} additional hands")

        total_time = time.time() - start_time
        print(f"\n[OK] TEST 1 Total time: {total_time:.2f}s")
        print(f"[*] Upload: {upload_time:.2f}s")
        print(f"[*] Analysis: {analysis_time:.2f}s")
        print(f"[*] Refinement: {refinement_time:.2f}s")

    except Exception as e:
        print(f"\n[ERROR] TEST 1 failed: {e}")
        import traceback
        traceback.print_exc()
        return

    # ========================================
    # TEST 2: 두 번째 분석 (Context Cache 재사용)
    # ========================================
    print(f"\n{'='*80}")
    print("TEST 2: Second Analysis (Context Cache Reuse)")
    print(f"{'='*80}")

    # 잠시 대기 (API 안정성)
    time.sleep(5)

    start_time = time.time()

    try:
        # 1. 영상 업로드 (File URI Cache 사용)
        print(f"\n[1/3] Uploading video (should use File URI cache)...")
        upload_start = time.time()
        video_file2 = service.upload_video(video_path)
        upload_time2 = time.time() - upload_start
        print(f"[OK] Upload completed in {upload_time2:.2f}s")

        # 2. V2 분석 (Context Cache 재사용)
        print(f"\n[2/3] Running V2 analysis (should reuse Context Cache)...")
        analysis_start = time.time()
        hands2, cached_content2 = service.analyze_video_v2(
            video_file=video_file2,
            video_duration_sec=600,
            tournament_id="TEST",
            day=1,
            table_no=1
        )
        analysis_time2 = time.time() - analysis_start
        print(f"[OK] Analysis completed in {analysis_time2:.2f}s")
        print(f"[OK] Found {len(hands2)} hands")

        # Context Cache 재사용 확인
        if cached_content2:
            print(f"\n[CONTEXT_CACHE] Cache reused successfully!")
            print(f"[CONTEXT_CACHE] Cache name: {cached_content2.name}")
            if cached_content and cached_content2.name == cached_content.name:
                print(f"[OK] Same cache as TEST 1! (name match)")
            else:
                print(f"[WARNING] Different cache name")
        else:
            print(f"\n[WARNING] Context Cache not found")

        # 3. Refinement (Context Cache 재사용)
        print(f"\n[3/3] Running Refinement (reusing Context Cache)...")
        refinement_start = time.time()
        additional_hands2 = service.refine_hands(
            video_file=video_file2,
            initial_hands=hands2,
            video_duration_sec=600,
            expected_hands=10,
            cached_content=cached_content2
        )
        refinement_time2 = time.time() - refinement_start
        print(f"[OK] Refinement completed in {refinement_time2:.2f}s")
        print(f"[OK] Found {len(additional_hands2)} additional hands")

        total_time2 = time.time() - start_time
        print(f"\n[OK] TEST 2 Total time: {total_time2:.2f}s")
        print(f"[*] Upload: {upload_time2:.2f}s")
        print(f"[*] Analysis: {analysis_time2:.2f}s")
        print(f"[*] Refinement: {refinement_time2:.2f}s")

    except Exception as e:
        print(f"\n[ERROR] TEST 2 failed: {e}")
        import traceback
        traceback.print_exc()

    # ========================================
    # TEST 3: Context Cache 메타데이터 검증
    # ========================================
    print(f"\n{'='*80}")
    print("TEST 3: Context Cache Metadata Verification")
    print(f"{'='*80}")

    cache_service.list_caches()

    # ========================================
    # 성능 비교
    # ========================================
    print(f"\n{'='*80}")
    print("Performance Comparison")
    print(f"{'='*80}")

    if 'total_time' in locals() and 'total_time2' in locals():
        print(f"\nTEST 1 (Cache Creation): {total_time:.2f}s")
        print(f"TEST 2 (Cache Reuse):    {total_time2:.2f}s")

        if total_time > 0:
            speedup = (total_time - total_time2) / total_time * 100
            print(f"\nSpeedup: {speedup:.1f}%")

        # 업로드 시간 비교
        if 'upload_time' in locals() and 'upload_time2' in locals():
            print(f"\nUpload time:")
            print(f"  TEST 1: {upload_time:.2f}s")
            print(f"  TEST 2: {upload_time2:.2f}s")
            if upload_time > 0:
                upload_speedup = (upload_time - upload_time2) / upload_time * 100
                print(f"  Speedup: {upload_speedup:.1f}%")

        # 분석 시간 비교
        if 'analysis_time' in locals() and 'analysis_time2' in locals():
            print(f"\nAnalysis time:")
            print(f"  TEST 1: {analysis_time:.2f}s")
            print(f"  TEST 2: {analysis_time2:.2f}s")
            if analysis_time > 0:
                analysis_speedup = (analysis_time - analysis_time2) / analysis_time * 100
                print(f"  Speedup: {analysis_speedup:.1f}%")

    print(f"\n{'='*80}")
    print("Test Complete!")
    print(f"{'='*80}")


if __name__ == "__main__":
    test_context_caching()
