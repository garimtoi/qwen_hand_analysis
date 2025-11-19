"""
AnalysisQueue 서비스 테스트 (PRD-0002, Task 1.2)

1:1 테스트 페어링: backend/api/services/analysis_queue.py
"""

import pytest
from unittest.mock import Mock, patch, MagicMock, AsyncMock
from datetime import datetime
from backend.api.services.analysis_queue import AnalysisQueue, get_analysis_queue


@pytest.fixture
def mock_env(monkeypatch):
    """환경변수 mock"""
    monkeypatch.setenv("GCP_PROJECT_ID", "test-project")
    monkeypatch.setenv("GCS_BUCKET_NAME", "test-bucket")


@pytest.fixture
def mock_gcs_client():
    """GCS 클라이언트 mock"""
    with patch('backend.api.services.analysis_queue.storage.Client') as mock:
        client = MagicMock()
        bucket = MagicMock()
        client.bucket.return_value = bucket
        mock.return_value = client
        yield client, bucket


@pytest.fixture
def mock_firestore_client():
    """Firestore 클라이언트 mock"""
    with patch('backend.api.services.analysis_queue.firestore.Client') as mock:
        db = MagicMock()
        mock.return_value = db
        yield db


@pytest.fixture
def analysis_queue(mock_env, mock_gcs_client, mock_firestore_client):
    """AnalysisQueue 인스턴스 (mocked)"""
    # Singleton 인스턴스 초기화
    AnalysisQueue._instance = None
    queue = AnalysisQueue()
    yield queue
    # 테스트 후 싱글톤 리셋
    AnalysisQueue._instance = None


# ===== Task 1.2.1: test_scan_returns_unanalyzed_videos =====

@pytest.mark.asyncio
async def test_scan_returns_unanalyzed_videos(analysis_queue, mock_gcs_client, mock_firestore_client):
    """
    Test: GCS 버킷 스캔 후 미분석 영상 목록 반환

    Given: GCS에 5개 영상, Firestore에 3개 완료
    When: scan_unanalyzed_videos() 호출
    Then: 2개 미분석 영상 반환
    """
    _, bucket = mock_gcs_client
    db = mock_firestore_client

    # GCS에 5개 영상 있다고 mock
    def create_blob(name):
        blob = Mock()
        blob.name = name
        return blob

    mock_blobs = [
        create_blob("video1.mp4"),
        create_blob("video2.mp4"),
        create_blob("video3.mp4"),
        create_blob("video4.mp4"),
        create_blob("video5.mp4"),
    ]
    bucket.list_blobs.return_value = mock_blobs

    # Firestore에 3개 완료되었다고 mock
    def create_doc(gcs_uri):
        doc = Mock()
        doc.to_dict = Mock(return_value={'gcs_uri': gcs_uri})
        return doc

    mock_docs = [
        create_doc('gs://test-bucket/video1.mp4'),
        create_doc('gs://test-bucket/video2.mp4'),
        create_doc('gs://test-bucket/video3.mp4'),
    ]

    mock_query = MagicMock()
    mock_query.stream.return_value = iter(mock_docs)
    db.collection.return_value.where.return_value = mock_query

    # 실행
    unanalyzed = await analysis_queue.scan_unanalyzed_videos()

    # 검증
    assert len(unanalyzed) == 2
    assert 'gs://test-bucket/video4.mp4' in unanalyzed
    assert 'gs://test-bucket/video5.mp4' in unanalyzed


# ===== Task 1.2.2: test_scan_excludes_completed_videos =====

@pytest.mark.asyncio
async def test_scan_excludes_completed_videos(analysis_queue, mock_gcs_client, mock_firestore_client):
    """
    Test: scan 시 완료된 영상은 제외

    Given: GCS에 3개, Firestore에 3개 모두 완료
    When: scan_unanalyzed_videos() 호출
    Then: 빈 리스트 반환
    """
    _, bucket = mock_gcs_client
    db = mock_firestore_client

    # GCS에 3개
    def create_blob(name):
        blob = Mock()
        blob.name = name
        return blob

    mock_blobs = [
        create_blob("video1.mp4"),
        create_blob("video2.mp4"),
        create_blob("video3.mp4"),
    ]
    bucket.list_blobs.return_value = mock_blobs

    # Firestore에 3개 모두 완료
    def create_doc(gcs_uri):
        doc = Mock()
        doc.to_dict = Mock(return_value={'gcs_uri': gcs_uri})
        return doc

    mock_docs = [
        create_doc('gs://test-bucket/video1.mp4'),
        create_doc('gs://test-bucket/video2.mp4'),
        create_doc('gs://test-bucket/video3.mp4'),
    ]

    mock_query = MagicMock()
    mock_query.stream.return_value = iter(mock_docs)
    db.collection.return_value.where.return_value = mock_query

    # 실행
    unanalyzed = await analysis_queue.scan_unanalyzed_videos()

    # 검증
    assert len(unanalyzed) == 0


# ===== Task 1.2.3: test_queue_batch_creates_firestore_records =====

@pytest.mark.asyncio
async def test_queue_batch_creates_firestore_records(analysis_queue, mock_firestore_client):
    """
    Test: queue_batch_analysis() 호출 시 Firestore 레코드 생성

    Given: 3개 GCS URI
    When: queue_batch_analysis() 호출
    Then: analysis_batches 컬렉션에 1개, videos 컬렉션에 3개 문서 생성
    """
    db = mock_firestore_client

    # Mock collection references
    batch_ref = MagicMock()
    video_ref = MagicMock()

    db.collection.return_value.document.side_effect = [
        batch_ref,  # analysis_batches 문서
        video_ref,  # video1
        video_ref,  # video2
        video_ref,  # video3
    ]

    gcs_uris = [
        'gs://test-bucket/video1.mp4',
        'gs://test-bucket/video2.mp4',
        'gs://test-bucket/video3.mp4',
    ]

    # 실행
    batch_id = await analysis_queue.queue_batch_analysis(
        gcs_uris,
        tournament_id='WSOP_2024',
        priority=5
    )

    # 검증
    assert batch_id.startswith('batch_')

    # analysis_batches.set() 호출 확인
    batch_ref.set.assert_called_once()
    batch_data = batch_ref.set.call_args[0][0]
    assert batch_data['status'] == 'pending'
    assert batch_data['total_videos'] == 3
    assert batch_data['tournament_id'] == 'WSOP_2024'

    # videos.set() 3번 호출 확인
    assert video_ref.set.call_count == 3


# ===== Task 1.2.4: test_get_queue_status =====

@pytest.mark.asyncio
async def test_get_queue_status(analysis_queue, mock_firestore_client):
    """
    Test: 큐 상태 조회 (pending/processing/completed/failed 카운트)

    Given: Firestore에 pending 2개, processing 1개, completed 5개, failed 1개
    When: get_queue_status() 호출
    Then: 올바른 카운트 반환
    """
    db = mock_firestore_client

    # 각 상태별로 다른 카운트 반환
    call_count = [0]

    def create_mock_query(count):
        mock_query = MagicMock()
        mock_query.stream.return_value = iter([Mock() for _ in range(count)])
        return mock_query

    def where_side_effect(*args, **kwargs):
        # 호출 순서: pending, processing, completed, failed
        call_count[0] += 1
        if call_count[0] == 1:
            return create_mock_query(2)  # pending
        elif call_count[0] == 2:
            return create_mock_query(1)  # processing
        elif call_count[0] == 3:
            return create_mock_query(5)  # completed
        elif call_count[0] == 4:
            return create_mock_query(1)  # failed
        return MagicMock()

    db.collection.return_value.where.side_effect = where_side_effect

    # 실행
    status = await analysis_queue.get_queue_status()

    # 검증
    assert status['pending'] == 2
    assert status['processing'] == 1
    assert status['completed'] == 5
    assert status['failed'] == 1
    assert status['total'] == 9


# ===== Task 1.2.5: test_retry_failed_video =====

@pytest.mark.asyncio
async def test_retry_failed_video_success(analysis_queue, mock_firestore_client):
    """
    Test: 실패한 영상 재시도 성공

    Given: status='failed', retry_count=1인 영상
    When: retry_failed_video() 호출
    Then: status='pending', retry_count=2로 업데이트
    """
    db = mock_firestore_client

    # Mock video document
    video_ref = MagicMock()
    video_doc = MagicMock()
    video_doc.exists = True
    video_doc.to_dict.return_value = {
        'status': 'failed',
        'analysis_info': {
            'retry_count': 1,
            'last_error': 'Connection timeout'
        }
    }

    video_ref.get.return_value = video_doc
    db.collection.return_value.document.return_value = video_ref

    # 실행
    success = await analysis_queue.retry_failed_video('video_abc123')

    # 검증
    assert success is True
    video_ref.update.assert_called_once()
    update_data = video_ref.update.call_args[0][0]
    assert update_data['status'] == 'pending'
    assert update_data['analysis_info.retry_count'] == 2
    assert update_data['analysis_info.last_error'] is None


@pytest.mark.asyncio
async def test_retry_failed_video_max_retries(analysis_queue, mock_firestore_client):
    """
    Test: 최대 재시도 횟수 초과 시 실패

    Given: retry_count=3인 영상 (최대치)
    When: retry_failed_video() 호출
    Then: False 반환, 업데이트 안 함
    """
    db = mock_firestore_client

    video_ref = MagicMock()
    video_doc = MagicMock()
    video_doc.exists = True
    video_doc.to_dict.return_value = {
        'status': 'failed',
        'analysis_info': {
            'retry_count': 3,  # 최대치
            'last_error': 'Max retries exceeded'
        }
    }

    video_ref.get.return_value = video_doc
    db.collection.return_value.document.return_value = video_ref

    # 실행
    success = await analysis_queue.retry_failed_video('video_abc123')

    # 검증
    assert success is False
    video_ref.update.assert_not_called()


@pytest.mark.asyncio
async def test_retry_non_failed_video(analysis_queue, mock_firestore_client):
    """
    Test: failed 상태가 아닌 영상 재시도 시도 → 실패

    Given: status='completed'인 영상
    When: retry_failed_video() 호출
    Then: False 반환
    """
    db = mock_firestore_client

    video_ref = MagicMock()
    video_doc = MagicMock()
    video_doc.exists = True
    video_doc.to_dict.return_value = {
        'status': 'completed',  # failed가 아님
        'analysis_info': {
            'retry_count': 0
        }
    }

    video_ref.get.return_value = video_doc
    db.collection.return_value.document.return_value = video_ref

    # 실행
    success = await analysis_queue.retry_failed_video('video_abc123')

    # 검증
    assert success is False
    video_ref.update.assert_not_called()


# ===== Task 1.2.6: test_singleton_pattern =====

@pytest.mark.asyncio
async def test_singleton_pattern(mock_env, mock_gcs_client, mock_firestore_client):
    """
    Test: AnalysisQueue는 Singleton이어야 함

    Given: AnalysisQueue 인스턴스 2개 생성
    When: 두 인스턴스 비교
    Then: 동일한 객체여야 함
    """
    # 싱글톤 리셋
    AnalysisQueue._instance = None

    queue1 = AnalysisQueue()
    queue2 = AnalysisQueue()

    assert queue1 is queue2

    # get_analysis_queue()로 얻은 것도 동일해야 함
    queue3 = get_analysis_queue()
    assert queue1 is queue3

    # 테스트 후 리셋
    AnalysisQueue._instance = None


# ===== Task 1.2.7: test_gcs_uri_to_video_id =====

@pytest.mark.asyncio
async def test_gcs_uri_to_video_id(analysis_queue):
    """
    Test: GCS URI → video_id 변환

    Given: 다양한 형식의 GCS URI
    When: _gcs_uri_to_video_id() 호출
    Then: 올바른 video_id 반환
    """
    test_cases = [
        ('gs://bucket/video.mp4', 'video'),
        ('gs://bucket/path/to/video.mp4', 'video'),
        ('gs://bucket/wsop_2024_day1_table1.mp4', 'wsop_2024_day1_table1'),
        ('gs://bucket/video with spaces.mp4', 'video_with_spaces'),  # 공백 → _
    ]

    for gcs_uri, expected_id in test_cases:
        video_id = analysis_queue._gcs_uri_to_video_id(gcs_uri)
        assert video_id == expected_id, f"Failed for {gcs_uri}"
