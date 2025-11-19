"""
빠른 캐시 테스트
"""

import sys
from pathlib import Path

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from backend.api.services.file_cache_service import get_file_cache_service

# 테스트 영상 경로
VIDEO_PATH = "//10.10.100.210/media contents2/02_Members/Aiden.Kim/10_TournamentDB/Archive-MAM_Sample.mp4"

print("=== File Cache Test ===\n")

cache_service = get_file_cache_service()

# 캐시 확인
cached_uri = cache_service.get_cached_uri(VIDEO_PATH)

if cached_uri:
    print(f"[SUCCESS] Cache found!")
    print(f"URI: {cached_uri}")

    cache_info = cache_service.get_cache_info(VIDEO_PATH)
    print(f"\nCache Details:")
    print(f"  - Valid: {cache_info['is_valid']}")
    print(f"  - Remaining: {cache_info['remaining_hours']:.1f} hours")
    print(f"  - Uploaded: {cache_info['uploaded_at']}")
    print(f"  - Expires: {cache_info['expires_at']}")
else:
    print("[FAIL] No cache found")

print("\n=== All Cached Files ===")
cache_service.list_cached_files()
