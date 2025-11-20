"""
핸드 데이터 조회 API 엔드포인트
"""

from fastapi import APIRouter, HTTPException
from backend.api.schemas import HandsListResponse, HandSummary, ErrorResponse
from backend.api.services.job_service import get_job_service
from backend.storage.firestore_writer import FirestoreWriter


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


@router.get(
    "/hands/firestore/{video_id}",
    response_model=HandsListResponse,
    responses={
        404: {"model": ErrorResponse}
    },
    summary="Firestore에서 핸드 데이터 조회",
    description="Firestore에서 영상 ID로 분석된 핸드 데이터를 조회합니다."
)
async def get_hands_from_firestore(video_id: str):
    """
    Firestore에서 핸드 데이터 조회

    영상 ID로 Firestore에 저장된 핸드 데이터를 조회합니다.
    """
    try:
        firestore_writer = FirestoreWriter()

        # Firestore에서 핸드 목록 조회
        hands_ref = firestore_writer.db.collection('hands')
        query = hands_ref.where('video_id', '==', video_id).order_by('hand_number')
        hands = query.stream()

        hand_summaries = []
        for hand_doc in hands:
            hand_data = hand_doc.to_dict()
            hand_summaries.append(
                HandSummary(
                    hand_id=hand_doc.id,
                    hand_number=hand_data.get('hand_number', 0),
                    start_sec=hand_data.get('start_sec', 0.0),
                    end_sec=hand_data.get('end_sec', 0.0),
                    duration_sec=hand_data.get('duration_sec', 0.0),
                    winner=hand_data.get('winner'),
                    pot_size_bb=hand_data.get('pot_bb'),
                    confidence=hand_data.get('confidence', 1.0),
                    tags=hand_data.get('tags', [])
                )
            )

        if not hand_summaries:
            raise HTTPException(
                status_code=404,
                detail=f"No hands found for video: {video_id}"
            )

        return HandsListResponse(
            video_id=video_id,
            total_hands=len(hand_summaries),
            hands=hand_summaries
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error querying Firestore: {str(e)}"
        )


@router.get(
    "/hands/detail/{hand_id}",
    summary="Firestore에서 핸드 상세 정보 조회",
    description="특정 핸드의 상세 정보(플레이어, 액션 포함)를 조회합니다."
)
async def get_hand_detail(hand_id: str):
    """
    Firestore에서 핸드 상세 정보 조회 (플레이어 + 액션 서브컬렉션 포함)

    Args:
        hand_id: 핸드 ID

    Returns:
        핸드 상세 정보 (플레이어, 액션 포함)
    """
    try:
        firestore_writer = FirestoreWriter()

        # 1. 핸드 메인 데이터 조회
        hand_ref = firestore_writer.db.collection('hands').document(hand_id)
        hand_doc = hand_ref.get()

        if not hand_doc.exists:
            raise HTTPException(
                status_code=404,
                detail=f"Hand not found: {hand_id}"
            )

        hand_data = hand_doc.to_dict()

        # 2. 플레이어 서브컬렉션 조회
        players_ref = hand_ref.collection('players')
        players_docs = players_ref.stream()

        players = []
        for player_doc in players_docs:
            player_data = player_doc.to_dict()
            players.append({
                'player_id': player_doc.id,
                'player_name': player_data.get('player_name'),
                'seat': player_data.get('seat'),
                'hole_cards': player_data.get('hole_cards', []),
                'stack_before': player_data.get('stack_before'),
                'stack_after': player_data.get('stack_after'),
                'position': player_data.get('position'),
                'vpip': player_data.get('vpip'),
                'won_amount': player_data.get('won_amount', 0)
            })

        # 3. 액션 서브컬렉션 조회
        actions_ref = hand_ref.collection('actions')
        actions_docs = actions_ref.order_by('action_index').stream()

        actions = []
        for action_doc in actions_docs:
            action_data = action_doc.to_dict()
            actions.append({
                'action_id': action_doc.id,
                'action_index': action_data.get('action_index'),
                'street': action_data.get('street'),
                'player_name': action_data.get('player_name'),
                'seat': action_data.get('seat'),
                'action_type': action_data.get('action_type'),
                'amount': action_data.get('amount')
            })

        # 4. 완성된 핸드 데이터 반환
        return {
            'hand_id': hand_id,
            'video_id': hand_data.get('video_id'),
            'hand_number': hand_data.get('hand_number'),
            'start_sec': hand_data.get('start_sec'),
            'end_sec': hand_data.get('end_sec'),
            'duration_sec': hand_data.get('duration_sec'),
            'board_cards': hand_data.get('board_cards', []),
            'pot_bb': hand_data.get('pot_bb'),
            'pot_chips': hand_data.get('pot_chips'),
            'winner': hand_data.get('winner'),
            'win_method': hand_data.get('win_method'),
            'players_count': hand_data.get('players_count'),
            'confidence': hand_data.get('confidence', 1.0),
            'validation_errors_count': hand_data.get('validation_errors_count', 0),
            'validation_warnings_count': hand_data.get('validation_warnings_count', 0),
            'tags': hand_data.get('tags', []),
            'players': players,
            'actions': actions,
            'created_at': hand_data.get('created_at'),
            'updated_at': hand_data.get('updated_at')
        }

    except HTTPException:
        raise
    except Exception as e:
        # Check if it's an index error
        if 'index' in str(e).lower():
            raise HTTPException(
                status_code=500,
                detail=f"Firestore composite index not ready. Please wait a few minutes and try again. Error: {str(e)}"
            )
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch hand detail from Firestore: {str(e)}"
        )
