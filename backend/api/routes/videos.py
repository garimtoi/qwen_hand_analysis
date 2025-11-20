"""
GCS 영상 관리 API 엔드포인트

Router ordering fixed (2025-01-20):
- Specific routes BEFORE parameterized routes
- /videos/completed BEFORE /videos/{video_id}
- /videos/gcs/{filename} BEFORE /videos/{video_id}
"""

from fastapi import APIRouter, HTTPException
from backend.api.schemas import ErrorResponse, GCSVideoListResponse, GCSVideo
from backend.api.services.completion_tracker import get_completion_tracker
from backend.storage.gcs_uploader import GCSUploader
from google.cloud import storage
import os
from typing import List, Optional, Dict
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

router = APIRouter()


@router.get(
    "/videos",
    summary="업로드된 영상 목록 조회",
    description="로컬에 업로드된 모든 영상 파일을 조회합니다."
)
async def list_uploaded_videos():
    """
    업로드된 영상 파일 목록 조회

    Returns:
        영상 파일 목록
    """
    try:
        # uploads 디렉토리 경로
        uploads_dir = Path("uploads")

        if not uploads_dir.exists():
            return {
                "total_count": 0,
                "videos": []
            }

        videos = []
        video_extensions = {'.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv'}

        # uploads 디렉토리의 모든 영상 파일 조회
        for video_path in uploads_dir.rglob('*'):
            if video_path.is_file() and video_path.suffix.lower() in video_extensions:
                # 파일 정보 수집
                stat = video_path.stat()

                # video_id는 파일명 (확장자 제외)
                video_id = video_path.stem

                # output 디렉토리에 결과가 있는지 확인
                output_dir = Path("output") / video_id
                status = "completed" if (output_dir / "hands.jsonl").exists() else "pending"

                video_info = {
                    "id": video_id,
                    "filename": video_path.name,
                    "file_path": str(video_path),
                    "file_size": stat.st_size,
                    "uploaded_at": datetime.fromtimestamp(stat.st_ctime).isoformat(),
                    "status": status
                }

                videos.append(video_info)

        # 최신 순으로 정렬
        videos.sort(key=lambda x: x['uploaded_at'], reverse=True)

        return {
            "total_count": len(videos),
            "videos": videos
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to list uploaded videos: {str(e)}"
        )


# ✅ FIXED: Specific routes BEFORE parameterized routes
@router.get(
    "/videos/completed",
    summary="완료된 영상 목록 조회",
    description="분석이 완료된 모든 영상의 URI와 상태 정보를 조회합니다."
)
async def get_completed_videos():
    """
    완료된 영상 목록 조회

    Returns:
        완료된 영상 정보 딕셔너리
    """
    try:
        tracker = get_completion_tracker()
        return {
            "completed_videos": tracker.get_all_statuses(),
            "statistics": tracker.get_statistics()
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get completed videos: {str(e)}"
        )


@router.get(
    "/videos/completed/status/{gcs_uri:path}",
    summary="영상 완료 상태 조회",
    description="특정 영상의 완료 상태를 조회합니다."
)
async def get_video_completion_status(gcs_uri: str):
    """
    영상 완료 상태 조회

    Args:
        gcs_uri: GCS URI (경로 파라미터)

    Returns:
        상태 정보
    """
    try:
        # Decode URI
        full_uri = f"gs://{gcs_uri}" if not gcs_uri.startswith("gs://") else gcs_uri

        tracker = get_completion_tracker()
        status = tracker.get_status(full_uri)

        if status is None:
            return {
                "gcs_uri": full_uri,
                "status": "not_analyzed",
                "is_completed": False
            }

        return {
            "gcs_uri": full_uri,
            "is_completed": status.get("status") == "completed",
            **status
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get video status: {str(e)}"
        )


@router.post(
    "/videos/completed/{gcs_uri:path}",
    summary="영상을 완료 상태로 마킹",
    description="특정 영상을 수동으로 완료 상태로 마킹합니다."
)
async def mark_video_completed(
    gcs_uri: str,
    hands_count: int = 0,
    notes: Optional[str] = None
):
    """
    영상을 완료 상태로 수동 마킹

    Args:
        gcs_uri: GCS URI (경로 파라미터)
        hands_count: 검출된 핸드 수
        notes: 추가 노트

    Returns:
        성공 메시지
    """
    try:
        # Decode URI (경로 파라미터로 받은 경우 디코딩 필요)
        full_uri = f"gs://{gcs_uri}" if not gcs_uri.startswith("gs://") else gcs_uri

        tracker = get_completion_tracker()
        tracker.mark_completed(
            gcs_uri=full_uri,
            hands_count=hands_count,
            notes=notes
        )

        return {
            "status": "success",
            "message": f"Video marked as completed: {full_uri}",
            "gcs_uri": full_uri
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to mark video as completed: {str(e)}"
        )


@router.delete(
    "/videos/completed/{gcs_uri:path}",
    summary="영상 완료 마킹 제거",
    description="특정 영상의 완료 마킹을 제거합니다."
)
async def unmark_video(gcs_uri: str):
    """
    영상 완료 마킹 제거

    Args:
        gcs_uri: GCS URI (경로 파라미터)

    Returns:
        성공 메시지
    """
    try:
        # Decode URI
        full_uri = f"gs://{gcs_uri}" if not gcs_uri.startswith("gs://") else gcs_uri

        tracker = get_completion_tracker()
        tracker.unmark(full_uri)

        return {
            "status": "success",
            "message": f"Video unmarked: {full_uri}",
            "gcs_uri": full_uri
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to unmark video: {str(e)}"
        )


@router.get(
    "/videos/gcs",
    response_model=GCSVideoListResponse,
    responses={
        500: {"model": ErrorResponse}
    },
    summary="GCS 영상 목록 조회",
    description="GCS 버킷에 있는 모든 영상 파일을 조회합니다."
)
async def list_gcs_videos(
    folder: Optional[str] = None,
    extensions: Optional[str] = ".mp4,.avi,.mov,.mkv"
):
    """
    GCS 버킷의 영상 파일 목록 조회

    Args:
        folder: 특정 폴더만 조회 (선택)
        extensions: 파일 확장자 필터 (쉼표로 구분)

    Returns:
        영상 파일 목록
    """
    try:
        credentials_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
        bucket_name = os.getenv("GCS_BUCKET", "wsop-archive-raw")

        if not credentials_path:
            raise HTTPException(
                status_code=500,
                detail="GCS credentials not configured"
            )

        # GCS 클라이언트 초기화
        client = storage.Client.from_service_account_json(credentials_path)
        bucket = client.bucket(bucket_name)

        # 파일 확장자 필터
        allowed_extensions = [ext.strip() for ext in extensions.split(",")]

        # 파일 목록 조회
        blobs = bucket.list_blobs(prefix=folder)

        videos = []
        for blob in blobs:
            # 폴더 자체는 제외
            if blob.name.endswith("/"):
                continue

            # 확장자 확인
            file_extension = os.path.splitext(blob.name)[1].lower()
            if file_extension not in allowed_extensions:
                continue

            # 결과 분석 폴더는 제외 (hands.jsonl, metadata.json 등)
            if any(x in blob.name for x in ["hands.jsonl", "metadata.json", "validation_report"]):
                continue

            video = GCSVideo(
                filename=os.path.basename(blob.name),
                gcs_uri=f"gs://{bucket_name}/{blob.name}",
                size_mb=round(blob.size / (1024 * 1024), 2),
                updated_at=blob.updated.isoformat() if blob.updated else None
            )
            videos.append(video)

        return GCSVideoListResponse(
            bucket=bucket_name,
            total_count=len(videos),
            videos=videos
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to list GCS videos: {str(e)}"
        )


@router.get(
    "/videos/gcs/{filename:path}",
    summary="GCS 영상 상세 정보",
    description="특정 GCS 영상의 상세 정보를 조회합니다."
)
async def get_gcs_video_info(filename: str):
    """
    GCS 영상 상세 정보 조회

    Args:
        filename: 파일 이름 또는 경로

    Returns:
        영상 상세 정보
    """
    try:
        credentials_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
        bucket_name = os.getenv("GCS_BUCKET", "wsop-archive-raw")

        if not credentials_path:
            raise HTTPException(
                status_code=500,
                detail="GCS credentials not configured"
            )

        # GCS 클라이언트 초기화
        client = storage.Client.from_service_account_json(credentials_path)
        bucket = client.bucket(bucket_name)

        # Blob 조회
        blob = bucket.blob(filename)

        if not blob.exists():
            raise HTTPException(
                status_code=404,
                detail=f"Video not found in GCS: {filename}"
            )

        # Reload to get metadata
        blob.reload()

        return {
            "filename": os.path.basename(blob.name),
            "gcs_uri": f"gs://{bucket_name}/{blob.name}",
            "size_mb": round(blob.size / (1024 * 1024), 2),
            "size_bytes": blob.size,
            "content_type": blob.content_type,
            "created_at": blob.time_created.isoformat() if blob.time_created else None,
            "updated_at": blob.updated.isoformat() if blob.updated else None,
            "md5_hash": blob.md5_hash,
            "public_url": blob.public_url
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get video info: {str(e)}"
        )


# ✅ FIXED: Parameterized route AFTER specific routes
@router.get(
    "/videos/{video_id}",
    summary="영상 상세 정보 (Firestore 우선)",
    description="Firestore에서 영상 메타데이터를 조회합니다. 없으면 로컬 파일 정보를 반환합니다."
)
async def get_video_detail(video_id: str):
    """
    영상 상세 정보 조회 (Firestore 우선, 로컬 fallback)

    Args:
        video_id: 영상 ID

    Returns:
        영상 상세 정보
    """
    try:
        # 1. Try Firestore first (PRIMARY - GCS → Firestore pipeline)
        try:
            from backend.storage.firestore_writer import FirestoreWriter

            firestore_writer = FirestoreWriter()
            video_ref = firestore_writer.db.collection('videos').document(video_id)
            video_doc = video_ref.get()

            if video_doc.exists:
                video_data = video_doc.to_dict()

                # Return Firestore data
                return {
                    "id": video_id,
                    "gcs_uri": video_data.get('gcs_uri'),
                    "tournament_id": video_data.get('tournament_id'),
                    "day": video_data.get('day'),
                    "table": video_data.get('table'),
                    "blind_structure": video_data.get('blind_structure', {}),
                    "stats": video_data.get('stats', {}),
                    "created_at": video_data.get('created_at'),
                    "updated_at": video_data.get('updated_at'),
                    "source": "firestore"
                }
        except Exception as firestore_error:
            # Firestore not available or video not found, fall back to local
            pass

        # 2. Fallback to local file (LEGACY - local upload → JSONL)
        uploads_dir = Path("uploads")
        video_extensions = {'.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv'}

        video_path = None
        for ext in video_extensions:
            potential_path = uploads_dir / f"{video_id}{ext}"
            if potential_path.exists():
                video_path = potential_path
                break

        if not video_path:
            raise HTTPException(
                status_code=404,
                detail=f"Video not found in Firestore or local storage: {video_id}"
            )

        # 파일 정보 수집
        stat = video_path.stat()

        # output 디렉토리에 결과가 있는지 확인
        output_dir = Path("output") / video_id
        hands_file = output_dir / "hands.jsonl"

        status = "completed" if hands_file.exists() else "pending"

        # 핸드 수 계산 (JSONL 파일이 있으면)
        hands_count = 0
        if hands_file.exists():
            with open(hands_file, 'r', encoding='utf-8') as f:
                hands_count = sum(1 for _ in f)

        video_info = {
            "id": video_id,
            "filename": video_path.name,
            "file_path": str(video_path),
            "file_size": stat.st_size,
            "uploaded_at": datetime.fromtimestamp(stat.st_ctime).isoformat(),
            "status": status,
            "hands_count": hands_count if status == "completed" else None,
            "source": "local"
        }

        return video_info

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get video detail: {str(e)}"
        )


# ===== Firestore-based API Endpoints =====

@router.get(
    "/videos/{video_id}/hands",
    summary="Firestore에서 핸드 목록 조회",
    description="Firestore에 저장된 영상의 핸드 목록을 조회합니다."
)
async def get_video_hands_firestore(video_id: str):
    """
    Firestore에서 영상의 핸드 목록 조회

    Args:
        video_id: 영상 ID

    Returns:
        핸드 목록
    """
    try:
        from backend.storage.firestore_writer import FirestoreWriter

        firestore_writer = FirestoreWriter()

        # Firestore에서 핸드 목록 조회
        hands_ref = firestore_writer.db.collection('hands')
        query = hands_ref.where('video_id', '==', video_id).order_by('hand_number')
        hands_docs = query.stream()

        hands = []
        for hand_doc in hands_docs:
            hand_data = hand_doc.to_dict()

            # Python dict → JSON serializable format
            hands.append({
                'hand_id': hand_data.get('hand_id'),
                'hand_number': hand_data.get('hand_number'),
                'start_sec': hand_data.get('start_sec'),
                'end_sec': hand_data.get('end_sec'),
                'duration_sec': hand_data.get('duration_sec'),
                'board_cards': hand_data.get('board_cards', []),
                'pot_size_bb': hand_data.get('pot_bb'),  # Firestore uses 'pot_bb'
                'pot_chips': hand_data.get('pot_chips'),
                'winner': hand_data.get('winner'),
                'win_method': hand_data.get('win_method'),
                'players_count': hand_data.get('players_count'),
                'confidence': hand_data.get('confidence', 1.0),
                'validation_errors_count': hand_data.get('validation_errors_count', 0),
                'validation_warnings_count': hand_data.get('validation_warnings_count', 0),
                'tags': hand_data.get('tags', [])
            })

        return {
            'hands': hands,
            'total_hands': len(hands),
            'video_id': video_id
        }

    except Exception as e:
        # Check if it's an index error
        if 'index' in str(e).lower():
            raise HTTPException(
                status_code=500,
                detail=f"Firestore composite index not ready. Please wait a few minutes and try again. Error: {str(e)}"
            )
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch hands from Firestore: {str(e)}"
        )
