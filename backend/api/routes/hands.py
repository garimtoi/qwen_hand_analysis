"""
핸드 데이터 조회 API 엔드포인트
"""

from fastapi import APIRouter, HTTPException
from backend.api.schemas import HandsListResponse, HandSummary, ErrorResponse
from backend.api.services.job_service import get_job_service


router = APIRouter()


@router.get(
    "/hands/{video_id}",
    response_model=HandsListResponse,
    responses={
        404: {"model": ErrorResponse}
    },
    summary="핸드 데이터 조회",
    description="영상 ID로 분석된 핸드 데이터를 조회합니다."
)
async def get_hands(video_id: str):
    """
    핸드 데이터 조회

    영상 ID로 분석 완료된 핸드 데이터를 조회합니다.
    """
    job_service = get_job_service()

    # video_id로 작업 찾기
    job = None
    for j in job_service.get_all_jobs():
        if j.video_id == video_id:
            job = j
            break

    if not job:
        raise HTTPException(
            status_code=404,
            detail=f"Video not found: {video_id}"
        )

    if job.hands is None:
        raise HTTPException(
            status_code=400,
            detail=f"Analysis not completed for video: {video_id}"
        )

    # Hand 객체를 HandSummary로 변환
    hand_summaries = [
        HandSummary(
            hand_id=f"{video_id}_h{str(hand.hand_number).zfill(3)}",
            hand_number=hand.hand_number,
            start_sec=hand.start_sec,
            end_sec=hand.end_sec,
            duration_sec=hand.duration_sec,
            winner=hand.winner,
            pot_size_bb=hand.pot_size_bb,
            confidence=hand.confidence,
            tags=hand.tags
        )
        for hand in job.hands
    ]

    return HandsListResponse(
        video_id=video_id,
        total_hands=len(hand_summaries),
        hands=hand_summaries
    )
