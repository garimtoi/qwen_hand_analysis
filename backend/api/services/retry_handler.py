"""
RetryHandler 서비스 (PRD-0002)

분석 실패 시 자동 재시도 로직 (지수 백오프)
"""

import asyncio
import time
from typing import Optional, Dict, Any, Callable
from datetime import datetime
from google.cloud import firestore


class RetryHandler:
    """분석 실패 자동 재시도 핸들러"""

    MAX_RETRIES = 3
    BASE_DELAY = 2  # 2초

    def __init__(self, db: firestore.Client):
        """
        Args:
            db: Firestore 클라이언트
        """
        self.db = db
        print(f"[OK] RetryHandler initialized (max_retries={self.MAX_RETRIES}, base_delay={self.BASE_DELAY}s)")

    async def execute_with_retry(
        self,
        video_id: str,
        operation: Callable,
        operation_name: str = "operation"
    ) -> Dict[str, Any]:
        """
        작업을 최대 3회까지 재시도 (지수 백오프)

        Args:
            video_id: 영상 ID
            operation: 실행할 비동기 작업 (callable)
            operation_name: 작업 이름 (로깅용)

        Returns:
            Dict: {
                'success': bool,
                'result': Any,
                'retry_count': int,
                'error': str | None
            }
        """
        retry_count = 0
        last_error = None

        while retry_count < self.MAX_RETRIES:
            try:
                # 재시도 시작 기록
                if retry_count > 0:
                    await self._update_retry_info(
                        video_id,
                        retry_count=retry_count,
                        status='processing',
                        error=None
                    )

                # 작업 실행
                print(f"[RETRY] {operation_name} attempt {retry_count + 1}/{self.MAX_RETRIES} for video: {video_id}")
                result = await operation()

                # 성공 시 Firestore 업데이트
                await self._update_retry_info(
                    video_id,
                    retry_count=retry_count,
                    status='completed',
                    error=None
                )

                print(f"[RETRY] {operation_name} succeeded for video: {video_id} (retry: {retry_count})")
                return {
                    'success': True,
                    'result': result,
                    'retry_count': retry_count,
                    'error': None
                }

            except Exception as e:
                retry_count += 1
                last_error = str(e)
                print(f"[RETRY] {operation_name} failed (attempt {retry_count}/{self.MAX_RETRIES}): {last_error}")

                # 최대 재시도 횟수 도달 시
                if retry_count >= self.MAX_RETRIES:
                    await self._update_retry_info(
                        video_id,
                        retry_count=retry_count,
                        status='failed',
                        error=last_error
                    )
                    print(f"[RETRY] Max retries exceeded for video: {video_id}")
                    return {
                        'success': False,
                        'result': None,
                        'retry_count': retry_count,
                        'error': last_error
                    }

                # 지수 백오프
                delay = self._calculate_backoff(retry_count)
                print(f"[RETRY] Waiting {delay}s before retry...")
                await asyncio.sleep(delay)

        # 이 코드에 도달하면 안 됨 (위에서 모두 처리)
        return {
            'success': False,
            'result': None,
            'retry_count': retry_count,
            'error': last_error
        }

    def _calculate_backoff(self, retry_count: int) -> float:
        """
        지수 백오프 시간 계산

        Args:
            retry_count: 현재 재시도 횟수 (1부터 시작)

        Returns:
            float: 대기 시간 (초)

        Examples:
            retry_count=1 → 2초
            retry_count=2 → 4초
            retry_count=3 → 8초
        """
        return self.BASE_DELAY ** retry_count

    async def _update_retry_info(
        self,
        video_id: str,
        retry_count: int,
        status: str,
        error: Optional[str]
    ) -> None:
        """
        Firestore에 재시도 정보 업데이트

        Args:
            video_id: 영상 ID
            retry_count: 재시도 횟수
            status: 상태 (processing | completed | failed)
            error: 에러 메시지 (실패 시)
        """
        video_ref = self.db.collection('videos').document(video_id)

        update_data = {
            'status': status,
            'analysis_info.retry_count': retry_count,
            'updated_at': firestore.SERVER_TIMESTAMP
        }

        if status == 'completed':
            update_data['analysis_info.completed_at'] = firestore.SERVER_TIMESTAMP
            update_data['analysis_info.last_error'] = None
        elif status == 'failed':
            update_data['analysis_info.last_error'] = error
        elif status == 'processing' and retry_count == 0:
            update_data['analysis_info.started_at'] = firestore.SERVER_TIMESTAMP

        video_ref.update(update_data)
        print(f"[RETRY] Updated Firestore: video={video_id}, status={status}, retry={retry_count}")

    async def get_retry_stats(self) -> Dict[str, int]:
        """
        재시도 통계 조회

        Returns:
            Dict: {
                'total_retried': int,  # 재시도된 영상 수
                'retry_succeeded': int,  # 재시도 후 성공
                'retry_failed': int,  # 재시도 후에도 실패
            }
        """
        # retry_count > 0인 영상 조회
        query = self.db.collection('videos')
        docs = query.stream()

        total_retried = 0
        retry_succeeded = 0
        retry_failed = 0

        for doc in docs:
            data = doc.to_dict()
            retry_count = data.get('analysis_info', {}).get('retry_count', 0)

            if retry_count > 0:
                total_retried += 1
                status = data.get('status')
                if status == 'completed':
                    retry_succeeded += 1
                elif status == 'failed':
                    retry_failed += 1

        stats = {
            'total_retried': total_retried,
            'retry_succeeded': retry_succeeded,
            'retry_failed': retry_failed
        }

        print(f"[STATS] Retry stats: {stats}")
        return stats


# Singleton instance getter
_retry_handler_instance: Optional[RetryHandler] = None


def get_retry_handler(db: firestore.Client) -> RetryHandler:
    """RetryHandler 싱글톤 인스턴스 반환"""
    global _retry_handler_instance
    if _retry_handler_instance is None:
        _retry_handler_instance = RetryHandler(db)
    return _retry_handler_instance
