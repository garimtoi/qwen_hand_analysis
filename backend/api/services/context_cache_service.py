"""
Gemini Context Cache 관리 서비스

영상 + 프롬프트를 Gemini 서버에 캐싱하여
이후 요청에서 75% 비용 절감
"""

import os
import json
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import google.generativeai as genai


class ContextCacheService:
    """
    Gemini Context Cache 관리 서비스

    캐시 구조:
    {
        "cache_name": {
            "cache_name": "cachedContents/abc123",
            "model": "gemini-1.5-flash",
            "video_file_name": "files/xyz789",
            "display_name": "poker_video_xyz789",
            "created_at": "2025-01-18T12:00:00Z",
            "expires_at": "2025-01-18T13:00:00Z",
            "ttl_hours": 1.0
        }
    }
    """

    def __init__(self, cache_file: str = "context_cache.json"):
        """
        초기화

        Args:
            cache_file: 로컬 캐시 메타데이터 파일
        """
        self.cache_file = cache_file
        self.cache_metadata = self._load_cache()

    def _load_cache(self) -> Dict:
        """캐시 메타데이터 로드"""
        if os.path.exists(self.cache_file):
            try:
                with open(self.cache_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"[WARNING] Failed to load context cache metadata: {e}")
                return {}
        return {}

    def _save_cache(self):
        """캐시 메타데이터 저장"""
        try:
            with open(self.cache_file, 'w', encoding='utf-8') as f:
                json.dump(self.cache_metadata, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"[ERROR] Failed to save context cache metadata: {e}")

    def create_cache(
        self,
        video_file: Any,
        system_instruction: str,
        model: str = "gemini-1.5-flash",
        ttl_hours: float = 1.0,
        display_name: Optional[str] = None
    ) -> Any:
        """
        Context Cache 생성

        Args:
            video_file: 업로드된 영상 파일 객체
            system_instruction: 시스템 프롬프트
            model: 모델 이름
            ttl_hours: 캐시 유효 시간 (시간)
            display_name: 표시 이름

        Returns:
            CachedContent 객체
        """
        if display_name is None:
            display_name = f"poker_video_{video_file.name}"

        print(f"[CONTEXT_CACHE] Creating cache: {display_name}")
        print(f"[CONTEXT_CACHE] TTL: {ttl_hours} hours")

        # Gemini Context Cache 생성
        cache = genai.caching.CachedContent.create(
            model=model,
            display_name=display_name,
            system_instruction=system_instruction,
            contents=[video_file],
            ttl=timedelta(hours=ttl_hours)
        )

        # 메타데이터 저장
        expires_at = datetime.utcnow() + timedelta(hours=ttl_hours)

        self.cache_metadata[cache.name] = {
            'cache_name': cache.name,
            'model': model,
            'video_file_name': video_file.name,
            'display_name': display_name,
            'created_at': datetime.utcnow().isoformat() + 'Z',
            'expires_at': expires_at.isoformat() + 'Z',
            'ttl_hours': ttl_hours
        }

        self._save_cache()

        print(f"[CONTEXT_CACHE] Cache created: {cache.name}")
        print(f"[CONTEXT_CACHE] Expires at: {expires_at.isoformat()}")

        return cache

    def get_cache(self, cache_name: str) -> Optional[Any]:
        """
        캐시 조회

        Args:
            cache_name: 캐시 이름

        Returns:
            CachedContent 객체 (없으면 None)
        """
        if cache_name not in self.cache_metadata:
            return None

        metadata = self.cache_metadata[cache_name]

        # 만료 확인
        expires_at = datetime.fromisoformat(metadata['expires_at'].replace('Z', '+00:00'))
        now = datetime.now(expires_at.tzinfo)

        if now >= expires_at:
            print(f"[CONTEXT_CACHE] Cache expired: {cache_name}")
            del self.cache_metadata[cache_name]
            self._save_cache()
            return None

        # Gemini에서 캐시 가져오기
        try:
            cache = genai.caching.CachedContent.get(cache_name)
            print(f"[CONTEXT_CACHE] Cache found: {cache_name}")
            return cache
        except Exception as e:
            print(f"[WARNING] Failed to get cache from Gemini: {e}")
            # 메타데이터에서 제거
            if cache_name in self.cache_metadata:
                del self.cache_metadata[cache_name]
                self._save_cache()
            return None

    def find_cache_by_video(self, video_file_name: str) -> Optional[Any]:
        """
        영상 파일로 캐시 검색

        Args:
            video_file_name: 영상 파일 이름 (files/xyz789)

        Returns:
            CachedContent 객체 (없으면 None)
        """
        for cache_name, metadata in self.cache_metadata.items():
            if metadata['video_file_name'] == video_file_name:
                return self.get_cache(cache_name)

        return None

    def delete_cache(self, cache_name: str):
        """
        캐시 삭제

        Args:
            cache_name: 캐시 이름
        """
        try:
            cache = genai.caching.CachedContent.get(cache_name)
            cache.delete()
            print(f"[CONTEXT_CACHE] Cache deleted: {cache_name}")
        except Exception as e:
            print(f"[WARNING] Failed to delete cache from Gemini: {e}")

        # 메타데이터에서 제거
        if cache_name in self.cache_metadata:
            del self.cache_metadata[cache_name]
            self._save_cache()

    def clear_expired(self):
        """만료된 캐시 제거"""
        expired_keys = []

        for cache_name, metadata in self.cache_metadata.items():
            expires_at = datetime.fromisoformat(metadata['expires_at'].replace('Z', '+00:00'))
            now = datetime.now(expires_at.tzinfo)

            if now >= expires_at:
                expired_keys.append(cache_name)

        for key in expired_keys:
            self.delete_cache(key)

        if expired_keys:
            print(f"[CONTEXT_CACHE] Cleared {len(expired_keys)} expired caches")

    def clear_all(self):
        """모든 캐시 제거"""
        cache_names = list(self.cache_metadata.keys())

        for cache_name in cache_names:
            self.delete_cache(cache_name)

        print(f"[CONTEXT_CACHE] Cleared all caches ({len(cache_names)})")

    def list_caches(self):
        """캐시 목록 출력"""
        if not self.cache_metadata:
            print("[CONTEXT_CACHE] No caches")
            return

        print(f"\n[CONTEXT_CACHE] Active caches: {len(self.cache_metadata)}")
        print("=" * 80)

        for cache_name, metadata in self.cache_metadata.items():
            expires_at = datetime.fromisoformat(metadata['expires_at'].replace('Z', '+00:00'))
            now = datetime.now(expires_at.tzinfo)
            remaining = expires_at - now

            is_valid = remaining.total_seconds() > 0
            status = "Valid" if is_valid else "Expired"

            print(f"\n{status} - {metadata['display_name']}")
            print(f"  Cache Name: {cache_name}")
            print(f"  Model: {metadata['model']}")
            print(f"  Video: {metadata['video_file_name']}")
            print(f"  Created: {metadata['created_at']}")
            print(f"  Expires: {metadata['expires_at']} ({remaining.total_seconds() / 60:.1f}m remaining)")
            print(f"  TTL: {metadata['ttl_hours']}h")


# 싱글톤 인스턴스
_context_cache_service: Optional[ContextCacheService] = None


def get_context_cache_service(cache_file: str = "context_cache.json") -> ContextCacheService:
    """Context Cache 서비스 싱글톤 인스턴스 반환"""
    global _context_cache_service
    if _context_cache_service is None:
        _context_cache_service = ContextCacheService(cache_file)
    return _context_cache_service
