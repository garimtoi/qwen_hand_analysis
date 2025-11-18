"""
업로드 속도 및 최적화 기능 테스트

빠른 확인용: 업로드 시작 부분만 테스트
"""

import os
import sys
import time
from pathlib import Path
from dotenv import load_dotenv

# 프로젝트 루트
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# .env 로드
load_dotenv(project_root / ".env")

from backend.api.services.gemini_service import GeminiService
from backend.api.services.file_cache_service import get_file_cache_service
from backend.api.services.context_cache_service import get_context_cache_service


def test_cache_status():
    """캐시 상태 확인"""

    print("=" * 80)
    print("Cache Status Check")
    print("=" * 80)

    # 테스트 영상 경로
    sample01 = "//10.10.100.210/media contents2/02_Members/Aiden.Kim/10_TournamentDB/Archive-MAM_Sample.mp4"
    sample02 = "//10.10.100.210/media contents2/02_Members/Aiden.Kim/10_TournamentDB/Archive-MAM_Sample02.mp4"

    # File URI Cache 확인
    print("\n[1/2] File URI Cache Status")
    print("-" * 80)

    file_cache = get_file_cache_service()
    file_cache.list_cached_files()

    # Sample02 캐시 확인
    print(f"\n[*] Checking Sample02 cache...")
    cache_info = file_cache.get_cache_info(sample02)

    if cache_info:
        print(f"[OK] Sample02 is cached!")
        print(f"  Expires: {cache_info['expires_at']}")
        print(f"  Remaining: {cache_info['remaining_hours']:.1f}h")
    else:
        print(f"[*] Sample02 not cached (first upload needed)")

    # Context Cache 확인
    print(f"\n[2/2] Context Cache Status")
    print("-" * 80)

    context_cache = get_context_cache_service()
    context_cache.list_caches()

    print(f"\n{'='*80}")
    print("Test Complete")
    print(f"{'='*80}")


def test_upload_start():
    """업로드 시작 테스트 (취소 가능)"""

    print("\n" + "=" * 80)
    print("Upload Test (Press Ctrl+C to cancel)")
    print("=" * 80)

    video_path = "//10.10.100.210/media contents2/02_Members/Aiden.Kim/10_TournamentDB/Archive-MAM_Sample02.mp4"

    # 파일 정보
    file_size_gb = os.path.getsize(video_path) / (1024**3)
    print(f"\n[*] Video: {os.path.basename(video_path)}")
    print(f"[*] Size: {file_size_gb:.2f} GB")
    print(f"[*] Estimated upload time: 14-16 minutes")

    # 서비스 초기화
    print(f"\n[*] Initializing GeminiService...")
    service = GeminiService()

    print(f"\n[*] Starting upload...")
    print(f"[*] (This will take ~15 minutes for 1.3GB)")
    print(f"[*] Press Ctrl+C to cancel\n")

    try:
        start_time = time.time()
        video_file = service.upload_video(video_path)

        elapsed = time.time() - start_time
        print(f"\n[OK] Upload complete in {elapsed:.2f}s ({elapsed/60:.2f}m)")
        print(f"[OK] Upload speed: {file_size_gb / (elapsed/60):.2f} GB/min")
        print(f"[OK] File URI: {video_file.uri}")
        print(f"[OK] File name: {video_file.name}")

        # 캐시 확인
        file_cache = get_file_cache_service()
        cache_info = file_cache.get_cache_info(video_path)

        if cache_info:
            print(f"\n[CACHE] File URI cached successfully!")
            print(f"[CACHE] Valid for next 48 hours")
            print(f"[CACHE] Next upload will be 0 seconds!")

    except KeyboardInterrupt:
        print(f"\n\n[*] Upload cancelled by user")
    except Exception as e:
        print(f"\n[ERROR] Upload failed: {e}")


if __name__ == "__main__":
    # 1. 캐시 상태 확인
    test_cache_status()

    # 2. 업로드 테스트 (선택)
    print(f"\n{'='*80}")
    response = input("Start upload test? (y/N): ").strip().lower()

    if response == 'y':
        test_upload_start()
    else:
        print("[*] Upload test skipped")
