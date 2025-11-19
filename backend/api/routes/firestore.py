"""
Firestore-based API endpoints for GCS-only architecture

Provides endpoints to:
1. Trigger GCS video analysis
2. Fetch video metadata from Firestore
3. Query hands from Firestore
4. Get hand details with subcollections
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from typing import Dict, Any, List, Optional
from pydantic import BaseModel
import uuid
from datetime import datetime

from backend.storage.firestore_writer import FirestoreWriter
from backend.api.services.job_service import get_job_service
from backend.api.services.gemini_service import get_gemini_service
from backend.parsers.gemini_parser import parse_gemini_response
from backend.models.schemas import Hand, Player, PlayerAction


router = APIRouter()


class AnalyzeGCSRequest(BaseModel):
    """Request model for GCS video analysis"""
    gcs_uri: str
    tournament_id: Optional[str] = None
    day: Optional[int] = 1
    table_no: Optional[int] = 1


class AnalyzeGCSResponse(BaseModel):
    """Response model for GCS analysis"""
    job_id: str
    video_id: str
    websocket_url: str


@router.post(
    "/analyze-gcs",
    response_model=AnalyzeGCSResponse,
    summary="Analyze video from GCS",
    description="Start analysis of a video stored in Google Cloud Storage"
)
async def analyze_gcs_video(
    request: AnalyzeGCSRequest,
    background_tasks: BackgroundTasks
) -> AnalyzeGCSResponse:
    """
    Analyze a video from GCS and save results to Firestore

    Args:
        request: GCS URI and metadata
        background_tasks: FastAPI background task manager

    Returns:
        Job ID and video ID for tracking
    """
    # Generate IDs
    job_id = f"job_{uuid.uuid4().hex[:12]}"
    video_id = f"video_{uuid.uuid4().hex[:12]}"

    # Create job
    job_service = get_job_service()
    job = job_service.create_job(
        job_id=job_id,
        video_id=video_id,
        video_path=request.gcs_uri
    )

    # Start analysis in background
    background_tasks.add_task(
        _analyze_video_task,
        job_id,
        video_id,
        request.gcs_uri,
        request.tournament_id or "unknown",
        request.day,
        request.table_no
    )

    return AnalyzeGCSResponse(
        job_id=job_id,
        video_id=video_id,
        websocket_url=f"/ws/progress/{job_id}"
    )


async def _analyze_video_task(
    job_id: str,
    video_id: str,
    gcs_uri: str,
    tournament_id: str,
    day: int,
    table_no: int
):
    """
    Background task to analyze video and save to Firestore
    """
    job_service = get_job_service()

    try:
        # Use the existing analyze_gcs_direct function
        from scripts.analyze_gcs_direct import analyze_gcs_video_direct

        # Update job progress
        job_service.update_job_progress(job_id, "Starting GCS direct analysis...", 10)

        # Analyze video (will save to JSONL and optionally upload back to GCS)
        hands = analyze_gcs_video_direct(
            gcs_uri=gcs_uri,
            tournament_id=tournament_id,
            day=day,
            table_no=table_no,
            upload_to_gcs=True  # Let it upload the results to GCS
        )

        # Also save to Firestore for querying
        job_service.update_job_progress(job_id, "Saving to Firestore...", 90)

        firestore_writer = FirestoreWriter()

        # Save video metadata
        firestore_writer.save_video_metadata(
            video_id=video_id,
            tournament_id=tournament_id,
            day=day,
            table=table_no,
            gcs_uri=gcs_uri,
            blind_structure={"small_blind": 50, "big_blind": 100, "ante": 0},
            video_info={"duration_sec": 0, "resolution": "unknown", "fps": 30},
            analysis_info={
                "gemini_model": "gemini-1.5-flash",
                "analyzed_at": datetime.utcnow().isoformat(),
                "hands_detected": len(hands)
            },
            stats={
                "total_hands": len(hands),
                "avg_pot_size_bb": 0,
                "avg_hand_duration_sec": 0
            }
        )

        # Save each hand to Firestore
        for hand in hands:
            firestore_writer.save_hand(
                hand=hand,
                big_blind=100,  # Default big blind
                summary=None,
                embedding=None
            )

        # Complete job
        job_service.update_job_progress(
            job_id,
            f"Analysis complete! {len(hands)} hands detected.",
            100
        )
        job_service.complete_job(job_id, hands_detected=len(hands))

    except Exception as e:
        error_msg = str(e)
        job_service.fail_job(job_id, error_msg)
        print(f"[ERROR] Analysis failed for job {job_id}: {error_msg}")


@router.get(
    "/videos/{video_id}",
    summary="Get video metadata from Firestore",
    description="Fetch video metadata from Firestore database"
)
async def get_video_metadata(video_id: str) -> Dict[str, Any]:
    """
    Get video metadata from Firestore

    Args:
        video_id: Video ID

    Returns:
        Video metadata document from Firestore
    """
    try:
        firestore_writer = FirestoreWriter()
        doc_ref = firestore_writer.db.collection('videos').document(video_id)
        doc = doc_ref.get()

        if not doc.exists:
            raise HTTPException(
                status_code=404,
                detail=f"Video {video_id} not found in Firestore"
            )

        return doc.to_dict()

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch video metadata: {str(e)}"
        )


@router.get(
    "/videos/{video_id}/hands",
    summary="Get hands for a video from Firestore",
    description="Query all hands associated with a video"
)
async def get_video_hands(video_id: str) -> Dict[str, Any]:
    """
    Get all hands for a video from Firestore

    Args:
        video_id: Video ID

    Returns:
        List of hands (without subcollections)
    """
    try:
        firestore_writer = FirestoreWriter()

        # Query hands collection where video_id matches
        hands_ref = firestore_writer.db.collection('hands')
        query = hands_ref.where('video_id', '==', video_id).order_by('hand_number')
        docs = query.stream()

        hands = []
        for doc in docs:
            hand_data = doc.to_dict()
            hand_data['hand_id'] = doc.id  # Include document ID
            hands.append(hand_data)

        return {
            "video_id": video_id,
            "hands": hands,
            "total_hands": len(hands)
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch hands: {str(e)}"
        )


@router.get(
    "/hands/{hand_id}",
    summary="Get hand detail with subcollections",
    description="Fetch complete hand data including players and actions subcollections"
)
async def get_hand_detail(hand_id: str) -> Dict[str, Any]:
    """
    Get complete hand data including subcollections

    Args:
        hand_id: Hand ID

    Returns:
        Complete hand data with players and actions
    """
    try:
        firestore_writer = FirestoreWriter()

        # Get hand document
        hand_ref = firestore_writer.db.collection('hands').document(hand_id)
        hand_doc = hand_ref.get()

        if not hand_doc.exists:
            raise HTTPException(
                status_code=404,
                detail=f"Hand {hand_id} not found"
            )

        hand_data = hand_doc.to_dict()
        hand_data['hand_id'] = hand_doc.id

        # Get players subcollection
        players_ref = hand_ref.collection('players')
        players_docs = players_ref.stream()
        players = []
        for doc in players_docs:
            player_data = doc.to_dict()
            player_data['id'] = doc.id
            players.append(player_data)
        hand_data['players'] = players

        # Get actions subcollection
        actions_ref = hand_ref.collection('actions')
        actions_docs = actions_ref.order_by('action_index').stream()
        actions = []
        for doc in actions_docs:
            action_data = doc.to_dict()
            action_data['id'] = doc.id
            actions.append(action_data)
        hand_data['actions'] = actions

        return hand_data

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch hand detail: {str(e)}"
        )