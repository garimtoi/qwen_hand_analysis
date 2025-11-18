"""
파일 캐시 서비스

Gemini API에 업로드된 파일 URI를 캐싱하여 재사용
파일은 48시간 동안 유효
"""

import os
import json
from datetime import datetime, timedelta
from typing import Optional, Dict
from pathlib import Path


class FileCacheService:
    """
    파일 URI 캐시 관리

    캐시 구조:
    {
        "video_path": {
            "file_uri": "https://...",
            "file_name": "abc123",
            "uploaded_at": "2025-01-18T12:00:00Z",
            "expires_at": "2025-01-20T12:00:00Z",
            "file_size": 1573741824,
            "mime_type": "video/mp4"
        }
    }
    """

    def __init__(self, cache_file: str = "file_cache.json"):
        """
        초기화

        Args:
            cache_file: 캐시 파일 경로
        """
        self.cache_file = cache_file
        self.cache = self._load_cache()

    def _load_cache(self) -> Dict:
        """캐시 파일 로드"""
        if os.path.exists(self.cache_file):
            try:
                with open(self.cache_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"[WARNING] Failed to load cache: {e}")
                return {}
        return {}

    def _save_cache(self):
        """캐시 파일 저장"""
        try:
            with open(self.cache_file, 'w', encoding='utf-8') as f:
                json.dump(self.cache, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"[ERROR] Failed to save cache: {e}")

    def _normalize_path(self, video_path: str) -> str:
        """
        경로 정규화 (Windows/Linux 호환)

        Args:
            video_path: 영상 파일 경로

        Returns:
            정규화된 경로
        """
        # Resolve to absolute path
        path = Path(video_path).resolve()
        # Convert to string with forward slashes
        return str(path).replace('\\', '/')

    def get_cached_uri(self, video_path: str) -> Optional[str]:
        """
        캐시된 파일 URI 조회

        Args:
            video_path: 영상 파일 경로

        Returns:
            파일 URI (없으면 None)
        """
        normalized_path = self._normalize_path(video_path)

        if normalized_path not in self.cache:
            return None

        cache_entry = self.cache[normalized_path]

        # 만료 확인
        if not self.is_cache_valid(video_path):
            # 만료된 캐시 제거
            del self.cache[normalized_path]
            self._save_cache()
            return None

        return cache_entry['file_uri']

    def is_cache_valid(self, video_path: str) -> bool:
        """
        캐시 유효성 확인

        Args:
            video_path: 영상 파일 경로

        Returns:
            유효 여부
        """
        normalized_path = self._normalize_path(video_path)

        if normalized_path not in self.cache:
            return False

        cache_entry = self.cache[normalized_path]

        # 만료 시간 확인
        expires_at = datetime.fromisoformat(cache_entry['expires_at'].replace('Z', '+00:00'))
        now = datetime.now(expires_at.tzinfo)

        if now >= expires_at:
            return False

        # 파일 존재 확인
        if not os.path.exists(video_path):
            return False

        # 파일 크기 확인 (변경 감지)
        current_size = os.path.getsize(video_path)
        cached_size = cache_entry.get('file_size')

        if cached_size and current_size != cached_size:
            # 파일이 변경됨
            return False

        return True

    def cache_uri(
        self,
        video_path: str,
        file_uri: str,
        file_name: str,
        expires_at: datetime,
        mime_type: str = "video/mp4"
    ):
        """
        파일 URI 캐싱

        Args:
            video_path: 영상 파일 경로
            file_uri: Gemini 파일 URI
            file_name: Gemini 파일 이름
            expires_at: 만료 시간
            mime_type: MIME 타입
        """
        normalized_path = self._normalize_path(video_path)

        # 파일 크기
        file_size = os.path.getsize(video_path) if os.path.exists(video_path) else None

        self.cache[normalized_path] = {
            'file_uri': file_uri,
            'file_name': file_name,
            'uploaded_at': datetime.utcnow().isoformat() + 'Z',
            'expires_at': expires_at.isoformat(),
            'file_size': file_size,
            'mime_type': mime_type
        }

        self._save_cache()
        print(f"[CACHE] Saved URI for {os.path.basename(video_path)}")
        print(f"[CACHE] Expires at: {expires_at.isoformat()}")

    def get_cache_info(self, video_path: str) -> Optional[Dict]:
        """
        캐시 정보 조회

        Args:
            video_path: 영상 파일 경로

        Returns:
            캐시 정보 딕셔너리
        """
        normalized_path = self._normalize_path(video_path)

        if normalized_path not in self.cache:
            return None

        cache_entry = self.cache[normalized_path]

        # 남은 시간 계산
        expires_at = datetime.fromisoformat(cache_entry['expires_at'].replace('Z', '+00:00'))
        now = datetime.now(expires_at.tzinfo)
        remaining = expires_at - now

        return {
            **cache_entry,
            'is_valid': self.is_cache_valid(video_path),
            'remaining_hours': remaining.total_seconds() / 3600,
            'normalized_path': normalized_path
        }

    def clear_expired(self):
        """만료된 캐시 제거"""
        expired_keys = []

        for video_path in list(self.cache.keys()):
            if not self.is_cache_valid(video_path):
                expired_keys.append(video_path)

        for key in expired_keys:
            del self.cache[key]

        if expired_keys:
            self._save_cache()
            print(f"[CACHE] Cleared {len(expired_keys)} expired entries")

    def clear_all(self):
        """모든 캐시 제거"""
        self.cache = {}
        self._save_cache()
        print("[CACHE] Cleared all cache")

    def list_cached_files(self):
        """캐시된 파일 목록 출력"""
        if not self.cache:
            print("[CACHE] No cached files")
            return

        print(f"\n[CACHE] Cached files: {len(self.cache)}")
        print("=" * 80)

        for video_path, entry in self.cache.items():
            is_valid = self.is_cache_valid(video_path)
            status = "[OK] Valid" if is_valid else "[EXPIRED]"

            expires_at = datetime.fromisoformat(entry['expires_at'].replace('Z', '+00:00'))
            now = datetime.now(expires_at.tzinfo)
            remaining = expires_at - now

            print(f"\n{status} - {os.path.basename(video_path)}")
            print(f"  Path: {video_path}")
            print(f"  URI: {entry['file_uri']}")
            print(f"  Uploaded: {entry['uploaded_at']}")
            print(f"  Expires: {entry['expires_at']} ({remaining.total_seconds() / 3600:.1f}h remaining)")

            if entry.get('file_size'):
                print(f"  Size: {entry['file_size'] / (1024**3):.2f} GB")


# 싱글톤 인스턴스
_file_cache_service: Optional[FileCacheService] = None


def get_file_cache_service(cache_file: str = "file_cache.json") -> FileCacheService:
    """파일 캐시 서비스 싱글톤 인스턴스 반환"""
    global _file_cache_service
    if _file_cache_service is None:
        _file_cache_service = FileCacheService(cache_file)
    return _file_cache_service
