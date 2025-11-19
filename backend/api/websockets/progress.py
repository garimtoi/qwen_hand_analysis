"""
WebSocket 진행 상황 엔드포인트
"""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from backend.api.websockets.connection_manager import get_connection_manager
from backend.api.services.job_service import get_job_service
from backend.api.schemas import ProgressMessage, JobStatus


router = APIRouter()


@router.websocket("/progress/{job_id}")
async def websocket_progress(websocket: WebSocket, job_id: str):
    """
    작업 진행 상황 WebSocket 엔드포인트

    클라이언트는 이 엔드포인트에 연결하여 실시간으로 작업 진행 상황을 받습니다.

    Args:
        websocket: WebSocket 연결
        job_id: 작업 ID
    """
    manager = get_connection_manager()
    job_service = get_job_service()

    # 작업 존재 확인
    job = job_service.get_job(job_id)
    if not job:
        await websocket.close(code=1008, reason=f"Job not found: {job_id}")
        return

    # 연결 수락
    await manager.connect(websocket, job_id)

    try:
        # 초기 상태 전송
        initial_message = ProgressMessage(
            type="connected",
            job_id=job_id,
            status=job.status,
            progress=job.progress,
            message=f"Connected to job {job_id}",
            hands_detected=job.hands_detected
        )
        await websocket.send_json(initial_message.model_dump())

        # 작업이 이미 완료된 경우 즉시 완료 메시지 전송
        if job.status == JobStatus.COMPLETED:
            completion_message = ProgressMessage(
                type="completed",
                job_id=job_id,
                status=JobStatus.COMPLETED,
                progress=100.0,
                message="Analysis completed",
                hands_detected=job.hands_detected
            )
            await websocket.send_json(completion_message.model_dump())

        elif job.status == JobStatus.FAILED:
            error_message = ProgressMessage(
                type="error",
                job_id=job_id,
                status=JobStatus.FAILED,
                progress=job.progress,
                message="Analysis failed",
                error=job.error
            )
            await websocket.send_json(error_message.model_dump())

        # 연결 유지 (클라이언트가 연결을 끊을 때까지)
        while True:
            # 클라이언트로부터 메시지 대기 (ping/pong 등)
            data = await websocket.receive_text()

            # ping 메시지에 응답
            if data == "ping":
                await websocket.send_json({"type": "pong"})

    except WebSocketDisconnect:
        manager.disconnect(websocket, job_id)
        print(f"[WebSocket] Client disconnected from job {job_id}")

    except Exception as e:
        print(f"[WebSocket] Error: {e}")
        manager.disconnect(websocket, job_id)
