"""
영상 분석 완료 추적 서비스

분석 완료된 영상을 JSON 파일로 추적하고 관리
"""

import json
import os
from datetime import datetime
from typing import List, Dict, Optional
from pathlib import Path


class CompletionTracker:
    """영상 분석 완료 상태 추적"""

    def __init__(self, db_file: str = "completed_videos.json"):
        """
        초기화

        Args:
            db_file: 완료 상태 저장 파일 경로
        """
        self.db_file = Path(db_file)
        self._ensure_db_exists()

    def _ensure_db_exists(self):
        """DB 파일이 없으면 생성"""
        if not self.db_file.exists():
            self._save_db({"videos": {}})

    def _load_db(self) -> Dict:
        """DB 파일 로드"""
        try:
            with open(self.db_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"Warning: Failed to load completion DB: {e}")
            return {"videos": {}}

    def _save_db(self, data: Dict):
        """DB 파일 저장"""
        with open(self.db_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    def mark_completed(
        self,
        gcs_uri: str,
        hands_count: int,
        job_id: Optional[str] = None,
        video_id: Optional[str] = None,
        notes: Optional[str] = None
    ):
        """
        영상을 완료 상태로 마킹

        Args:
            gcs_uri: GCS URI
            hands_count: 검출된 핸드 수
            job_id: 작업 ID
            video_id: 영상 ID
            notes: 추가 노트
        """
        db = self._load_db()

        db["videos"][gcs_uri] = {
            "gcs_uri": gcs_uri,
            "completed_at": datetime.utcnow().isoformat() + "Z",
            "hands_count": hands_count,
            "job_id": job_id,
            "video_id": video_id,
            "notes": notes,
            "status": "completed"
        }

        self._save_db(db)

    def mark_failed(
        self,
        gcs_uri: str,
        error: str,
        job_id: Optional[str] = None
    ):
        """
        영상을 실패 상태로 마킹

        Args:
            gcs_uri: GCS URI
            error: 에러 메시지
            job_id: 작업 ID
        """
        db = self._load_db()

        db["videos"][gcs_uri] = {
            "gcs_uri": gcs_uri,
            "failed_at": datetime.utcnow().isoformat() + "Z",
            "error": error,
            "job_id": job_id,
            "status": "failed"
        }

        self._save_db(db)

    def unmark(self, gcs_uri: str):
        """
        영상 마킹 제거

        Args:
            gcs_uri: GCS URI
        """
        db = self._load_db()

        if gcs_uri in db["videos"]:
            del db["videos"][gcs_uri]
            self._save_db(db)

    def is_completed(self, gcs_uri: str) -> bool:
        """
        영상이 완료 상태인지 확인

        Args:
            gcs_uri: GCS URI

        Returns:
            True if completed, False otherwise
        """
        db = self._load_db()
        video = db["videos"].get(gcs_uri)
        return video is not None and video.get("status") == "completed"

    def is_failed(self, gcs_uri: str) -> bool:
        """
        영상이 실패 상태인지 확인

        Args:
            gcs_uri: GCS URI

        Returns:
            True if failed, False otherwise
        """
        db = self._load_db()
        video = db["videos"].get(gcs_uri)
        return video is not None and video.get("status") == "failed"

    def get_status(self, gcs_uri: str) -> Optional[Dict]:
        """
        영상 상태 조회

        Args:
            gcs_uri: GCS URI

        Returns:
            상태 정보 또는 None
        """
        db = self._load_db()
        return db["videos"].get(gcs_uri)

    def get_all_completed(self) -> List[str]:
        """
        모든 완료된 영상 URI 리스트 반환

        Returns:
            GCS URI 리스트
        """
        db = self._load_db()
        return [
            uri for uri, info in db["videos"].items()
            if info.get("status") == "completed"
        ]

    def get_all_failed(self) -> List[str]:
        """
        모든 실패한 영상 URI 리스트 반환

        Returns:
            GCS URI 리스트
        """
        db = self._load_db()
        return [
            uri for uri, info in db["videos"].items()
            if info.get("status") == "failed"
        ]

    def get_all_statuses(self) -> Dict[str, Dict]:
        """
        모든 영상 상태 반환

        Returns:
            {gcs_uri: status_info} 딕셔너리
        """
        db = self._load_db()
        return db["videos"]

    def get_statistics(self) -> Dict:
        """
        통계 정보 반환

        Returns:
            통계 딕셔너리
        """
        db = self._load_db()
        videos = db["videos"]

        completed = [v for v in videos.values() if v.get("status") == "completed"]
        failed = [v for v in videos.values() if v.get("status") == "failed"]

        total_hands = sum(v.get("hands_count", 0) for v in completed)

        return {
            "total_videos": len(videos),
            "completed_count": len(completed),
            "failed_count": len(failed),
            "total_hands_detected": total_hands,
            "completion_rate": len(completed) / len(videos) * 100 if videos else 0
        }


# 싱글톤 인스턴스
_tracker: Optional[CompletionTracker] = None


def get_completion_tracker() -> CompletionTracker:
    """
    CompletionTracker 싱글톤 인스턴스 반환

    Returns:
        CompletionTracker 인스턴스
    """
    global _tracker
    if _tracker is None:
        _tracker = CompletionTracker()
    return _tracker
