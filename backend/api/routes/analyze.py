"""
영상 분석 API 엔드포인트
"""

from fastapi import APIRouter, BackgroundTasks, HTTPException, UploadFile, File, Form
from fastapi.responses import JSONResponse
from backend.api.schemas import (
    AnalyzeVideoRequest,
    AnalyzeVideoResponse,
    JobStatusResponse,
    ErrorResponse
)
from backend.api.services.gemini_service import get_gemini_service
from backend.api.services.job_service import get_job_service
from backend.parsers.jsonl_converter import convert_and_save
import os
import shutil
from typing import Optional


router = APIRouter()

# 업로드된 영상을 저장할 디렉토리
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


def run_analysis_task(job_id: str):
    """
    백그라운드에서 실행되는 분석 작업

    Args:
        job_id: 작업 ID
    """
    job_service = get_job_service()
    gemini_service = get_gemini_service()

    job = job_service.get_job(job_id)
    if not job:
        return

    try:
        # 작업 시작
        job_service.start_job(job_id)

        # 진행 상황 콜백
        def progress_callback(message: str, progress: float):
            hands_detected = None
            if "hands detected" in message.lower():
                # Extract number of hands from message
                import re
                match = re.search(r'(\d+)\s+hands', message)
                if match:
                    hands_detected = int(match.group(1))

            job_service.update_progress(
                job_id,
                message,
                progress,
                hands_detected
            )

        # Gemini 분석 (V2 + Refinement)
        hands = gemini_service.analyze_with_refinement(
            video_path=job.video_path,
            video_duration_sec=None,  # TODO: Get from video metadata
            tournament_id=job.tournament_id,
            day=job.day,
            table_no=job.table_no,
            use_refinement=job.use_refinement,
            expected_hands=job.expected_hands,
            progress_callback=progress_callback
        )

        # JSONL 변환 및 저장
        output_dir = os.path.join("output", job.video_id)
        convert_and_save(hands, video_id=job.video_id, output_dir=output_dir)

        # 작업 완료
        job_service.complete_job(job_id, hands)

    except Exception as e:
        # 작업 실패
        job_service.fail_job(job_id, str(e))


@router.post(
    "/analyze",
    response_model=AnalyzeVideoResponse,
    responses={
        400: {"model": ErrorResponse},
        500: {"model": ErrorResponse}
    },
    summary="영상 분석",
    description="포커 토너먼트 영상을 업로드하고 Gemini 2.5 Flash로 분석합니다."
)
async def analyze_video(
    request: AnalyzeVideoRequest,
    background_tasks: BackgroundTasks
):
    """
    영상 분석 시작

    - 영상을 Gemini API에 업로드
    - V2 프롬프트로 분석
    - 필요 시 Iterative Refinement 수행
    - JSONL 형식으로 결과 저장
    """
    # 영상 파일 존재 확인
    if not os.path.exists(request.video_path):
        raise HTTPException(
            status_code=400,
            detail=f"Video file not found: {request.video_path}"
        )

    # 작업 생성
    job_service = get_job_service()
    job = job_service.create_job(
        video_path=request.video_path,
        tournament_id=request.tournament_id,
        day=request.day,
        table_no=request.table_no,
        use_refinement=request.use_refinement,
        expected_hands=request.expected_hands
    )

    # 백그라운드 작업 시작
    background_tasks.add_task(run_analysis_task, job.job_id)

    # 응답 반환
    return AnalyzeVideoResponse(
        job_id=job.job_id,
        status=job.status,
        message="Analysis job created successfully",
        video_id=job.video_id,
        websocket_url=f"ws://localhost:8000/ws/progress/{job.job_id}"
    )


@router.post(
    "/upload",
    response_model=AnalyzeVideoResponse,
    responses={
        400: {"model": ErrorResponse},
        500: {"model": ErrorResponse}
    },
    summary="영상 업로드 및 분석",
    description="영상 파일을 업로드하고 즉시 분석을 시작합니다."
)
async def upload_and_analyze(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(..., description="영상 파일 (mp4, avi, mov 등)"),
    tournament_id: Optional[str] = Form(None, description="토너먼트 ID"),
    day: Optional[int] = Form(None, description="Day 번호"),
    table_no: Optional[int] = Form(None, description="테이블 번호"),
    use_refinement: bool = Form(True, description="Iterative Refinement 사용 여부"),
    expected_hands: Optional[int] = Form(None, description="예상 핸드 수")
):
    """
    영상 업로드 및 분석 시작

    - 영상 파일을 서버에 업로드
    - 자동으로 분석 작업 시작
    - WebSocket을 통해 실시간 진행 상황 확인 가능
    """
    # 파일 형식 확인
    allowed_extensions = [".mp4", ".avi", ".mov", ".mkv", ".flv", ".wmv"]
    file_extension = os.path.splitext(file.filename)[1].lower()

    if file_extension not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {file_extension}. Allowed: {', '.join(allowed_extensions)}"
        )

    # 파일 크기 확인 (예: 5GB 제한)
    MAX_FILE_SIZE = 5 * 1024 * 1024 * 1024  # 5GB
    file.file.seek(0, 2)  # 파일 끝으로 이동
    file_size = file.file.tell()
    file.file.seek(0)  # 처음으로 되돌리기

    if file_size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"File too large: {file_size / (1024**3):.2f}GB. Maximum: 5GB"
        )

    # 고유한 파일 이름 생성
    import uuid
    unique_filename = f"{uuid.uuid4().hex}{file_extension}"
    file_path = os.path.join(UPLOAD_DIR, unique_filename)

    # 파일 저장
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to save file: {str(e)}"
        )

    # 작업 생성
    job_service = get_job_service()
    job = job_service.create_job(
        video_path=file_path,
        tournament_id=tournament_id,
        day=day,
        table_no=table_no,
        use_refinement=use_refinement,
        expected_hands=expected_hands
    )

    # 백그라운드 작업 시작
    background_tasks.add_task(run_analysis_task, job.job_id)

    # 응답 반환
    return AnalyzeVideoResponse(
        job_id=job.job_id,
        status=job.status,
        message=f"File uploaded successfully: {file.filename} ({file_size / (1024**2):.2f}MB)",
        video_id=job.video_id,
        websocket_url=f"ws://localhost:8000/ws/progress/{job.job_id}"
    )


@router.get(
    "/jobs/{job_id}",
    response_model=JobStatusResponse,
    responses={
        404: {"model": ErrorResponse}
    },
    summary="작업 상태 조회",
    description="작업 ID로 분석 작업의 현재 상태를 조회합니다."
)
async def get_job_status(job_id: str):
    """
    작업 상태 조회

    작업의 현재 진행 상황, 감지된 핸드 수, 에러 등을 반환합니다.
    """
    job_service = get_job_service()
    job = job_service.get_job(job_id)

    if not job:
        raise HTTPException(
            status_code=404,
            detail=f"Job not found: {job_id}"
        )

    return JobStatusResponse(
        job_id=job.job_id,
        status=job.status,
        video_id=job.video_id,
        progress=job.progress,
        current_step=job.current_step,
        hands_detected=job.hands_detected,
        error=job.error,
        started_at=job.started_at,
        completed_at=job.completed_at
    )
