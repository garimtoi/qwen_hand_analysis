"""
Context Caching 간단한 테스트

Context Cache 생성 및 조회만 테스트
"""

import os
import sys
from pathlib import Path

# 프로젝트 루트 경로 추가
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from backend.api.services.context_cache_service import get_context_cache_service

def test_context_cache_service():
    """ContextCacheService 기본 기능 테스트"""

    print("=" * 80)
    print("Context Cache Service Test")
    print("=" * 80)

    # 서비스 초기화
    cache_service = get_context_cache_service()

    # 캐시 목록 출력
    print("\n[1/3] Listing existing caches...")
    cache_service.list_caches()

    # 만료된 캐시 정리
    print("\n[2/3] Clearing expired caches...")
    cache_service.clear_expired()

    # 다시 목록 출력
    print("\n[3/3] Listing caches after cleanup...")
    cache_service.list_caches()

    print(f"\n{'='*80}")
    print("Test Complete!")
    print(f"{'='*80}")


if __name__ == "__main__":
    test_context_cache_service()
