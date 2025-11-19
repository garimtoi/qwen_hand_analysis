"""
WebSocket 연결 관리자

여러 클라이언트의 WebSocket 연결을 관리하고 메시지를 브로드캐스트합니다.
"""

from typing import Dict, List
from fastapi import WebSocket


class ConnectionManager:
    """
    WebSocket 연결 관리자 (싱글톤)
    """

    def __init__(self):
        # job_id별 연결된 WebSocket 클라이언트 리스트
        self.active_connections: Dict[str, List[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, job_id: str):
        """
        클라이언트 연결

        Args:
            websocket: WebSocket 연결
            job_id: 작업 ID
        """
        await websocket.accept()

        if job_id not in self.active_connections:
            self.active_connections[job_id] = []

        self.active_connections[job_id].append(websocket)
        print(f"[WebSocket] Client connected to job {job_id} (total: {len(self.active_connections[job_id])})")

    def disconnect(self, websocket: WebSocket, job_id: str):
        """
        클라이언트 연결 해제

        Args:
            websocket: WebSocket 연결
            job_id: 작업 ID
        """
        if job_id in self.active_connections:
            if websocket in self.active_connections[job_id]:
                self.active_connections[job_id].remove(websocket)
                print(f"[WebSocket] Client disconnected from job {job_id} (remaining: {len(self.active_connections[job_id])})")

            # 연결이 없으면 제거
            if not self.active_connections[job_id]:
                del self.active_connections[job_id]

    async def send_message(self, message: dict, job_id: str):
        """
        특정 작업의 모든 클라이언트에게 메시지 전송

        Args:
            message: 전송할 메시지 (딕셔너리)
            job_id: 작업 ID
        """
        if job_id not in self.active_connections:
            return

        # 연결이 끊긴 클라이언트 제거
        disconnected = []

        for connection in self.active_connections[job_id]:
            try:
                await connection.send_json(message)
            except Exception as e:
                print(f"[WebSocket] Failed to send message: {e}")
                disconnected.append(connection)

        # 끊긴 연결 제거
        for connection in disconnected:
            self.disconnect(connection, job_id)

    async def broadcast(self, message: dict):
        """
        모든 작업의 모든 클라이언트에게 메시지 브로드캐스트

        Args:
            message: 전송할 메시지 (딕셔너리)
        """
        for job_id in list(self.active_connections.keys()):
            await self.send_message(message, job_id)

    def get_connection_count(self, job_id: str) -> int:
        """
        특정 작업의 연결된 클라이언트 수 반환

        Args:
            job_id: 작업 ID

        Returns:
            연결된 클라이언트 수
        """
        if job_id not in self.active_connections:
            return 0
        return len(self.active_connections[job_id])


# 싱글톤 인스턴스
_connection_manager = None


def get_connection_manager() -> ConnectionManager:
    """
    ConnectionManager 싱글톤 인스턴스 반환
    """
    global _connection_manager
    if _connection_manager is None:
        _connection_manager = ConnectionManager()
    return _connection_manager
