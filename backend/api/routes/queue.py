"""
Queue API 엔드포인트 (PRD-0002, Task 2.1)

GCS 영상 분석 큐 관리 API
"""

from fastapi import APIRouter, HTTPException, status
from typing import List, Optional
from pydantic import BaseModel

from backend.api.services.analysis_queue import get_analysis_queue


router = APIRouter(prefix="/api/queue", tags=["queue"])


# ===== Request/Response Schemas =====

class ScanResponse(BaseModel):
    """미분석 영상 스캔 응답"""
    unanalyzed_count: int
    unanalyzed_videos: List[str]
    message: str


class BatchAnalysisRequest(BaseModel):
    """배치 분석 요청"""
    gcs_uris: List[str]
    tournament_id: Optional[str] = None
    priority: int = 0


class BatchAnalysisResponse(BaseModel):
    """배치 분석 응답"""
    batch_id: str
    total_videos: int
    message: str


class QueueStatusResponse(BaseModel):
    """큐 상태 응답"""
    pending: int
    processing: int
    completed: int
    failed: int
    total: int


class RetryResponse(BaseModel):
    """재시도 응답"""
    success: bool
    video_id: str
    message: str


class QueueStatsResponse(BaseModel):
    """큐 통계 응답 (대시보드용)"""
    total_videos: int
    completed_videos: int
    pending_videos: int
    failed_videos: int
    completion_rate: float
    retry_stats: dict


# ===== API Endpoints =====

@router.get("/scan", response_model=ScanResponse)
async def scan_unanalyzed_videos(prefix: str = ""):
    """
    GCS 버킷 스캔 → 미분석 영상 탐지

    Args:
        prefix: GCS 접두사 필터 (예: "wsop_2024/")

    Returns:
        ScanResponse: 미분석 영상 목록
    """
    try:
        queue = get_analysis_queue()
        unanalyzed = await queue.scan_unanalyzed_videos(prefix=prefix)

        return ScanResponse(
            unanalyzed_count=len(unanalyzed),
            unanalyzed_videos=unanalyzed,
            message=f"Found {len(unanalyzed)} unanalyzed videos"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to scan videos: {str(e)}"
        )


@router.post("/batch", response_model=BatchAnalysisResponse)
async def queue_batch_analysis(request: BatchAnalysisRequest):
    """
    배치 분석 작업 생성

    Args:
        request: BatchAnalysisRequest

    Returns:
        BatchAnalysisResponse: batch_id 포함
    """
    if not request.gcs_uris:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="gcs_uris cannot be empty"
        )

    try:
        queue = get_analysis_queue()
        batch_id = await queue.queue_batch_analysis(
            gcs_uris=request.gcs_uris,
            tournament_id=request.tournament_id,
            priority=request.priority
        )

        return BatchAnalysisResponse(
            batch_id=batch_id,
            total_videos=len(request.gcs_uris),
            message=f"Batch analysis created: {batch_id}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create batch: {str(e)}"
        )


@router.get("/status", response_model=QueueStatusResponse)
async def get_queue_status():
    """
    큐 상태 조회 (pending/processing/completed/failed 카운트)

    Returns:
        QueueStatusResponse: 상태별 카운트
    """
    try:
        queue = get_analysis_queue()
        status_counts = await queue.get_queue_status()

        return QueueStatusResponse(**status_counts)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get queue status: {str(e)}"
        )


@router.post("/retry/{video_id}", response_model=RetryResponse)
async def retry_failed_video(video_id: str):
    """
    실패한 영상 재시도 (status를 pending으로 변경)

    Args:
        video_id: 영상 ID

    Returns:
        RetryResponse: 재시도 성공 여부
    """
    try:
        queue = get_analysis_queue()
        success = await queue.retry_failed_video(video_id)

        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot retry video: {video_id} (not failed or max retries exceeded)"
            )

        return RetryResponse(
            success=True,
            video_id=video_id,
            message=f"Video {video_id} reset to pending for retry"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retry video: {str(e)}"
        )


@router.get("/stats", response_model=QueueStatsResponse)
async def get_queue_stats():
    """
    큐 통계 조회 (대시보드용)

    Returns:
        QueueStatsResponse: 완료율, 재시도 통계 포함
    """
    try:
        queue = get_analysis_queue()
        status_counts = await queue.get_queue_status()

        # 완료율 계산
        total = status_counts['total']
        completed = status_counts['completed']
        completion_rate = (completed / total * 100) if total > 0 else 0.0

        return QueueStatsResponse(
            total_videos=total,
            completed_videos=completed,
            pending_videos=status_counts['pending'],
            failed_videos=status_counts['failed'],
            completion_rate=round(completion_rate, 2),
            retry_stats={}  # RetryHandler 통합 시 추가 예정
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get queue stats: {str(e)}"
        )
