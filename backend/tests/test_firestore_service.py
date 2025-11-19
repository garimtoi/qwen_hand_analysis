"""
Unit tests for FirestoreService

Tests coverage:
- Video CRUD operations
- Hand CRUD operations
- Player management
- Job tracking
- Batch operations
- Query operations
- Retry logic
- Error handling
"""

import pytest
import time
import os
from unittest.mock import Mock, MagicMock, patch, call
from datetime import datetime, timedelta
from google.api_core import exceptions as gcp_exceptions

from backend.api.services.firestore_service import (
    FirestoreService,
    get_firestore_service,
    with_retry
)
from backend.api.schemas import JobStatus
from backend.models.schemas import Hand, Player, WinMethod


class TestFirestoreServiceInitialization:
    """Test FirestoreService initialization and singleton pattern"""

    def test_singleton_pattern(self):
        """Test that FirestoreService follows singleton pattern"""
        service1 = FirestoreService()
        service2 = FirestoreService()
        assert service1 is service2

    @patch('backend.api.services.firestore_service.os.getenv')
    @patch('backend.api.services.firestore_service.firebase_admin.get_app')
    def test_initialization_without_credentials(self, mock_get_app, mock_getenv):
        """Test initialization fails gracefully when credentials not set"""
        mock_getenv.return_value = None
        mock_get_app.side_effect = ValueError("No app")

        # Reset singleton for testing
        FirestoreService._instance = None

        service = FirestoreService()
        assert service.enabled is False
        assert service.db is None

    @patch('backend.api.services.firestore_service.os.getenv')
    @patch('backend.api.services.firestore_service.os.path.exists')
    @patch('backend.api.services.firestore_service.firebase_admin.get_app')
    def test_initialization_with_missing_file(self, mock_get_app, mock_exists, mock_getenv):
        """Test initialization fails when credentials file doesn't exist"""
        mock_getenv.return_value = "/fake/path/creds.json"
        mock_exists.return_value = False
        mock_get_app.side_effect = ValueError("No app")

        # Reset singleton for testing
        FirestoreService._instance = None

        service = FirestoreService()
        assert service.enabled is False
        assert service.db is None

    @patch('backend.api.services.firestore_service.os.getenv')
    @patch('backend.api.services.firestore_service.os.path.exists')
    @patch('backend.api.services.firestore_service.firebase_admin.get_app')
    @patch('backend.api.services.firestore_service.credentials.Certificate')
    @patch('backend.api.services.firestore_service.firebase_admin.initialize_app')
    @patch('backend.api.services.firestore_service.firestore.client')
    def test_initialization_success(
        self, mock_client, mock_init_app, mock_cert, mock_get_app,
        mock_exists, mock_getenv
    ):
        """Test successful initialization with valid credentials"""
        mock_getenv.return_value = "/fake/path/creds.json"
        mock_exists.return_value = True
        mock_get_app.side_effect = ValueError("No app")
        mock_db = MagicMock()
        mock_client.return_value = mock_db

        # Reset singleton for testing
        FirestoreService._instance = None

        service = FirestoreService()
        assert service.enabled is True
        assert service.db is not None
        mock_cert.assert_called_once_with("/fake/path/creds.json")
        mock_init_app.assert_called_once()

    @patch('backend.api.services.firestore_service.os.getenv')
    @patch('backend.api.services.firestore_service.os.path.exists')
    @patch('backend.api.services.firestore_service.firebase_admin.get_app')
    @patch('backend.api.services.firestore_service.firestore.client')
    def test_initialization_already_initialized(
        self, mock_client, mock_get_app, mock_exists, mock_getenv
    ):
        """Test initialization when Firebase Admin SDK already initialized"""
        mock_getenv.return_value = "/fake/path/creds.json"
        mock_exists.return_value = True
        mock_get_app.return_value = MagicMock()  # Already initialized
        mock_db = MagicMock()
        mock_client.return_value = mock_db

        # Reset singleton for testing
        FirestoreService._instance = None

        service = FirestoreService()
        assert service.enabled is True
        assert service.db is not None


class TestVideoOperations:
    """Test video CRUD operations"""

    def setup_method(self, method):
        """Setup for each test method"""
        # Reset singleton
        FirestoreService._instance = None

    def test_create_video_success(self, sample_video_metadata):
        """Test successful video creation"""
        with patch('backend.api.services.firestore_service.firestore.client') as mock_client, \
             patch('backend.api.services.firestore_service.os.getenv') as mock_getenv, \
             patch('backend.api.services.firestore_service.os.path.exists') as mock_exists, \
             patch('backend.api.services.firestore_service.firebase_admin.get_app'):

            mock_getenv.return_value = "/fake/creds.json"
            mock_exists.return_value = True
            mock_db = MagicMock()
            mock_client.return_value = mock_db
            mock_doc_ref = MagicMock()
            mock_db.collection.return_value.document.return_value = mock_doc_ref

            # Reset and create service
            FirestoreService._instance = None
            service = FirestoreService()

            # Execute
            result = service.create_video(
                video_id=sample_video_metadata["video_id"],
                filename=sample_video_metadata["filename"],
                file_path=sample_video_metadata["file_path"],
                file_size=sample_video_metadata["file_size"],
                duration_sec=sample_video_metadata["duration_sec"],
                tournament_id=sample_video_metadata["tournament_id"],
                day=sample_video_metadata["day"],
                table_no=sample_video_metadata["table_no"]
            )

            # Assert
            assert result is True
            mock_db.collection.assert_called_with("videos")
            mock_db.collection.return_value.document.assert_called_with(
                sample_video_metadata["video_id"]
            )
            mock_doc_ref.set.assert_called_once()

            # Check document structure
            doc_data = mock_doc_ref.set.call_args[0][0]
            assert doc_data["video_id"] == sample_video_metadata["video_id"]
            assert doc_data["original_filename"] == sample_video_metadata["filename"]
            assert doc_data["tournament"]["id"] == sample_video_metadata["tournament_id"]
            assert doc_data["processing"]["status"] == "UPLOADED"

    def test_create_video_when_disabled(self):
        """Test create_video returns False when Firestore disabled"""
        with patch('backend.api.services.firestore_service.os.getenv') as mock_getenv:
            mock_getenv.return_value = None
            FirestoreService._instance = None
            service = FirestoreService()

            result = service.create_video(
                video_id="test_001",
                filename="test.mp4",
                file_path="/test.mp4",
                file_size=1000,
                duration_sec=60.0
            )

            assert result is False

    def test_update_video_status_success(self):
        """Test successful video status update"""
        with patch('backend.api.services.firestore_service.firestore.client') as mock_client, \
             patch('backend.api.services.firestore_service.os.getenv') as mock_getenv, \
             patch('backend.api.services.firestore_service.os.path.exists') as mock_exists, \
             patch('backend.api.services.firestore_service.firebase_admin.get_app'):

            mock_getenv.return_value = "/fake/creds.json"
            mock_exists.return_value = True
            mock_db = MagicMock()
            mock_client.return_value = mock_db
            mock_doc_ref = MagicMock()
            mock_db.collection.return_value.document.return_value = mock_doc_ref

            FirestoreService._instance = None
            service = FirestoreService()

            # Execute
            result = service.update_video_status(
                video_id="test_001",
                status="ANALYZING",
                progress=50.0,
                message="Analyzing video...",
                hands_count=3
            )

            # Assert
            assert result is True
            mock_doc_ref.update.assert_called_once()
            update_data = mock_doc_ref.update.call_args[0][0]
            assert update_data["processing.status"] == "ANALYZING"
            assert update_data["processing.progress"] == 50.0
            assert update_data["processing.current_step"] == "Analyzing video..."
            assert update_data["processing.hands_count"] == 3

    def test_update_video_status_completed(self):
        """Test video status update when completed"""
        with patch('backend.api.services.firestore_service.firestore.client') as mock_client, \
             patch('backend.api.services.firestore_service.os.getenv') as mock_getenv, \
             patch('backend.api.services.firestore_service.os.path.exists') as mock_exists, \
             patch('backend.api.services.firestore_service.firebase_admin.get_app'):

            mock_getenv.return_value = "/fake/creds.json"
            mock_exists.return_value = True
            mock_db = MagicMock()
            mock_client.return_value = mock_db
            mock_doc_ref = MagicMock()
            mock_db.collection.return_value.document.return_value = mock_doc_ref

            FirestoreService._instance = None
            service = FirestoreService()

            # Execute
            result = service.update_video_status(
                video_id="test_001",
                status="COMPLETED",
                progress=100.0,
                message="Completed"
            )

            # Assert
            assert result is True
            update_data = mock_doc_ref.update.call_args[0][0]
            assert "processing.completed_at" in update_data
            assert "analyzed_at" in update_data

    def test_get_video_success(self, mock_firestore_video_doc):
        """Test successful video retrieval"""
        with patch('backend.api.services.firestore_service.firestore.client') as mock_client, \
             patch('backend.api.services.firestore_service.os.getenv') as mock_getenv, \
             patch('backend.api.services.firestore_service.os.path.exists') as mock_exists, \
             patch('backend.api.services.firestore_service.firebase_admin.get_app'):

            mock_getenv.return_value = "/fake/creds.json"
            mock_exists.return_value = True
            mock_db = MagicMock()
            mock_client.return_value = mock_db
            mock_doc_ref = MagicMock()
            mock_doc = MagicMock()
            mock_doc.exists = True
            mock_doc.to_dict.return_value = mock_firestore_video_doc
            mock_doc_ref.get.return_value = mock_doc
            mock_db.collection.return_value.document.return_value = mock_doc_ref

            FirestoreService._instance = None
            service = FirestoreService()

            # Execute
            result = service.get_video("video_test_001")

            # Assert
            assert result is not None
            assert result["video_id"] == "video_test_001"
            assert result["processing"]["status"] == "ANALYZING"

    def test_get_video_not_found(self):
        """Test get_video returns None when video not found"""
        with patch('backend.api.services.firestore_service.firestore.client') as mock_client, \
             patch('backend.api.services.firestore_service.os.getenv') as mock_getenv, \
             patch('backend.api.services.firestore_service.os.path.exists') as mock_exists, \
             patch('backend.api.services.firestore_service.firebase_admin.get_app'):

            mock_getenv.return_value = "/fake/creds.json"
            mock_exists.return_value = True
            mock_db = MagicMock()
            mock_client.return_value = mock_db
            mock_doc_ref = MagicMock()
            mock_doc = MagicMock()
            mock_doc.exists = False
            mock_doc_ref.get.return_value = mock_doc
            mock_db.collection.return_value.document.return_value = mock_doc_ref

            FirestoreService._instance = None
            service = FirestoreService()

            # Execute
            result = service.get_video("nonexistent")

            # Assert
            assert result is None


class TestHandOperations:
    """Test hand CRUD operations"""

    def test_save_hand_success(self, mock_hand):
        """Test successful hand save"""
        with patch('backend.api.services.firestore_service.firestore.client') as mock_client, \
             patch('backend.api.services.firestore_service.os.getenv') as mock_getenv, \
             patch('backend.api.services.firestore_service.os.path.exists') as mock_exists, \
             patch('backend.api.services.firestore_service.firebase_admin.get_app'):

            mock_getenv.return_value = "/fake/creds.json"
            mock_exists.return_value = True
            mock_db = MagicMock()
            mock_client.return_value = mock_db
            mock_doc_ref = MagicMock()
            mock_db.collection.return_value.document.return_value = mock_doc_ref

            FirestoreService._instance = None
            service = FirestoreService()

            # Execute
            result = service.save_hand(
                video_id="video_test_001",
                hand=mock_hand
            )

            # Assert
            assert result is True
            mock_db.collection.assert_called_with("hands")
            mock_doc_ref.set.assert_called_once()

            # Check hand document structure
            hand_doc = mock_doc_ref.set.call_args[0][0]
            assert hand_doc["hand_id"] == "h_video_test_001_001"
            assert hand_doc["video_id"] == "video_test_001"
            assert hand_doc["hand_number"] == 1
            assert hand_doc["timeline"]["start_sec"] == 20.0
            assert hand_doc["board"]["full_board"] == mock_hand.board_cards
            assert len(hand_doc["players"]) == 2

    def test_get_hands_by_video_success(self, mock_hands):
        """Test successful retrieval of hands by video ID"""
        with patch('backend.api.services.firestore_service.firestore.client') as mock_client, \
             patch('backend.api.services.firestore_service.os.getenv') as mock_getenv, \
             patch('backend.api.services.firestore_service.os.path.exists') as mock_exists, \
             patch('backend.api.services.firestore_service.firebase_admin.get_app'):

            mock_getenv.return_value = "/fake/creds.json"
            mock_exists.return_value = True
            mock_db = MagicMock()
            mock_client.return_value = mock_db

            # Mock query results
            mock_docs = []
            for i in range(3):
                mock_doc = MagicMock()
                mock_doc.to_dict.return_value = {
                    "hand_id": f"h_video_001_{i+1:03d}",
                    "hand_number": i + 1
                }
                mock_docs.append(mock_doc)

            mock_query = MagicMock()
            mock_query.stream.return_value = iter(mock_docs)
            mock_db.collection.return_value.where.return_value.order_by.return_value = mock_query

            FirestoreService._instance = None
            service = FirestoreService()

            # Execute
            result = service.get_hands_by_video("video_001")

            # Assert
            assert len(result) == 3
            assert result[0]["hand_number"] == 1
            assert result[2]["hand_number"] == 3

    def test_batch_save_hands_success(self, mock_hands):
        """Test batch save handles multiple hands"""
        with patch('backend.api.services.firestore_service.firestore.client') as mock_client, \
             patch('backend.api.services.firestore_service.os.getenv') as mock_getenv, \
             patch('backend.api.services.firestore_service.os.path.exists') as mock_exists, \
             patch('backend.api.services.firestore_service.firebase_admin.get_app'):

            mock_getenv.return_value = "/fake/creds.json"
            mock_exists.return_value = True
            mock_db = MagicMock()
            mock_client.return_value = mock_db
            mock_batch = MagicMock()
            mock_db.batch.return_value = mock_batch

            FirestoreService._instance = None
            service = FirestoreService()

            # Execute
            result = service.batch_save_hands(
                video_id="video_001",
                hands=mock_hands
            )

            # Assert
            assert result is True
            assert mock_batch.set.call_count == 3
            mock_batch.commit.assert_called_once()

    def test_batch_save_hands_large_batch(self):
        """Test batch save handles 500+ documents (Firestore limit)"""
        with patch('backend.api.services.firestore_service.firestore.client') as mock_client, \
             patch('backend.api.services.firestore_service.os.getenv') as mock_getenv, \
             patch('backend.api.services.firestore_service.os.path.exists') as mock_exists, \
             patch('backend.api.services.firestore_service.firebase_admin.get_app'):

            mock_getenv.return_value = "/fake/creds.json"
            mock_exists.return_value = True
            mock_db = MagicMock()
            mock_client.return_value = mock_db
            mock_batch = MagicMock()
            mock_db.batch.return_value = mock_batch

            FirestoreService._instance = None
            service = FirestoreService()

            # Create 1000 mock hands
            large_hands = []
            for i in range(1000):
                hand = Hand(
                    hand_number=i + 1,
                    start_sec=float(i * 40),
                    end_sec=float(i * 40 + 30),
                    board_cards=["Ah", "Kd", "Qs"],
                    players=[Player(name=f"Player{i}", is_winner=True)],
                    confidence=0.9
                )
                large_hands.append(hand)

            # Execute
            result = service.batch_save_hands(
                video_id="video_001",
                hands=large_hands
            )

            # Assert
            assert result is True
            # Should commit twice (500 + 500)
            assert mock_batch.commit.call_count == 2
            # Should set 1000 documents
            assert mock_batch.set.call_count == 1000

    def test_batch_save_hands_empty_list(self):
        """Test batch save handles empty list gracefully"""
        with patch('backend.api.services.firestore_service.firestore.client') as mock_client, \
             patch('backend.api.services.firestore_service.os.getenv') as mock_getenv, \
             patch('backend.api.services.firestore_service.os.path.exists') as mock_exists, \
             patch('backend.api.services.firestore_service.firebase_admin.get_app'):

            mock_getenv.return_value = "/fake/creds.json"
            mock_exists.return_value = True
            mock_db = MagicMock()
            mock_client.return_value = mock_db

            FirestoreService._instance = None
            service = FirestoreService()

            # Execute
            result = service.batch_save_hands(
                video_id="video_001",
                hands=[]
            )

            # Assert
            assert result is True


class TestPlayerOperations:
    """Test player management operations"""

    def test_save_player_new(self):
        """Test creating new player profile"""
        with patch('backend.api.services.firestore_service.firestore.client') as mock_client, \
             patch('backend.api.services.firestore_service.os.getenv') as mock_getenv, \
             patch('backend.api.services.firestore_service.os.path.exists') as mock_exists, \
             patch('backend.api.services.firestore_service.firebase_admin.get_app'):

            mock_getenv.return_value = "/fake/creds.json"
            mock_exists.return_value = True
            mock_db = MagicMock()
            mock_client.return_value = mock_db
            mock_doc_ref = MagicMock()
            mock_doc = MagicMock()
            mock_doc.exists = False  # New player
            mock_doc_ref.get.return_value = mock_doc
            mock_db.collection.return_value.document.return_value = mock_doc_ref

            FirestoreService._instance = None
            service = FirestoreService()

            # Execute
            result = service.save_player(
                player_name="Phil Ivey",
                aliases=["Phil", "P. Ivey"],
                stats={"hands_played": 10, "hands_won": 3}
            )

            # Assert
            assert result is True
            mock_doc_ref.set.assert_called_once()
            player_doc = mock_doc_ref.set.call_args[0][0]
            assert player_doc["canonical_name"] == "Phil Ivey"
            assert "Phil" in player_doc["aliases"]
            assert player_doc["stats"]["total_hands"] == 10
            assert player_doc["stats"]["hands_won"] == 3

    def test_save_player_update_existing(self):
        """Test updating existing player profile"""
        with patch('backend.api.services.firestore_service.firestore.client') as mock_client, \
             patch('backend.api.services.firestore_service.os.getenv') as mock_getenv, \
             patch('backend.api.services.firestore_service.os.path.exists') as mock_exists, \
             patch('backend.api.services.firestore_service.firebase_admin.get_app'):

            mock_getenv.return_value = "/fake/creds.json"
            mock_exists.return_value = True
            mock_db = MagicMock()
            mock_client.return_value = mock_db
            mock_doc_ref = MagicMock()
            mock_doc = MagicMock()
            mock_doc.exists = True  # Existing player
            mock_doc.to_dict.return_value = {
                "aliases": ["Phil"],
                "stats": {"total_hands": 10}
            }
            mock_doc_ref.get.return_value = mock_doc
            mock_db.collection.return_value.document.return_value = mock_doc_ref

            FirestoreService._instance = None
            service = FirestoreService()

            # Execute
            result = service.save_player(
                player_name="Phil Ivey",
                aliases=["P. Ivey"],  # New alias
                stats={"hands_played": 5}
            )

            # Assert
            assert result is True
            mock_doc_ref.update.assert_called_once()


class TestJobOperations:
    """Test job tracking operations"""

    def test_update_job_progress_new_job(self):
        """Test creating new job progress document"""
        with patch('backend.api.services.firestore_service.firestore.client') as mock_client, \
             patch('backend.api.services.firestore_service.os.getenv') as mock_getenv, \
             patch('backend.api.services.firestore_service.os.path.exists') as mock_exists, \
             patch('backend.api.services.firestore_service.firebase_admin.get_app'):

            mock_getenv.return_value = "/fake/creds.json"
            mock_exists.return_value = True
            mock_db = MagicMock()
            mock_client.return_value = mock_db
            mock_doc_ref = MagicMock()
            mock_doc = MagicMock()
            mock_doc.exists = False  # New job
            mock_doc_ref.get.return_value = mock_doc
            mock_db.collection.return_value.document.return_value = mock_doc_ref

            FirestoreService._instance = None
            service = FirestoreService()

            # Execute
            result = service.update_job_progress(
                job_id="job_001",
                video_id="video_001",
                status=JobStatus.ANALYZING,
                progress=50.0,
                message="Analyzing..."
            )

            # Assert
            assert result is True
            mock_doc_ref.set.assert_called_once()

    def test_update_job_progress_completed(self):
        """Test updating job when completed"""
        with patch('backend.api.services.firestore_service.firestore.client') as mock_client, \
             patch('backend.api.services.firestore_service.os.getenv') as mock_getenv, \
             patch('backend.api.services.firestore_service.os.path.exists') as mock_exists, \
             patch('backend.api.services.firestore_service.firebase_admin.get_app'), \
             patch('backend.api.services.firestore_service.datetime') as mock_datetime:

            # Mock datetime.utcnow() for duration calculation
            mock_now = datetime(2025, 11, 18, 10, 10, 0)  # 10 minutes after start
            mock_datetime.utcnow.return_value = mock_now

            mock_getenv.return_value = "/fake/creds.json"
            mock_exists.return_value = True
            mock_db = MagicMock()
            mock_client.return_value = mock_db
            mock_doc_ref = MagicMock()
            mock_doc = MagicMock()
            mock_doc.exists = True
            mock_doc.to_dict.return_value = {
                "status": {
                    "started_at": datetime(2025, 11, 18, 10, 0, 0),  # Started 10 min ago
                    "retry_attempts": []
                }
            }
            mock_doc_ref.get.return_value = mock_doc
            mock_db.collection.return_value.document.return_value = mock_doc_ref

            FirestoreService._instance = None
            service = FirestoreService()

            # Execute
            result = service.update_job_progress(
                job_id="job_001",
                video_id="video_001",
                status=JobStatus.COMPLETED,
                progress=100.0,
                message="Completed",
                hands_detected=10
            )

            # Assert
            assert result is True
            # Two update() calls: one for job, one for video status
            assert mock_doc_ref.update.call_count >= 1
            # Check the video status update (last call)
            video_update_data = mock_doc_ref.update.call_args_list[-1][0][0]
            assert video_update_data.get("processing.status") == "completed"
            assert video_update_data.get("processing.progress") == 100.0
            assert video_update_data.get("processing.hands_count") == 10


class TestRetryLogic:
    """Test retry decorator and error handling"""

    @patch('backend.api.services.firestore_service.time.sleep')
    def test_retry_success_after_failure(self, mock_sleep):
        """Test retry succeeds after initial failure"""

        call_count = [0]

        @with_retry(max_attempts=3)
        def flaky_operation():
            call_count[0] += 1
            if call_count[0] < 2:
                raise gcp_exceptions.ServiceUnavailable("Service unavailable")
            return "success"

        result = flaky_operation()
        assert result == "success"
        assert call_count[0] == 2
        mock_sleep.assert_called_once()

    @patch('backend.api.services.firestore_service.time.sleep')
    def test_retry_exhausted(self, mock_sleep):
        """Test retry raises exception after max attempts"""

        @with_retry(max_attempts=3)
        def always_fails():
            raise gcp_exceptions.ServiceUnavailable("Always fails")

        with pytest.raises(gcp_exceptions.ServiceUnavailable):
            always_fails()

        assert mock_sleep.call_count == 3

    @patch('backend.api.services.firestore_service.time.sleep')
    def test_retry_exponential_backoff(self, mock_sleep):
        """Test exponential backoff timing"""

        @with_retry(max_attempts=4, backoff_base=2.0)
        def always_fails():
            raise gcp_exceptions.DeadlineExceeded("Timeout")

        with pytest.raises(gcp_exceptions.DeadlineExceeded):
            always_fails()

        # Check backoff progression: 1s, 2s, 4s
        expected_calls = [call(1.0), call(2.0), call(4.0), call(8.0)]
        mock_sleep.assert_has_calls(expected_calls)

    def test_retry_does_not_retry_other_exceptions(self):
        """Test retry does not retry non-retriable exceptions"""

        call_count = [0]

        @with_retry(max_attempts=3)
        def raises_value_error():
            call_count[0] += 1
            raise ValueError("Invalid value")

        with pytest.raises(ValueError):
            raises_value_error()

        # Should only call once (no retries for ValueError)
        assert call_count[0] == 1


class TestUtilityMethods:
    """Test utility methods"""

    def test_is_enabled_when_disabled(self):
        """Test is_enabled returns False when service disabled"""
        with patch('backend.api.services.firestore_service.os.getenv') as mock_getenv:
            mock_getenv.return_value = None
            FirestoreService._instance = None
            service = FirestoreService()

            assert service.is_enabled() is False

    def test_is_enabled_when_enabled(self):
        """Test is_enabled returns True when service enabled"""
        with patch('backend.api.services.firestore_service.firestore.client') as mock_client, \
             patch('backend.api.services.firestore_service.os.getenv') as mock_getenv, \
             patch('backend.api.services.firestore_service.os.path.exists') as mock_exists, \
             patch('backend.api.services.firestore_service.firebase_admin.get_app'):

            mock_getenv.return_value = "/fake/creds.json"
            mock_exists.return_value = True
            mock_db = MagicMock()
            mock_client.return_value = mock_db

            FirestoreService._instance = None
            service = FirestoreService()

            assert service.is_enabled() is True

    def test_health_check_disabled(self):
        """Test health check when service disabled"""
        with patch('backend.api.services.firestore_service.os.getenv') as mock_getenv:
            mock_getenv.return_value = None
            FirestoreService._instance = None
            service = FirestoreService()

            health = service.health_check()
            assert health["service"] == "firestore"
            assert health["enabled"] is False
            assert health["status"] == "disabled"

    def test_health_check_healthy(self):
        """Test health check when service healthy"""
        with patch('backend.api.services.firestore_service.firestore.client') as mock_client, \
             patch('backend.api.services.firestore_service.os.getenv') as mock_getenv, \
             patch('backend.api.services.firestore_service.os.path.exists') as mock_exists, \
             patch('backend.api.services.firestore_service.firebase_admin.get_app'):

            mock_getenv.return_value = "/fake/creds.json"
            mock_exists.return_value = True
            mock_db = MagicMock()
            mock_client.return_value = mock_db
            mock_doc_ref = MagicMock()
            mock_doc = MagicMock()
            mock_doc.exists = True
            mock_doc_ref.get.return_value = mock_doc
            mock_db.collection.return_value.document.return_value = mock_doc_ref

            FirestoreService._instance = None
            service = FirestoreService()

            health = service.health_check()
            assert health["enabled"] is True
            assert health["status"] == "healthy"


class TestQueryOperations:
    """Test query and search operations"""

    def test_search_hands_by_player(self):
        """Test searching hands by player name"""
        with patch('backend.api.services.firestore_service.firestore.client') as mock_client, \
             patch('backend.api.services.firestore_service.os.getenv') as mock_getenv, \
             patch('backend.api.services.firestore_service.os.path.exists') as mock_exists, \
             patch('backend.api.services.firestore_service.firebase_admin.get_app'):

            mock_getenv.return_value = "/fake/creds.json"
            mock_exists.return_value = True
            mock_db = MagicMock()
            mock_client.return_value = mock_db

            # Mock query results
            mock_docs = []
            for i in range(3):
                mock_doc = MagicMock()
                mock_doc.to_dict.return_value = {
                    "hand_id": f"h_001_{i+1}",
                    "players": [
                        {"name": "Phil Ivey", "is_winner": i == 0},
                        {"name": "Daniel Negreanu", "is_winner": i != 0}
                    ]
                }
                mock_docs.append(mock_doc)

            mock_query = MagicMock()
            mock_query.stream.return_value = iter(mock_docs)
            mock_db.collection.return_value.order_by.return_value.limit.return_value = mock_query

            FirestoreService._instance = None
            service = FirestoreService()

            # Execute
            result = service.search_hands_by_player("Phil Ivey", limit=50)

            # Assert - all hands should contain Phil Ivey
            assert len(result) == 3

    def test_get_recent_videos(self):
        """Test retrieving recent videos"""
        with patch('backend.api.services.firestore_service.firestore.client') as mock_client, \
             patch('backend.api.services.firestore_service.os.getenv') as mock_getenv, \
             patch('backend.api.services.firestore_service.os.path.exists') as mock_exists, \
             patch('backend.api.services.firestore_service.firebase_admin.get_app'):

            mock_getenv.return_value = "/fake/creds.json"
            mock_exists.return_value = True
            mock_db = MagicMock()
            mock_client.return_value = mock_db

            # Mock query results
            mock_docs = []
            for i in range(5):
                mock_doc = MagicMock()
                mock_doc.to_dict.return_value = {
                    "video_id": f"video_{i+1}",
                    "processing": {"status": "COMPLETED"}
                }
                mock_docs.append(mock_doc)

            mock_query = MagicMock()
            mock_query.stream.return_value = iter(mock_docs)
            mock_db.collection.return_value.where.return_value\
                  .order_by.return_value.limit.return_value = mock_query

            FirestoreService._instance = None
            service = FirestoreService()

            # Execute
            result = service.get_recent_videos(limit=10, status_filter="COMPLETED")

            # Assert
            assert len(result) == 5
            assert all(v["processing"]["status"] == "COMPLETED" for v in result)


class TestSingletonGetter:
    """Test singleton getter function"""

    def test_get_firestore_service(self):
        """Test get_firestore_service returns singleton instance"""
        with patch('backend.api.services.firestore_service.os.getenv') as mock_getenv:
            mock_getenv.return_value = None
            FirestoreService._instance = None

            service1 = get_firestore_service()
            service2 = get_firestore_service()

            assert service1 is service2
