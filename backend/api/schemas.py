"""
API 요청/응답 Pydantic 스키마
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum


# Job Status Enum
class JobStatus(str, Enum):
    """작업 상태"""
    PENDING = "pending"
    UPLOADING = "uploading"
    ANALYZING = "analyzing"
    REFINING = "refining"
    COMPLETED = "completed"
    FAILED = "failed"


# Request schemas
class AnalyzeVideoRequest(BaseModel):
    """영상 분석 요청"""
    video_path: str = Field(..., description="영상 파일 경로 또는 URL")
    tournament_id: Optional[str] = Field(None, description="토너먼트 ID")
    day: Optional[int] = Field(None, description="Day 번호")
    table_no: Optional[int] = Field(None, description="테이블 번호")
    small_blind: int = Field(50, description="Small blind 값")
    big_blind: int = Field(100, description="Big blind 값")
    ante: int = Field(0, description="Ante 값")
    use_refinement: bool = Field(True, description="Iterative Refinement 사용 여부")
    expected_hands: Optional[int] = Field(None, description="예상 핸드 수 (refinement용)")

    class Config:
        json_schema_extra = {
            "example": {
                "video_path": "/path/to/video.mp4",
                "tournament_id": "WSOP2024",
                "day": 7,
                "table_no": 3,
                "small_blind": 50,
                "big_blind": 100,
                "ante": 0,
                "use_refinement": True,
                "expected_hands": 10
            }
        }


# Response schemas
class AnalyzeVideoResponse(BaseModel):
    """영상 분석 응답"""
    job_id: str = Field(..., description="작업 ID")
    status: JobStatus = Field(..., description="작업 상태")
    message: str = Field(..., description="응답 메시지")
    video_id: str = Field(..., description="영상 ID")
    websocket_url: str = Field(..., description="진행 상황 WebSocket URL")

    class Config:
        json_schema_extra = {
            "example": {
                "job_id": "job_123abc",
                "status": "pending",
                "message": "Analysis job created successfully",
                "video_id": "video_001",
                "websocket_url": "ws://localhost:8000/ws/progress/job_123abc"
            }
        }


class JobStatusResponse(BaseModel):
    """작업 상태 응답"""
    job_id: str
    status: JobStatus
    video_id: str
    progress: float = Field(..., ge=0.0, le=100.0, description="진행률 (%)")
    current_step: str = Field(..., description="현재 단계")
    hands_detected: Optional[int] = Field(None, description="감지된 핸드 수")
    error: Optional[str] = Field(None, description="에러 메시지 (실패 시)")
    started_at: Optional[str] = Field(None, description="시작 시각")
    completed_at: Optional[str] = Field(None, description="완료 시각")

    class Config:
        json_schema_extra = {
            "example": {
                "job_id": "job_123abc",
                "status": "analyzing",
                "video_id": "video_001",
                "progress": 50.0,
                "current_step": "Analyzing video with V2 prompt",
                "hands_detected": 3,
                "started_at": "2025-11-18T10:30:00Z"
            }
        }


class HandSummary(BaseModel):
    """핸드 요약 (리스트용)"""
    hand_id: str
    hand_number: int
    start_sec: float
    end_sec: float
    duration_sec: float
    winner: Optional[str]
    pot_size_bb: Optional[float]
    confidence: float
    tags: List[str] = []


class HandsListResponse(BaseModel):
    """핸드 리스트 응답"""
    video_id: str
    total_hands: int
    hands: List[HandSummary]

    class Config:
        json_schema_extra = {
            "example": {
                "video_id": "video_001",
                "total_hands": 4,
                "hands": [
                    {
                        "hand_id": "video_001_h001",
                        "hand_number": 1,
                        "start_sec": 20.0,
                        "end_sec": 56.0,
                        "duration_sec": 36.0,
                        "winner": "Green",
                        "pot_size_bb": 5.5,
                        "confidence": 0.95,
                        "tags": []
                    }
                ]
            }
        }


class GCSVideo(BaseModel):
    """GCS 영상 파일"""
    filename: str = Field(..., description="파일명")
    gcs_uri: str = Field(..., description="GCS URI (gs://bucket/path)")
    size_mb: float = Field(..., description="파일 크기 (MB)")
    updated_at: Optional[str] = Field(None, description="최종 수정 시간")


class GCSVideoListResponse(BaseModel):
    """GCS 영상 목록 응답"""
    bucket: str = Field(..., description="GCS 버킷 이름")
    total_count: int = Field(..., description="총 영상 수")
    videos: List[GCSVideo] = Field(..., description="영상 목록")

    class Config:
        json_schema_extra = {
            "example": {
                "bucket": "wsop-archive-raw",
                "total_count": 2,
                "videos": [
                    {
                        "filename": "Archive-MAM_Sample.mp4",
                        "gcs_uri": "gs://wsop-archive-raw/Archive-MAM_Sample.mp4",
                        "size_mb": 1496.13,
                        "updated_at": "2025-11-19T01:31:08.178000+00:00"
                    }
                ]
            }
        }


class BatchAnalyzeRequest(BaseModel):
    """배치 분석 요청"""
    video_uris: List[str] = Field(..., description="GCS URI 리스트")
    tournament_id: Optional[str] = Field(None, description="토너먼트 ID")
    day: Optional[int] = Field(None, description="Day 번호")
    use_refinement: bool = Field(True, description="Refinement 사용 여부")

    class Config:
        json_schema_extra = {
            "example": {
                "video_uris": [
                    "gs://wsop-archive-raw/Archive-MAM_Sample.mp4",
                    "gs://wsop-archive-raw/Archive-MAM_Sample02.mp4"
                ],
                "tournament_id": "wsop_2024",
                "day": 1,
                "use_refinement": True
            }
        }


class BatchAnalyzeResponse(BaseModel):
    """배치 분석 응답"""
    batch_id: str = Field(..., description="배치 작업 ID")
    total_videos: int = Field(..., description="총 영상 수")
    job_ids: List[str] = Field(..., description="개별 작업 ID 목록")
    message: str = Field(..., description="응답 메시지")

    class Config:
        json_schema_extra = {
            "example": {
                "batch_id": "batch_abc123",
                "total_videos": 2,
                "job_ids": ["job_001", "job_002"],
                "message": "Batch analysis started for 2 videos"
            }
        }


class ErrorResponse(BaseModel):
    """에러 응답"""
    error: str
    detail: Optional[str] = None

    class Config:
        json_schema_extra = {
            "example": {
                "error": "Video not found",
                "detail": "The specified video file does not exist"
            }
        }


# WebSocket message schemas
class ProgressMessage(BaseModel):
    """진행 상황 WebSocket 메시지"""
    type: str = Field(..., description="메시지 타입 (progress/completed/error)")
    job_id: str
    status: JobStatus
    progress: float
    message: str
    hands_detected: Optional[int] = None
    error: Optional[str] = None

    class Config:
        json_schema_extra = {
            "example": {
                "type": "progress",
                "job_id": "job_123abc",
                "status": "analyzing",
                "progress": 50.0,
                "message": "Analyzing video with V2 prompt...",
                "hands_detected": 3
            }
        }
