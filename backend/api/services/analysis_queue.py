"""
AnalysisQueue 서비스 (PRD-0002)

GCS 버킷 스캔 → 미분석 영상 탐지 → 배치 분석 큐 관리
"""

import os
import asyncio
from typing import List, Dict, Optional, Any
from datetime import datetime
from google.cloud import storage, firestore
from google.cloud.firestore_v1.base_query import FieldFilter


class AnalysisQueue:
    """GCS 영상 분석 큐 관리 서비스 (Singleton)"""

    _instance: Optional['AnalysisQueue'] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        """Singleton 초기화"""
        if self._initialized:
            return

        # GCP 설정
        self.project_id = os.getenv("GCP_PROJECT_ID")
        self.bucket_name = os.getenv("GCS_BUCKET_NAME", "wsop-archive-raw")

        if not self.project_id:
            raise ValueError("GCP_PROJECT_ID not set")

        # GCS 및 Firestore 클라이언트
        self.storage_client = storage.Client(project=self.project_id)
        self.db = firestore.Client(project=self.project_id)
        self.bucket = self.storage_client.bucket(self.bucket_name)

        self._initialized = True
        print(f"[OK] AnalysisQueue initialized (bucket: {self.bucket_name}, project: {self.project_id})")

    async def scan_unanalyzed_videos(self, prefix: str = "") -> List[str]:
        """
        GCS 버킷 스캔 → Firestore와 비교 → 미분석 영상 목록 반환

        Args:
            prefix: GCS 접두사 필터 (예: "wsop_2024/")

        Returns:
            List[str]: GCS URI 목록 (gs://bucket/path/video.mp4)
        """
        # 1. GCS 버킷에서 모든 영상 파일 목록 가져오기
        gcs_videos = await self._list_gcs_videos(prefix)
        print(f"[SCAN] GCS videos found: {len(gcs_videos)}")

        # 2. Firestore에서 완료된 영상 목록 가져오기
        completed_videos = await self._get_completed_videos()
        print(f"[SCAN] Firestore completed videos: {len(completed_videos)}")

        # 3. 미분석 영상 = GCS - Firestore(completed)
        unanalyzed = []
        for gcs_uri in gcs_videos:
            if gcs_uri not in completed_videos:
                unanalyzed.append(gcs_uri)

        print(f"[SCAN] Unanalyzed videos: {len(unanalyzed)}")
        return unanalyzed

    async def queue_batch_analysis(
        self,
        gcs_uris: List[str],
        tournament_id: Optional[str] = None,
        priority: int = 0
    ) -> str:
        """
        배치 분석 작업 생성 (Firestore에 batch 문서 생성)

        Args:
            gcs_uris: 분석할 GCS URI 목록
            tournament_id: 토너먼트 ID (선택)
            priority: 우선순위 (높을수록 먼저 분석)

        Returns:
            str: batch_id
        """
        batch_id = f"batch_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        # 1. analysis_batches 컬렉션에 배치 문서 생성
        batch_data = {
            'batch_id': batch_id,
            'created_at': firestore.SERVER_TIMESTAMP,
            'status': 'pending',
            'tournament_id': tournament_id,
            'priority': priority,
            'video_ids': [],  # GCS URI → video_id 변환 필요
            'gcs_uris': gcs_uris,
            'total_videos': len(gcs_uris),
            'completed_videos': 0,
            'failed_videos': 0
        }

        batch_ref = self.db.collection('analysis_batches').document(batch_id)
        batch_ref.set(batch_data)

        # 2. 각 영상에 대해 videos 컬렉션에 pending 상태로 생성
        for gcs_uri in gcs_uris:
            video_id = self._gcs_uri_to_video_id(gcs_uri)
            video_data = {
                'video_id': video_id,
                'gcs_uri': gcs_uri,
                'tournament_id': tournament_id,
                'status': 'pending',
                'priority': priority,
                'analysis_info': {
                    'started_at': None,
                    'completed_at': None,
                    'retry_count': 0,
                    'last_error': None,
                    'hands_detected': 0
                },
                'created_at': firestore.SERVER_TIMESTAMP,
                'updated_at': firestore.SERVER_TIMESTAMP
            }

            video_ref = self.db.collection('videos').document(video_id)
            video_ref.set(video_data, merge=True)

        print(f"[QUEUE] Batch created: {batch_id} ({len(gcs_uris)} videos)")
        return batch_id

    async def get_queue_status(self) -> Dict[str, Any]:
        """
        큐 상태 조회 (pending/processing/completed/failed 카운트)

        Returns:
            Dict: {
                'pending': int,
                'processing': int,
                'completed': int,
                'failed': int,
                'total': int
            }
        """
        status_counts = {
            'pending': 0,
            'processing': 0,
            'completed': 0,
            'failed': 0,
            'total': 0
        }

        # Firestore videos 컬렉션에서 상태별 카운트
        for status in ['pending', 'processing', 'completed', 'failed']:
            query = self.db.collection('videos').where(
                filter=FieldFilter('status', '==', status)
            )
            docs = query.stream()
            count = sum(1 for _ in docs)
            status_counts[status] = count

        status_counts['total'] = sum(status_counts.values())
        print(f"[STATUS] Queue status: {status_counts}")
        return status_counts

    async def retry_failed_video(self, video_id: str) -> bool:
        """
        실패한 영상 재시도 (status를 pending으로 변경)

        Args:
            video_id: 영상 ID

        Returns:
            bool: 재시도 성공 여부
        """
        video_ref = self.db.collection('videos').document(video_id)
        video_doc = video_ref.get()

        if not video_doc.exists:
            print(f"[RETRY] Video not found: {video_id}")
            return False

        video_data = video_doc.to_dict()

        # 상태가 failed가 아니면 재시도 불가
        if video_data.get('status') != 'failed':
            print(f"[RETRY] Video status is not 'failed': {video_data.get('status')}")
            return False

        # 재시도 횟수 증가
        retry_count = video_data.get('analysis_info', {}).get('retry_count', 0)
        if retry_count >= 3:
            print(f"[RETRY] Max retries exceeded: {retry_count}")
            return False

        # status를 pending으로 변경
        video_ref.update({
            'status': 'pending',
            'analysis_info.retry_count': retry_count + 1,
            'analysis_info.last_error': None,
            'updated_at': firestore.SERVER_TIMESTAMP
        })

        print(f"[RETRY] Video reset to pending: {video_id} (retry: {retry_count + 1}/3)")
        return True

    # ===== Private Methods =====

    async def _list_gcs_videos(self, prefix: str = "") -> List[str]:
        """
        GCS 버킷에서 영상 파일 목록 가져오기

        Args:
            prefix: GCS 접두사 필터

        Returns:
            List[str]: GCS URI 목록
        """
        video_extensions = ['.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv']
        gcs_uris = []

        # GCS 버킷 스캔 (비동기 실행)
        loop = asyncio.get_event_loop()
        blobs = await loop.run_in_executor(
            None,
            lambda: list(self.bucket.list_blobs(prefix=prefix))
        )

        for blob in blobs:
            # 영상 파일만 필터링
            if any(blob.name.lower().endswith(ext) for ext in video_extensions):
                gcs_uri = f"gs://{self.bucket_name}/{blob.name}"
                gcs_uris.append(gcs_uri)

        return gcs_uris

    async def _get_completed_videos(self) -> set:
        """
        Firestore에서 완료된 영상 목록 가져오기

        Returns:
            set: GCS URI 집합
        """
        completed_uris = set()

        # Firestore에서 status='completed' 영상 조회
        query = self.db.collection('videos').where(
            filter=FieldFilter('status', '==', 'completed')
        )

        loop = asyncio.get_event_loop()
        docs = await loop.run_in_executor(None, lambda: list(query.stream()))

        for doc in docs:
            data = doc.to_dict()
            gcs_uri = data.get('gcs_uri')
            if gcs_uri:
                completed_uris.add(gcs_uri)

        return completed_uris

    def _gcs_uri_to_video_id(self, gcs_uri: str) -> str:
        """
        GCS URI → video_id 변환

        Args:
            gcs_uri: gs://bucket/path/to/video.mp4

        Returns:
            str: video_id (파일명에서 확장자 제거)
        """
        # gs://bucket/path/to/video.mp4 → video.mp4
        filename = gcs_uri.split('/')[-1]
        # video.mp4 → video
        video_id = filename.rsplit('.', 1)[0]
        # 슬래시/공백 등을 언더스코어로 변환 (Firestore document ID 규칙)
        video_id = video_id.replace('/', '_').replace(' ', '_')
        return video_id


# Singleton instance getter
_analysis_queue_instance: Optional[AnalysisQueue] = None


def get_analysis_queue() -> AnalysisQueue:
    """AnalysisQueue 싱글톤 인스턴스 반환"""
    global _analysis_queue_instance
    if _analysis_queue_instance is None:
        _analysis_queue_instance = AnalysisQueue()
    return _analysis_queue_instance
