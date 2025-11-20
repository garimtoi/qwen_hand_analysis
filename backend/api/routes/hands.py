"""
핸드 데이터 조회 API 엔드포인트
"""

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import PlainTextResponse
from backend.api.schemas import HandsListResponse, HandSummary, ErrorResponse
from backend.api.services.job_service import get_job_service
from backend.storage.firestore_writer import FirestoreWriter, FirestoreWriterPHH
from typing import Optional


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
    Firestore에서 핸드 데이터 조회 (PHH v3.0)

    영상 ID로 Firestore에 저장된 PHH 포맷 핸드 데이터를 조회합니다.
    """
    try:
        firestore_writer = FirestoreWriter()

        # PHH 포맷 핸드 목록 조회
        hands = firestore_writer.query_hands_by_video(video_id)

        if not hands:
            raise HTTPException(
                status_code=404,
                detail=f"No hands found for video: {video_id}"
            )

        hand_summaries = []
        for hand_data in hands:
            # PHH 포맷에서 요약 정보 추출
            hand_summaries.append(
                HandSummary(
                    hand_id=hand_data.get('hand_id'),
                    hand_number=hand_data.get('hand', 0),
                    start_sec=hand_data.get('_start_sec', 0.0),
                    end_sec=hand_data.get('_end_sec', 0.0),
                    duration_sec=hand_data.get('_duration_sec', 0.0),
                    winner=hand_data.get('_winner'),
                    pot_size_bb=None,  # PHH doesn't store pot_bb directly
                    confidence=hand_data.get('_confidence', 1.0),
                    tags=hand_data.get('_tags', [])
                )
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
    summary="Firestore에서 핸드 상세 정보 조회 (PHH v3.0)",
    description="특정 핸드의 상세 정보(PHH 표준 포맷)를 조회합니다."
)
async def get_hand_detail(hand_id: str):
    """
    Firestore에서 핸드 상세 정보 조회 (PHH v3.0 flat structure)

    Args:
        hand_id: 핸드 ID

    Returns:
        핸드 상세 정보 (PHH 포맷)
    """
    try:
        firestore_writer = FirestoreWriter()

        # PHH 포맷 핸드 조회
        phh_hand = firestore_writer.get_hand_phh(hand_id)

        if not phh_hand:
            raise HTTPException(
                status_code=404,
                detail=f"Hand not found: {hand_id}"
            )

        # PHH 포맷을 API 응답 형식으로 변환 (backward compatibility)
        # Extract player info from PHH format
        players = []
        player_names = phh_hand.get('players', [])
        starting_stacks = phh_hand.get('starting_stacks', [])
        finishing_stacks = phh_hand.get('finishing_stacks', [])
        seats = phh_hand.get('seats', [])

        for i, player_name in enumerate(player_names):
            players.append({
                'player_name': player_name,
                'seat': seats[i] if i < len(seats) else i + 1,
                'stack_before': starting_stacks[i] if i < len(starting_stacks) else 0,
                'stack_after': finishing_stacks[i] if i < len(finishing_stacks) else 0,
            })

        # Extract actions (PHH notation strings)
        phh_actions = phh_hand.get('actions', [])

        # Parse PHH actions for display (simplified - just return notation)
        actions = [{'notation': action} for action in phh_actions]

        # Return combined data
        return {
            'hand_id': hand_id,
            'video_id': phh_hand.get('_video_id'),
            'hand_number': phh_hand.get('hand'),
            'start_sec': phh_hand.get('_start_sec'),
            'end_sec': phh_hand.get('_end_sec'),
            'duration_sec': phh_hand.get('_duration_sec'),
            'board_cards': phh_hand.get('_board_cards', []),
            'winner': phh_hand.get('_winner'),
            'win_method': phh_hand.get('_win_method'),
            'players_count': len(player_names),
            'confidence': phh_hand.get('_confidence', 1.0),
            'validation_errors_count': phh_hand.get('_validation_errors_count', 0),
            'validation_warnings_count': phh_hand.get('_validation_warnings_count', 0),
            'tags': phh_hand.get('_tags', []),

            # PHH Standard Fields
            'variant': phh_hand.get('variant'),
            'antes': phh_hand.get('antes'),
            'blinds_or_straddles': phh_hand.get('blinds_or_straddles'),

            # Extracted data
            'players': players,
            'actions': actions,  # PHH notation strings

            # Metadata
            'schema_version': phh_hand.get('_schema_version'),
            'created_at': phh_hand.get('_created_at'),
            'updated_at': phh_hand.get('_updated_at')
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch hand detail from Firestore: {str(e)}"
        )


@router.get(
    "/hands/phh/{hand_id}",
    response_class=PlainTextResponse,
    responses={
        404: {"model": ErrorResponse},
        200: {
            "content": {"text/plain": {}},
            "description": "PHH format hand data (TOML-like format)"
        }
    },
    summary="PHH 포맷 핸드 조회",
    description="PokerKit PHH 표준 포맷으로 핸드 데이터를 조회합니다 (TOML 형식)"
)
async def get_hand_phh(
    hand_id: str,
    format: Optional[str] = Query("toml", description="Output format: toml or json")
):
    """
    PHH (Poker Hand History) 표준 포맷으로 핸드 조회

    PokerKit PHH 표준: https://github.com/uoftcprg/phh-std
    """
    try:
        # FirestoreWriterPHH 초기화
        writer_phh = FirestoreWriterPHH()

        # PHH 핸드 조회
        phh_hand = writer_phh.get_hand_phh(hand_id)

        if not phh_hand:
            raise HTTPException(
                status_code=404,
                detail=f"PHH hand not found: {hand_id}"
            )

        # TOML 포맷으로 변환
        if format == "toml":
            toml_output = _convert_to_toml(phh_hand)
            return PlainTextResponse(content=toml_output, media_type="text/plain")
        else:
            # JSON 포맷 (기본 dict 반환)
            return phh_hand

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch PHH hand: {str(e)}"
        )


def _convert_to_toml(phh_hand: dict) -> str:
    """
    PHH 딕셔너리를 TOML 포맷 문자열로 변환

    Args:
        phh_hand: PHH 포맷 핸드 데이터

    Returns:
        TOML 포맷 문자열
    """
    lines = []

    # Hand identification
    lines.append(f"# Hand #{phh_hand.get('hand')}")
    lines.append(f"hand = {phh_hand.get('hand')}")
    lines.append(f'video_id = "{phh_hand.get("video_id")}"')
    lines.append(f'hand_id = "{phh_hand.get("hand_id")}"')
    lines.append("")

    # State Construction
    lines.append("# State Construction")
    lines.append(f'variant = "{phh_hand.get("variant")}"')
    lines.append(f"antes = {phh_hand.get('antes')}")
    lines.append(f"blinds_or_straddles = {phh_hand.get('blinds_or_straddles')}")
    lines.append(f"starting_stacks = {phh_hand.get('starting_stacks')}")
    lines.append("")

    # Progression
    lines.append("# Progression")
    actions = phh_hand.get('actions', [])
    lines.append("actions = [")
    for action in actions:
        lines.append(f'  "{action}",')
    lines.append("]")
    lines.append("")

    # Miscellaneous
    lines.append("# Miscellaneous")
    players = phh_hand.get('players', [])
    lines.append("players = [")
    for player in players:
        lines.append(f'  "{player}",')
    lines.append("]")
    lines.append(f"finishing_stacks = {phh_hand.get('finishing_stacks')}")
    lines.append("")

    # Custom fields (optional)
    lines.append("# Custom fields (project-specific)")
    for key, value in phh_hand.items():
        if key.startswith('_') and key not in ['_created_at', '_updated_at']:
            if isinstance(value, str):
                lines.append(f'{key} = "{value}"')
            elif isinstance(value, list):
                lines.append(f'{key} = {value}')
            else:
                lines.append(f'{key} = {value}')

    return "\n".join(lines)
