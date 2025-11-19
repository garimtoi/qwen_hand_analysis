"""
RetryHandler 서비스 테스트 (PRD-0002, Task 1.4)

1:1 테스트 페어링: backend/api/services/retry_handler.py
"""

import pytest
from unittest.mock import Mock, MagicMock, AsyncMock
from backend.api.services.retry_handler import RetryHandler, get_retry_handler


@pytest.fixture
def mock_firestore_db():
    """Firestore DB mock"""
    db = MagicMock()
    yield db


@pytest.fixture
def retry_handler(mock_firestore_db):
    """RetryHandler 인스턴스"""
    handler = RetryHandler(mock_firestore_db)
    yield handler


# ===== Task 1.4.1: test_execute_with_retry_success_first_attempt =====

@pytest.mark.asyncio
async def test_execute_with_retry_success_first_attempt(retry_handler, mock_firestore_db):
    """
    Test: 첫 시도에 성공

    Given: 작업이 첫 시도에 성공
    When: execute_with_retry() 호출
    Then: retry_count=0, success=True
    """
    # Mock operation (성공)
    async def successful_operation():
        return {"result": "success"}

    # Mock Firestore update
    video_ref = MagicMock()
    mock_firestore_db.collection.return_value.document.return_value = video_ref

    # 실행
    result = await retry_handler.execute_with_retry(
        video_id='test_video_1',
        operation=successful_operation,
        operation_name='test_operation'
    )

    # 검증
    assert result['success'] is True
    assert result['retry_count'] == 0
    assert result['result'] == {"result": "success"}
    assert result['error'] is None

    # Firestore 업데이트 확인
    video_ref.update.assert_called_once()
    update_data = video_ref.update.call_args[0][0]
    assert update_data['status'] == 'completed'
    assert update_data['analysis_info.retry_count'] == 0


# ===== Task 1.4.2: test_execute_with_retry_success_after_retries =====

@pytest.mark.asyncio
async def test_execute_with_retry_success_after_retries(retry_handler, mock_firestore_db):
    """
    Test: 재시도 후 성공

    Given: 첫 2번 실패, 3번째 성공
    When: execute_with_retry() 호출
    Then: retry_count=2, success=True
    """
    # Mock operation (2번 실패 후 성공)
    call_count = [0]

    async def flaky_operation():
        call_count[0] += 1
        if call_count[0] < 3:
            raise Exception(f"Temporary error {call_count[0]}")
        return {"result": "success after retries"}

    # Mock Firestore
    video_ref = MagicMock()
    mock_firestore_db.collection.return_value.document.return_value = video_ref

    # 실행
    result = await retry_handler.execute_with_retry(
        video_id='test_video_2',
        operation=flaky_operation,
        operation_name='test_operation'
    )

    # 검증
    assert result['success'] is True
    assert result['retry_count'] == 2
    assert result['result'] == {"result": "success after retries"}

    # Firestore 업데이트가 여러 번 호출됨 (재시도마다)
    assert video_ref.update.call_count >= 2


# ===== Task 1.4.3: test_execute_with_retry_max_retries_exceeded =====

@pytest.mark.asyncio
async def test_execute_with_retry_max_retries_exceeded(retry_handler, mock_firestore_db):
    """
    Test: 최대 재시도 횟수 초과

    Given: 작업이 계속 실패
    When: execute_with_retry() 호출
    Then: retry_count=3, success=False, status='failed'
    """
    # Mock operation (항상 실패)
    async def failing_operation():
        raise Exception("Permanent error")

    # Mock Firestore
    video_ref = MagicMock()
    mock_firestore_db.collection.return_value.document.return_value = video_ref

    # 실행
    result = await retry_handler.execute_with_retry(
        video_id='test_video_3',
        operation=failing_operation,
        operation_name='test_operation'
    )

    # 검증
    assert result['success'] is False
    assert result['retry_count'] == 3
    assert result['result'] is None
    assert result['error'] == "Permanent error"

    # Firestore 업데이트 확인 (마지막 호출에 failed 상태)
    last_call = video_ref.update.call_args_list[-1]
    update_data = last_call[0][0]
    assert update_data['status'] == 'failed'
    assert update_data['analysis_info.last_error'] == "Permanent error"


# ===== Task 1.4.4: test_calculate_backoff =====

def test_calculate_backoff(retry_handler):
    """
    Test: 지수 백오프 시간 계산

    Given: 재시도 횟수
    When: _calculate_backoff() 호출
    Then: 2^n 초 반환
    """
    assert retry_handler._calculate_backoff(1) == 2  # 2초
    assert retry_handler._calculate_backoff(2) == 4  # 4초
    assert retry_handler._calculate_backoff(3) == 8  # 8초


# ===== Task 1.4.5: test_get_retry_stats =====

@pytest.mark.asyncio
async def test_get_retry_stats(retry_handler, mock_firestore_db):
    """
    Test: 재시도 통계 조회

    Given: Firestore에 재시도된 영상 데이터
    When: get_retry_stats() 호출
    Then: 올바른 통계 반환
    """
    # Mock Firestore query
    def create_doc(status, retry_count):
        doc = Mock()
        doc.to_dict = Mock(return_value={
            'status': status,
            'analysis_info': {'retry_count': retry_count}
        })
        return doc

    mock_docs = [
        create_doc('completed', 1),  # 재시도 후 성공
        create_doc('completed', 2),  # 재시도 2번 후 성공
        create_doc('failed', 3),  # 재시도 3번 후 실패
        create_doc('completed', 0),  # 재시도 없음 (무시)
    ]

    mock_firestore_db.collection.return_value.stream.return_value = iter(mock_docs)

    # 실행
    stats = await retry_handler.get_retry_stats()

    # 검증
    assert stats['total_retried'] == 3  # retry_count > 0인 영상
    assert stats['retry_succeeded'] == 2  # completed
    assert stats['retry_failed'] == 1  # failed


# ===== Task 1.4.6: test_singleton_pattern =====

def test_singleton_pattern(mock_firestore_db):
    """
    Test: get_retry_handler는 싱글톤 반환

    Given: 같은 DB로 get_retry_handler 2번 호출
    When: 인스턴스 비교
    Then: 동일한 객체
    """
    handler1 = get_retry_handler(mock_firestore_db)
    handler2 = get_retry_handler(mock_firestore_db)

    assert handler1 is handler2
