"""
작업 관리 서비스

비동기 작업 상태 관리 (in-memory + Firestore Dual-write)
- In-memory: 빠른 조회 및 기본 저장소
- Firestore: 영구 저장 및 백업 (Phase 1.5 Dual-write pattern)
"""

import uuid
import asyncio
import os
import logging
import threading
from datetime import datetime
from typing import Dict, Optional, List
from backend.api.schemas import JobStatus, ProgressMessage
from backend.models.schemas import Hand

# Configure logging
logger = logging.getLogger(__name__)


class Job:
    """작업 객체"""

    def __init__(
        self,
        job_id: str,
        video_id: str,
        video_path: str,
        tournament_id: Optional[str] = None,
        day: Optional[int] = None,
        table_no: Optional[int] = None,
        small_blind: int = 50,
        big_blind: int = 100,
        ante: int = 0,
        use_refinement: bool = True,
        expected_hands: Optional[int] = None
    ):
        self.job_id = job_id
        self.video_id = video_id
        self.video_path = video_path
        self.tournament_id = tournament_id
        self.day = day
        self.table_no = table_no
        self.small_blind = small_blind
        self.big_blind = big_blind
        self.ante = ante
        self.use_refinement = use_refinement
        self.expected_hands = expected_hands

        self.status: JobStatus = JobStatus.PENDING
        self.progress: float = 0.0
        self.current_step: str = "Initializing..."
        self.hands_detected: Optional[int] = None
        self.error: Optional[str] = None
        self.started_at: Optional[str] = None
        self.completed_at: Optional[str] = None

        # 결과
        self.hands: Optional[List[Hand]] = None

    def to_dict(self) -> Dict:
        """딕셔너리로 변환"""
        return {
            "job_id": self.job_id,
            "video_id": self.video_id,
            "video_path": self.video_path,
            "status": self.status.value,
            "progress": self.progress,
            "current_step": self.current_step,
            "hands_detected": self.hands_detected,
            "error": self.error,
            "started_at": self.started_at,
            "completed_at": self.completed_at
        }


class JobService:
    """작업 관리 서비스 (싱글톤)"""

    def __init__(self):
        self._jobs: Dict[str, Job] = {}
        self._connection_manager = None  # Lazy loading to avoid circular import
        self._firestore = None  # Lazy loading for Firestore service

        # Check if Firestore is enabled via environment variable
        self._firestore_enabled = os.getenv("ENABLE_FIRESTORE", "false").lower() == "true"

        # Check if Firestore priority mode is enabled (requires ENABLE_FIRESTORE=true)
        self._firestore_priority = os.getenv("FIRESTORE_PRIORITY", "false").lower() == "true"

        if self._firestore_enabled:
            if self._firestore_priority:
                logger.info("Firestore integration enabled (Dual-write mode + Firestore-priority reads)")
            else:
                logger.info("Firestore integration enabled (Dual-write mode + in-memory reads)")
        else:
            logger.info("Firestore integration disabled (in-memory only)")
            if self._firestore_priority:
                logger.warning("FIRESTORE_PRIORITY is enabled but ENABLE_FIRESTORE is false. Ignoring FIRESTORE_PRIORITY.")

    def _get_connection_manager(self):
        """ConnectionManager 인스턴스 가져오기 (lazy loading)"""
        if self._connection_manager is None:
            from backend.api.websockets.connection_manager import get_connection_manager
            self._connection_manager = get_connection_manager()
        return self._connection_manager

    def _get_firestore_service(self):
        """FirestoreService 인스턴스 가져오기 (lazy loading)"""
        if self._firestore is None:
            try:
                from backend.api.services.firestore_service import get_firestore_service
                self._firestore = get_firestore_service()

                # Verify Firestore is actually enabled
                if not self._firestore.is_enabled():
                    logger.warning("Firestore service initialized but not enabled (missing credentials)")
                    self._firestore_enabled = False

            except Exception as e:
                logger.error(f"Failed to initialize Firestore service: {e}")
                self._firestore_enabled = False

        return self._firestore

    async def _broadcast_progress(self, job_id: str, message_type: str = "progress"):
        """
        WebSocket으로 진행 상황 브로드캐스트

        Args:
            job_id: 작업 ID
            message_type: 메시지 타입 (progress/completed/error)
        """
        job = self.get_job(job_id)
        if not job:
            return

        manager = self._get_connection_manager()

        message = ProgressMessage(
            type=message_type,
            job_id=job_id,
            status=job.status,
            progress=job.progress,
            message=job.current_step,
            hands_detected=job.hands_detected,
            error=job.error
        )

        await manager.send_message(message.model_dump(), job_id)

    def create_job(
        self,
        video_path: str,
        tournament_id: Optional[str] = None,
        day: Optional[int] = None,
        table_no: Optional[int] = None,
        small_blind: int = 50,
        big_blind: int = 100,
        ante: int = 0,
        use_refinement: bool = True,
        expected_hands: Optional[int] = None
    ) -> Job:
        """
        새 작업 생성 (Dual-write: in-memory + Firestore)

        Args:
            video_path: 영상 파일 경로
            tournament_id: 토너먼트 ID
            day: Day 번호
            table_no: 테이블 번호
            small_blind: Small blind 값
            big_blind: Big blind 값
            ante: Ante 값
            use_refinement: Refinement 사용 여부
            expected_hands: 예상 핸드 수

        Returns:
            Job 객체
        """
        job_id = f"job_{uuid.uuid4().hex[:8]}"
        video_id = f"video_{uuid.uuid4().hex[:8]}"

        # Create in-memory job (primary storage)
        job = Job(
            job_id=job_id,
            video_id=video_id,
            video_path=video_path,
            tournament_id=tournament_id,
            day=day,
            table_no=table_no,
            small_blind=small_blind,
            big_blind=big_blind,
            ante=ante,
            use_refinement=use_refinement,
            expected_hands=expected_hands
        )

        self._jobs[job_id] = job

        # Dual-write to Firestore if enabled
        if self._firestore_enabled:
            try:
                firestore = self._get_firestore_service()

                # Get file metadata
                import os
                file_size = os.path.getsize(video_path) if os.path.exists(video_path) else 0
                filename = os.path.basename(video_path)

                # Create video document in Firestore
                success = firestore.create_video(
                    video_id=video_id,
                    filename=filename,
                    file_path=video_path,
                    file_size=file_size,
                    duration_sec=0.0,  # Will be updated later
                    tournament_id=tournament_id,
                    day=day,
                    table_no=table_no
                )

                if success:
                    logger.info(f"Dual-write success: Job {job_id} created in Firestore")
                else:
                    logger.warning(f"Dual-write partial failure: Job {job_id} created in-memory only")

            except Exception as e:
                logger.error(f"Dual-write failed for job {job_id}: {e}")
                logger.info(f"Continuing with in-memory job only")
                # Continue execution - in-memory job is primary

        return job

    def _firestore_to_job(self, firestore_video: Dict, job_id: str) -> Job:
        """
        Convert Firestore video document to Job object

        Args:
            firestore_video: Firestore video document
            job_id: Job ID (derived from context)

        Returns:
            Job object
        """
        # Extract data from Firestore document
        video_id = firestore_video.get("video_id", "")
        video_path = firestore_video.get("upload_path", "")

        # Tournament metadata
        tournament = firestore_video.get("tournament", {})
        tournament_id = tournament.get("id") if tournament else None
        day = tournament.get("day") if tournament else None
        table_no = tournament.get("table_no") if tournament else None

        # Processing status
        processing = firestore_video.get("processing", {})
        status_str = processing.get("status", "PENDING")
        progress = processing.get("progress", 0.0)
        current_step = processing.get("current_step", "Initializing...")
        hands_count = processing.get("hands_count")
        error_message = processing.get("error_message")

        # Map Firestore status to JobStatus enum
        status_mapping = {
            "UPLOADED": JobStatus.PENDING,
            "ANALYZING": JobStatus.ANALYZING,
            "COMPLETED": JobStatus.COMPLETED,
            "FAILED": JobStatus.FAILED,
        }
        status = status_mapping.get(status_str, JobStatus.PENDING)

        # Create Job object
        job = Job(
            job_id=job_id,
            video_id=video_id,
            video_path=video_path,
            tournament_id=tournament_id,
            day=day,
            table_no=table_no,
            use_refinement=True,  # Default value
            expected_hands=None   # Not stored in Firestore currently
        )

        # Set status and progress
        job.status = status
        job.progress = progress
        job.current_step = current_step
        job.hands_detected = hands_count
        job.error = error_message

        # Timestamps
        created_at = firestore_video.get("created_at")
        if created_at:
            job.started_at = created_at.isoformat() + "Z" if hasattr(created_at, 'isoformat') else str(created_at)

        completed_at = processing.get("completed_at")
        if completed_at:
            job.completed_at = completed_at.isoformat() + "Z" if hasattr(completed_at, 'isoformat') else str(completed_at)

        return job

    def _verify_consistency(self, firestore_job: Job, memory_job: Job):
        """
        Verify consistency between Firestore and in-memory job data

        Logs warnings for mismatches but does not fail the operation.

        Args:
            firestore_job: Job object from Firestore
            memory_job: Job object from in-memory storage
        """
        issues = []

        # Check status consistency
        if firestore_job.status != memory_job.status:
            issues.append(f"Status mismatch: Firestore={firestore_job.status.value} vs In-memory={memory_job.status.value}")

        # Check progress consistency (allow 0.1% tolerance for floating point precision)
        progress_diff = abs(firestore_job.progress - memory_job.progress)
        if progress_diff > 0.1:
            issues.append(f"Progress mismatch: Firestore={firestore_job.progress:.2f}% vs In-memory={memory_job.progress:.2f}%")

        # Check hands detected consistency
        if firestore_job.hands_detected != memory_job.hands_detected:
            issues.append(f"Hands detected mismatch: Firestore={firestore_job.hands_detected} vs In-memory={memory_job.hands_detected}")

        # Check error message consistency
        if firestore_job.error != memory_job.error:
            issues.append(f"Error message mismatch: Firestore={firestore_job.error} vs In-memory={memory_job.error}")

        # Log all issues as a single warning
        if issues:
            logger.warning(
                f"[CONSISTENCY] job_id={firestore_job.job_id} video_id={firestore_job.video_id}: "
                f"{len(issues)} inconsistencies found: {' | '.join(issues)}"
            )

    def _job_to_firestore(self, job: Job) -> Dict:
        """
        Convert Job object to Firestore video document format

        Args:
            job: Job object

        Returns:
            Dictionary in Firestore video document format
        """
        # Map JobStatus enum to Firestore status strings
        status_mapping = {
            JobStatus.PENDING: "UPLOADED",
            JobStatus.UPLOADING: "UPLOADED",
            JobStatus.ANALYZING: "ANALYZING",
            JobStatus.REFINING: "ANALYZING",
            JobStatus.COMPLETED: "COMPLETED",
            JobStatus.FAILED: "FAILED",
        }

        return {
            "video_id": job.video_id,
            "upload_path": job.video_path,
            "tournament": {
                "id": job.tournament_id or "unknown",
                "day": job.day,
                "table_no": job.table_no
            } if job.tournament_id else None,
            "processing": {
                "status": status_mapping.get(job.status, "UPLOADED"),
                "progress": job.progress,
                "current_step": job.current_step,
                "hands_count": job.hands_detected,
                "error_message": job.error
            }
        }

    def get_job(self, job_id: str) -> Optional[Job]:
        """
        작업 조회 (Firestore-priority mode supported)

        Read modes:
        1. ENABLE_FIRESTORE=false → In-memory only
        2. ENABLE_FIRESTORE=true, FIRESTORE_PRIORITY=false → Dual-write, read in-memory
        3. ENABLE_FIRESTORE=true, FIRESTORE_PRIORITY=true → Dual-write, read Firestore first

        Args:
            job_id: 작업 ID

        Returns:
            Job 객체 또는 None
        """
        # Mode 3: Firestore-priority read
        if self._firestore_enabled and self._firestore_priority:
            try:
                firestore = self._get_firestore_service()

                # Try to get video_id from in-memory job first (for reverse lookup)
                memory_job = self._jobs.get(job_id)
                if memory_job:
                    video_id = memory_job.video_id
                else:
                    # If not in memory, try to extract video_id from job_id
                    # This is a fallback - in practice, jobs should be in memory during processing
                    # Format: job_xxxxx maps to video_xxxxx (not guaranteed)
                    logger.warning(f"Job {job_id} not found in memory, cannot retrieve from Firestore (video_id unknown)")
                    return None

                # Get video document from Firestore
                firestore_video = firestore.get_video(video_id)

                if firestore_video:
                    # Convert Firestore data to Job object
                    job = self._firestore_to_job(firestore_video, job_id)

                    # Verify consistency with in-memory (log warnings only)
                    if memory_job:
                        self._verify_consistency(job, memory_job)

                    logger.debug(f"Job {job_id} retrieved from Firestore (priority mode)")
                    return job
                else:
                    logger.warning(f"Job {job_id} not found in Firestore, falling back to in-memory")

            except Exception as e:
                logger.warning(f"Firestore read failed for job {job_id}, falling back to in-memory: {e}")

        # Mode 1 & 2: In-memory read (default fallback)
        job = self._jobs.get(job_id)
        if job:
            logger.debug(f"Job {job_id} retrieved from in-memory storage")
        return job

    def update_progress(
        self,
        job_id: str,
        message: str,
        progress: float,
        hands_detected: Optional[int] = None
    ):
        """
        작업 진행 상황 업데이트 (Dual-write: in-memory + Firestore)

        Args:
            job_id: 작업 ID
            message: 진행 상황 메시지
            progress: 진행률 (0-100)
            hands_detected: 감지된 핸드 수
        """
        job = self.get_job(job_id)
        if job:
            # Update in-memory job (primary)
            job.current_step = message
            job.progress = progress
            if hands_detected is not None:
                job.hands_detected = hands_detected

            # Dual-write to Firestore if enabled
            if self._firestore_enabled:
                try:
                    firestore = self._get_firestore_service()
                    firestore.update_job_progress(
                        job_id=job_id,
                        video_id=job.video_id,
                        status=job.status,
                        progress=progress,
                        message=message,
                        hands_detected=hands_detected
                    )
                except Exception as e:
                    logger.error(f"Failed to update Firestore progress for job {job_id}: {e}")
                    # Continue execution - in-memory is primary

            # WebSocket 브로드캐스트
            try:
                asyncio.create_task(self._broadcast_progress(job_id, "progress"))
            except RuntimeError:
                # Event loop가 없으면 무시 (동기 환경)
                pass

    def start_job(self, job_id: str):
        """작업 시작 (Dual-write: in-memory + Firestore)"""
        job = self.get_job(job_id)
        if job:
            # Update in-memory job (primary)
            job.status = JobStatus.ANALYZING
            job.started_at = datetime.utcnow().isoformat() + "Z"

            # Dual-write to Firestore if enabled
            if self._firestore_enabled:
                try:
                    firestore = self._get_firestore_service()
                    firestore.update_video_status(
                        video_id=job.video_id,
                        status="ANALYZING",
                        progress=0.0,
                        message="Analysis started"
                    )
                except Exception as e:
                    logger.error(f"Failed to update Firestore status for job {job_id}: {e}")
                    # Continue execution - in-memory is primary

    def complete_job(self, job_id: str, hands: List[Hand]):
        """작업 완료 (Dual-write: in-memory + Firestore)"""
        job = self.get_job(job_id)
        if job:
            # Update in-memory job (primary)
            job.status = JobStatus.COMPLETED
            job.progress = 100.0
            job.current_step = "Completed"
            job.hands = hands
            job.hands_detected = len(hands)
            job.completed_at = datetime.utcnow().isoformat() + "Z"

            # Dual-write to Firestore if enabled
            if self._firestore_enabled:
                try:
                    firestore = self._get_firestore_service()

                    # Update video status
                    firestore.update_video_status(
                        video_id=job.video_id,
                        status="COMPLETED",
                        progress=100.0,
                        message="Analysis completed",
                        hands_count=len(hands)
                    )

                    # Save all hands in batch
                    if hands:
                        firestore.batch_save_hands(
                            video_id=job.video_id,
                            hands=hands
                        )
                        logger.info(f"Saved {len(hands)} hands to Firestore for job {job_id}")

                except Exception as e:
                    logger.error(f"Failed to save hands to Firestore for job {job_id}: {e}")
                    # Continue execution - in-memory is primary

            # WebSocket 브로드캐스트
            try:
                asyncio.create_task(self._broadcast_progress(job_id, "completed"))
            except RuntimeError:
                pass

    def fail_job(self, job_id: str, error: str):
        """작업 실패 (Dual-write: in-memory + Firestore)"""
        job = self.get_job(job_id)
        if job:
            # Update in-memory job (primary)
            job.status = JobStatus.FAILED
            job.error = error
            job.completed_at = datetime.utcnow().isoformat() + "Z"

            # Dual-write to Firestore if enabled
            if self._firestore_enabled:
                try:
                    firestore = self._get_firestore_service()
                    firestore.update_video_status(
                        video_id=job.video_id,
                        status="FAILED",
                        progress=job.progress,
                        message=job.current_step,
                        error=error
                    )
                except Exception as e:
                    logger.error(f"Failed to update Firestore error status for job {job_id}: {e}")
                    # Continue execution - in-memory is primary

            # WebSocket 브로드캐스트
            try:
                asyncio.create_task(self._broadcast_progress(job_id, "error"))
            except RuntimeError:
                pass

    def get_all_jobs(self) -> List[Job]:
        """모든 작업 조회"""
        return list(self._jobs.values())


# 싱글톤 인스턴스 (thread-safe)
_job_service: Optional[JobService] = None
_job_service_lock = threading.Lock()  # Module-level lock for thread-safe singleton


def get_job_service() -> JobService:
    """
    작업 관리 서비스 싱글톤 인스턴스 반환 (thread-safe)

    Thread-safety: Uses double-checked locking pattern to ensure
    only one instance is created even under concurrent access.

    Returns:
        JobService singleton instance
    """
    global _job_service

    # First check (without lock) - fast path for existing instance
    if _job_service is None:
        # Acquire lock for initialization
        with _job_service_lock:
            # Second check (with lock) - prevent race condition
            if _job_service is None:
                _job_service = JobService()

    return _job_service
