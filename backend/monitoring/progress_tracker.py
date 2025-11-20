"""
Progress Tracker - 분석 진행 상황 실시간 추적
"""

import json
import time
from datetime import datetime, timezone
from typing import Optional, Dict, List
from pathlib import Path


class ProgressTracker:
    """분석 작업 진행 상황 추적"""

    def __init__(self, job_id: str, storage_dir: str = "progress"):
        """
        초기화

        Args:
            job_id: 작업 ID
            storage_dir: 진행 상황 저장 디렉토리
        """
        self.job_id = job_id
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)

        self.progress_file = self.storage_dir / f"{job_id}.json"

        # 초기 상태
        self.data = {
            "job_id": job_id,
            "gcs_uri": None,
            "status": "pending",  # pending, processing, completed, failed
            "progress": {
                "current_stage": "init",
                "percentage": 0.0,
                "frames_processed": 0,
                "frames_total": 0,
                "hands_detected": 0,
                "elapsed_seconds": 0,
                "eta_seconds": None,
                "api_calls": 0
            },
            "checkpoints": [],
            "errors": [],
            "retry_count": 0,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "start_time": None,
            "end_time": None
        }

        # 기존 진행 상황 로드 (재개 시)
        if self.progress_file.exists():
            try:
                with open(self.progress_file, 'r', encoding='utf-8') as f:
                    self.data = json.load(f)
            except Exception as e:
                print(f"[PROGRESS] Warning: Failed to load existing progress: {e}")

    def start(self, gcs_uri: str, frames_total: int = 0):
        """
        분석 시작

        Args:
            gcs_uri: GCS 영상 URI
            frames_total: 총 프레임 수 (알고 있는 경우)
        """
        self.data["gcs_uri"] = gcs_uri
        self.data["status"] = "processing"
        self.data["progress"]["frames_total"] = frames_total
        self.data["start_time"] = time.time()
        self.save()

    def update(
        self,
        stage: str = None,
        percentage: float = None,
        frames_processed: int = None,
        hands_detected: int = None,
        api_calls: int = None
    ):
        """
        진행 상황 업데이트

        Args:
            stage: 현재 단계 (e.g., "analysis", "parsing", "validation")
            percentage: 진행률 (0-100)
            frames_processed: 처리된 프레임 수
            hands_detected: 감지된 핸드 수
            api_calls: API 호출 수
        """
        if stage is not None:
            self.data["progress"]["current_stage"] = stage

        if percentage is not None:
            self.data["progress"]["percentage"] = round(percentage, 2)

        if frames_processed is not None:
            self.data["progress"]["frames_processed"] = frames_processed

        if hands_detected is not None:
            self.data["progress"]["hands_detected"] = hands_detected

        if api_calls is not None:
            self.data["progress"]["api_calls"] = api_calls

        # 경과 시간 및 ETA 계산
        if self.data["start_time"]:
            elapsed = time.time() - self.data["start_time"]
            self.data["progress"]["elapsed_seconds"] = int(elapsed)

            # ETA 계산 (진행률 기반)
            if percentage and percentage > 0:
                total_time = (elapsed / percentage) * 100
                eta = total_time - elapsed
                self.data["progress"]["eta_seconds"] = int(eta)

        self.data["updated_at"] = datetime.now(timezone.utc).isoformat()
        self.save()

    def add_checkpoint(self, stage: str, percentage: float, metadata: Dict = None):
        """
        Checkpoint 추가

        Args:
            stage: Checkpoint 단계
            percentage: 진행률
            metadata: 추가 메타데이터
        """
        checkpoint = {
            "stage": stage,
            "percentage": percentage,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "metadata": metadata or {}
        }

        self.data["checkpoints"].append(checkpoint)
        self.save()

    def add_error(self, error_msg: str, error_type: str = "unknown"):
        """
        에러 기록

        Args:
            error_msg: 에러 메시지
            error_type: 에러 타입
        """
        error = {
            "type": error_type,
            "message": error_msg,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

        self.data["errors"].append(error)
        self.data["retry_count"] += 1
        self.save()

    def complete(self, hands_count: int):
        """
        분석 완료

        Args:
            hands_count: 최종 핸드 수
        """
        self.data["status"] = "completed"
        self.data["progress"]["percentage"] = 100.0
        self.data["progress"]["hands_detected"] = hands_count
        self.data["end_time"] = time.time()

        if self.data["start_time"]:
            self.data["progress"]["elapsed_seconds"] = int(
                self.data["end_time"] - self.data["start_time"]
            )
            self.data["progress"]["eta_seconds"] = 0

        self.save()

    def fail(self, error_msg: str):
        """
        분석 실패

        Args:
            error_msg: 실패 원인
        """
        self.data["status"] = "failed"
        self.add_error(error_msg, "fatal")
        self.data["end_time"] = time.time()
        self.save()

    def should_checkpoint(self, interval_seconds: int = 300) -> bool:
        """
        Checkpoint 저장 여부 확인 (기본 5분마다)

        Args:
            interval_seconds: Checkpoint 간격 (초)

        Returns:
            True if checkpoint should be saved
        """
        if not self.data["checkpoints"]:
            return True

        last_checkpoint = self.data["checkpoints"][-1]
        last_time = datetime.fromisoformat(last_checkpoint["timestamp"])
        now = datetime.now(timezone.utc)

        return (now - last_time).total_seconds() >= interval_seconds

    def get(self) -> Dict:
        """
        현재 진행 상황 조회

        Returns:
            진행 상황 딕셔너리
        """
        return self.data.copy()

    def save(self):
        """진행 상황을 파일로 저장"""
        try:
            with open(self.progress_file, 'w', encoding='utf-8') as f:
                json.dump(self.data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"[PROGRESS] Error saving progress: {e}")

    def get_summary(self) -> str:
        """
        진행 상황 요약 문자열 (Windows cp949 호환)

        Returns:
            요약 문자열
        """
        p = self.data["progress"]

        # ASCII-safe box drawing for Windows compatibility
        summary = f"""
================================================================
  Analysis Progress - {self.job_id}
================================================================
  Status: {self.data['status'].upper()}
  Stage: {p['current_stage']}
  Progress: {p['percentage']}%
  --------------------------------------------------------------
  Hands detected: {p['hands_detected']}
  Frames processed: {p['frames_processed']} / {p['frames_total']}
  API calls: {p['api_calls']}
  --------------------------------------------------------------
  Elapsed: {p['elapsed_seconds']}s
  ETA: {p['eta_seconds']}s
  Errors: {len(self.data['errors'])}
  Checkpoints: {len(self.data['checkpoints'])}
================================================================
"""
        return summary

    @classmethod
    def load(cls, job_id: str, storage_dir: str = "progress") -> Optional['ProgressTracker']:
        """
        기존 진행 상황 로드

        Args:
            job_id: 작업 ID
            storage_dir: 저장 디렉토리

        Returns:
            ProgressTracker 인스턴스 또는 None
        """
        tracker = cls(job_id, storage_dir)

        if tracker.progress_file.exists():
            return tracker
        else:
            return None
