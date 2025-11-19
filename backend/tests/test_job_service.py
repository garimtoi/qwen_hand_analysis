"""
Unit tests for JobService

Tests coverage:
- Job creation (in-memory + Firestore dual-write)
- Job retrieval (3 read modes)
- Job status updates (dual-write)
- Progress tracking
- Firestore integration
- Consistency verification
- Error handling and fallback
"""

import pytest
import os
from unittest.mock import Mock, MagicMock, patch, call
from datetime import datetime

from backend.api.services.job_service import (
    Job,
    JobService,
    get_job_service
)
from backend.api.schemas import JobStatus
from backend.models.schemas import Hand, Player, WinMethod


@pytest.fixture(autouse=True)
def reset_job_service_singleton():
    """Reset JobService singleton between tests to prevent state leakage"""
    import backend.api.services.job_service as job_service_module
    job_service_module._job_service = None
    yield
    job_service_module._job_service = None


class TestJobClass:
    """Test Job class"""

    def test_job_initialization(self):
        """Test Job object initialization"""
        job = Job(
            job_id="job_001",
            video_id="video_001",
            video_path="/test.mp4",
            tournament_id="WSOP2024",
            day=7,
            table_no=3,
            use_refinement=True,
            expected_hands=10
        )

        assert job.job_id == "job_001"
        assert job.video_id == "video_001"
        assert job.status == JobStatus.PENDING
        assert job.progress == 0.0
        assert job.current_step == "Initializing..."
        assert job.tournament_id == "WSOP2024"

    def test_job_to_dict(self):
        """Test Job object serialization to dictionary"""
        job = Job(
            job_id="job_001",
            video_id="video_001",
            video_path="/test.mp4"
        )
        job.status = JobStatus.ANALYZING
        job.progress = 50.0
        job.hands_detected = 3

        result = job.to_dict()

        assert result["job_id"] == "job_001"
        assert result["status"] == "analyzing"
        assert result["progress"] == 50.0
        assert result["hands_detected"] == 3


class TestJobServiceInitialization:
    """Test JobService initialization"""

    def test_initialization_firestore_disabled(self):
        """Test initialization with Firestore disabled"""
        with patch.dict('os.environ', {'ENABLE_FIRESTORE': 'false'}):
            service = JobService()
            assert service._firestore_enabled is False
            assert service._firestore_priority is False

    def test_initialization_firestore_enabled_dual_write(self):
        """Test initialization with Firestore dual-write mode"""
        with patch.dict('os.environ', {
            'ENABLE_FIRESTORE': 'true',
            'FIRESTORE_PRIORITY': 'false'
        }):
            service = JobService()
            assert service._firestore_enabled is True
            assert service._firestore_priority is False

    def test_initialization_firestore_priority_mode(self):
        """Test initialization with Firestore priority mode"""
        with patch.dict('os.environ', {
            'ENABLE_FIRESTORE': 'true',
            'FIRESTORE_PRIORITY': 'true'
        }):
            service = JobService()
            assert service._firestore_enabled is True
            assert service._firestore_priority is True

    def test_initialization_firestore_priority_without_enable(self):
        """Test FIRESTORE_PRIORITY is ignored when ENABLE_FIRESTORE is false"""
        with patch.dict('os.environ', {
            'ENABLE_FIRESTORE': 'false',
            'FIRESTORE_PRIORITY': 'true'
        }):
            service = JobService()
            assert service._firestore_enabled is False
            assert service._firestore_priority is True  # Set but ignored


class TestCreateJob:
    """Test job creation"""

    def test_create_job_in_memory_only(self):
        """Test job creation in-memory only (Firestore disabled)"""
        with patch.dict('os.environ', {'ENABLE_FIRESTORE': 'false'}):
            service = JobService()

            job = service.create_job(
                video_path="/test.mp4",
                tournament_id="WSOP2024",
                day=7,
                table_no=3
            )

            assert job is not None
            assert job.job_id.startswith("job_")
            assert job.video_id.startswith("video_")
            assert job.video_path == "/test.mp4"
            assert job.tournament_id == "WSOP2024"
            assert job in service.get_all_jobs()

    @patch('backend.api.services.job_service.os.path.getsize')
    @patch('backend.api.services.job_service.os.path.exists')
    def test_create_job_dual_write_success(self, mock_exists, mock_getsize):
        """Test job creation with successful Firestore dual-write"""
        mock_exists.return_value = True
        mock_getsize.return_value = 52428800  # 50 MB

        with patch.dict('os.environ', {'ENABLE_FIRESTORE': 'true'}):
            with patch('backend.api.services.firestore_service.get_firestore_service') as mock_get_fs:
                mock_firestore = MagicMock()
                mock_firestore.create_video.return_value = True
                mock_firestore.is_enabled.return_value = True
                mock_get_fs.return_value = mock_firestore

                service = JobService()
                job = service.create_job(
                    video_path="/test.mp4",
                    tournament_id="WSOP2024",
                    day=7,
                    table_no=3
                )

                # Assert in-memory job created
                assert job is not None
                assert job.video_path == "/test.mp4"

                # Assert Firestore was called
                mock_firestore.create_video.assert_called_once()
                call_args = mock_firestore.create_video.call_args
                assert call_args[1]["video_id"] == job.video_id
                assert call_args[1]["tournament_id"] == "WSOP2024"

    @patch('backend.api.services.job_service.os.path.getsize')
    @patch('backend.api.services.job_service.os.path.exists')
    def test_create_job_dual_write_firestore_fails(self, mock_exists, mock_getsize):
        """Test job creation falls back to in-memory when Firestore fails"""
        mock_exists.return_value = True
        mock_getsize.return_value = 52428800

        with patch.dict('os.environ', {'ENABLE_FIRESTORE': 'true'}):
            with patch('backend.api.services.firestore_service.get_firestore_service') as mock_get_fs:
                mock_firestore = MagicMock()
                mock_firestore.create_video.side_effect = Exception("Firestore error")
                mock_firestore.is_enabled.return_value = True
                mock_get_fs.return_value = mock_firestore

                service = JobService()
                job = service.create_job(
                    video_path="/test.mp4"
                )

                # Assert in-memory job still created (fallback successful)
                assert job is not None
                assert job.video_path == "/test.mp4"
                assert job in service.get_all_jobs()


class TestGetJob:
    """Test job retrieval with different read modes"""

    def test_get_job_in_memory_only(self):
        """Test get_job in in-memory only mode"""
        with patch.dict('os.environ', {'ENABLE_FIRESTORE': 'false'}):
            service = JobService()

            # Create job
            job = service.create_job(video_path="/test.mp4")

            # Retrieve job
            retrieved = service.get_job(job.job_id)

            assert retrieved is not None
            assert retrieved.job_id == job.job_id
            assert retrieved is job  # Same object

    def test_get_job_dual_write_in_memory_read(self):
        """Test get_job with dual-write but in-memory read priority"""
        with patch.dict('os.environ', {
            'ENABLE_FIRESTORE': 'true',
            'FIRESTORE_PRIORITY': 'false'
        }), patch('backend.api.services.firestore_service.get_firestore_service') as mock_get_fs, \
           patch('backend.api.services.job_service.os.path.exists') as mock_exists:

            mock_exists.return_value = True
            mock_firestore = MagicMock()
            mock_firestore.create_video.return_value = True
            mock_firestore.is_enabled.return_value = True
            mock_get_fs.return_value = mock_firestore

            service = JobService()

            # Create job (writes to both)
            job = service.create_job(video_path="/test.mp4")

            # Retrieve job (should read from in-memory)
            retrieved = service.get_job(job.job_id)

            assert retrieved is not None
            assert retrieved.job_id == job.job_id

            # Firestore.get_video should NOT be called (in-memory read)
            mock_firestore.get_video.assert_not_called()

    @patch('backend.api.services.job_service.os.path.exists')
    def test_get_job_firestore_priority_success(self, mock_exists):
        """Test get_job with Firestore-priority read mode"""
        mock_exists.return_value = True

        with patch.dict('os.environ', {
            'ENABLE_FIRESTORE': 'true',
            'FIRESTORE_PRIORITY': 'true'
        }), patch('backend.api.services.firestore_service.get_firestore_service') as mock_get_fs:

            mock_firestore = MagicMock()
            mock_firestore.create_video.return_value = True
            mock_firestore.is_enabled.return_value = True

            # Mock Firestore video document
            mock_firestore.get_video.return_value = {
                "video_id": "video_001",
                "upload_path": "/test.mp4",
                "tournament": {
                    "id": "WSOP2024",
                    "day": 7,
                    "table_no": 3
                },
                "processing": {
                    "status": "ANALYZING",
                    "progress": 75.0,
                    "current_step": "Processing hands...",
                    "hands_count": 5
                },
                "created_at": datetime(2025, 11, 18, 10, 30, 0)
            }
            mock_get_fs.return_value = mock_firestore

            service = JobService()

            # Create job
            job = service.create_job(video_path="/test.mp4")

            # Retrieve job (should read from Firestore first)
            retrieved = service.get_job(job.job_id)

            assert retrieved is not None
            # Firestore should be queried
            mock_firestore.get_video.assert_called_once_with(job.video_id)
            # Should have Firestore data
            assert retrieved.progress == 75.0
            assert retrieved.hands_detected == 5

    @patch('backend.api.services.job_service.os.path.exists')
    def test_get_job_firestore_priority_fallback(self, mock_exists):
        """Test get_job falls back to in-memory when Firestore read fails"""
        mock_exists.return_value = True

        with patch.dict('os.environ', {
            'ENABLE_FIRESTORE': 'true',
            'FIRESTORE_PRIORITY': 'true'
        }), patch('backend.api.services.firestore_service.get_firestore_service') as mock_get_fs:

            mock_firestore = MagicMock()
            mock_firestore.create_video.return_value = True
            mock_firestore.is_enabled.return_value = True
            mock_firestore.get_video.side_effect = Exception("Firestore read error")
            mock_get_fs.return_value = mock_firestore

            service = JobService()

            # Create job
            job = service.create_job(video_path="/test.mp4")
            job.progress = 50.0  # Update in-memory

            # Retrieve job (Firestore fails, should fallback to in-memory)
            retrieved = service.get_job(job.job_id)

            assert retrieved is not None
            assert retrieved.job_id == job.job_id
            assert retrieved.progress == 50.0  # In-memory value

    def test_get_job_not_found(self):
        """Test get_job returns None for nonexistent job"""
        with patch.dict('os.environ', {'ENABLE_FIRESTORE': 'false'}):
            service = JobService()

            retrieved = service.get_job("nonexistent_job")

            assert retrieved is None


class TestUpdateProgress:
    """Test progress update operations"""

    def test_update_progress_in_memory_only(self):
        """Test update_progress in in-memory only mode"""
        with patch.dict('os.environ', {'ENABLE_FIRESTORE': 'false'}):
            service = JobService()

            job = service.create_job(video_path="/test.mp4")

            # Update progress
            service.update_progress(
                job_id=job.job_id,
                message="Analyzing video...",
                progress=50.0,
                hands_detected=3
            )

            # Verify update
            updated_job = service.get_job(job.job_id)
            assert updated_job.current_step == "Analyzing video..."
            assert updated_job.progress == 50.0
            assert updated_job.hands_detected == 3

    @patch('backend.api.services.job_service.os.path.exists')
    def test_update_progress_dual_write(self, mock_exists):
        """Test update_progress writes to both in-memory and Firestore"""
        mock_exists.return_value = True

        with patch.dict('os.environ', {'ENABLE_FIRESTORE': 'true'}):
            with patch('backend.api.services.firestore_service.get_firestore_service') as mock_get_fs:
                mock_firestore = MagicMock()
                mock_firestore.create_video.return_value = True
                mock_firestore.is_enabled.return_value = True
                mock_firestore.update_job_progress.return_value = True
                mock_get_fs.return_value = mock_firestore

                service = JobService()
                job = service.create_job(video_path="/test.mp4")

                # Update progress
                service.update_progress(
                    job_id=job.job_id,
                    message="Processing...",
                    progress=60.0,
                    hands_detected=5
                )

                # Verify in-memory update
                assert job.progress == 60.0
                assert job.hands_detected == 5

                # Verify Firestore update called
                mock_firestore.update_job_progress.assert_called_once()
                call_args = mock_firestore.update_job_progress.call_args[1]
                assert call_args["progress"] == 60.0
                assert call_args["hands_detected"] == 5

    @patch('backend.api.services.job_service.os.path.exists')
    def test_update_progress_firestore_fails_continues(self, mock_exists):
        """Test update_progress continues when Firestore fails"""
        mock_exists.return_value = True

        with patch.dict('os.environ', {'ENABLE_FIRESTORE': 'true'}):
            with patch('backend.api.services.firestore_service.get_firestore_service') as mock_get_fs:
                mock_firestore = MagicMock()
                mock_firestore.create_video.return_value = True
                mock_firestore.is_enabled.return_value = True
                mock_firestore.update_job_progress.side_effect = Exception("Firestore error")
                mock_get_fs.return_value = mock_firestore

                service = JobService()
                job = service.create_job(video_path="/test.mp4")

                # Update progress (should not raise exception)
                service.update_progress(
                    job_id=job.job_id,
                    message="Processing...",
                    progress=60.0
                )

                # Verify in-memory update succeeded
                assert job.progress == 60.0


class TestStartJob:
    """Test job start operations"""

    def test_start_job_in_memory(self):
        """Test start_job updates status in-memory"""
        with patch.dict('os.environ', {'ENABLE_FIRESTORE': 'false'}):
            service = JobService()
            job = service.create_job(video_path="/test.mp4")

            service.start_job(job.job_id)

            assert job.status == JobStatus.ANALYZING
            assert job.started_at is not None
            assert job.started_at.endswith("Z")  # ISO format with Z

    @patch('backend.api.services.job_service.os.path.exists')
    def test_start_job_dual_write(self, mock_exists):
        """Test start_job writes to both storages"""
        mock_exists.return_value = True

        with patch.dict('os.environ', {'ENABLE_FIRESTORE': 'true'}):
            with patch('backend.api.services.firestore_service.get_firestore_service') as mock_get_fs:
                mock_firestore = MagicMock()
                mock_firestore.create_video.return_value = True
                mock_firestore.is_enabled.return_value = True
                mock_firestore.update_video_status.return_value = True
                mock_get_fs.return_value = mock_firestore

                service = JobService()
                job = service.create_job(video_path="/test.mp4")

                service.start_job(job.job_id)

                # Verify Firestore called
                mock_firestore.update_video_status.assert_called_once()
                call_args = mock_firestore.update_video_status.call_args[1]
                assert call_args["status"] == "ANALYZING"


class TestCompleteJob:
    """Test job completion operations"""

    def test_complete_job_in_memory(self, mock_hands):
        """Test complete_job updates status and hands in-memory"""
        with patch.dict('os.environ', {'ENABLE_FIRESTORE': 'false'}):
            service = JobService()
            job = service.create_job(video_path="/test.mp4")

            service.complete_job(job.job_id, hands=mock_hands)

            assert job.status == JobStatus.COMPLETED
            assert job.progress == 100.0
            assert job.current_step == "Completed"
            assert len(job.hands) == 3
            assert job.hands_detected == 3
            assert job.completed_at is not None

    @patch('backend.api.services.job_service.os.path.exists')
    def test_complete_job_dual_write(self, mock_exists, mock_hands):
        """Test complete_job writes to both storages including batch hands"""
        mock_exists.return_value = True

        with patch.dict('os.environ', {'ENABLE_FIRESTORE': 'true'}):
            with patch('backend.api.services.firestore_service.get_firestore_service') as mock_get_fs:
                mock_firestore = MagicMock()
                mock_firestore.create_video.return_value = True
                mock_firestore.is_enabled.return_value = True
                mock_firestore.update_video_status.return_value = True
                mock_firestore.batch_save_hands.return_value = True
                mock_get_fs.return_value = mock_firestore

                service = JobService()
                job = service.create_job(video_path="/test.mp4")

                service.complete_job(job.job_id, hands=mock_hands)

                # Verify Firestore status update
                mock_firestore.update_video_status.assert_called_once()
                status_args = mock_firestore.update_video_status.call_args[1]
                assert status_args["status"] == "COMPLETED"
                assert status_args["hands_count"] == 3

                # Verify batch hands save
                mock_firestore.batch_save_hands.assert_called_once()
                hands_args = mock_firestore.batch_save_hands.call_args[1]
                assert hands_args["video_id"] == job.video_id
                assert len(hands_args["hands"]) == 3

    @patch('backend.api.services.job_service.os.path.exists')
    def test_complete_job_firestore_fails_continues(self, mock_exists, mock_hands):
        """Test complete_job continues when Firestore fails"""
        mock_exists.return_value = True

        with patch.dict('os.environ', {'ENABLE_FIRESTORE': 'true'}):
            with patch('backend.api.services.firestore_service.get_firestore_service') as mock_get_fs:
                mock_firestore = MagicMock()
                mock_firestore.create_video.return_value = True
                mock_firestore.is_enabled.return_value = True
                mock_firestore.update_video_status.side_effect = Exception("Firestore error")
                mock_get_fs.return_value = mock_firestore

                service = JobService()
                job = service.create_job(video_path="/test.mp4")

                # Should not raise exception
                service.complete_job(job.job_id, hands=mock_hands)

                # Verify in-memory update succeeded
                assert job.status == JobStatus.COMPLETED
                assert len(job.hands) == 3


class TestFailJob:
    """Test job failure operations"""

    def test_fail_job_in_memory(self):
        """Test fail_job updates status and error in-memory"""
        with patch.dict('os.environ', {'ENABLE_FIRESTORE': 'false'}):
            service = JobService()
            job = service.create_job(video_path="/test.mp4")

            service.fail_job(job.job_id, error="Video processing failed")

            assert job.status == JobStatus.FAILED
            assert job.error == "Video processing failed"
            assert job.completed_at is not None

    @patch('backend.api.services.job_service.os.path.exists')
    def test_fail_job_dual_write(self, mock_exists):
        """Test fail_job writes to both storages"""
        mock_exists.return_value = True

        with patch.dict('os.environ', {'ENABLE_FIRESTORE': 'true'}):
            with patch('backend.api.services.firestore_service.get_firestore_service') as mock_get_fs:
                mock_firestore = MagicMock()
                mock_firestore.create_video.return_value = True
                mock_firestore.is_enabled.return_value = True
                mock_firestore.update_video_status.return_value = True
                mock_get_fs.return_value = mock_firestore

                service = JobService()
                job = service.create_job(video_path="/test.mp4")

                service.fail_job(job.job_id, error="Analysis failed")

                # Verify Firestore called with error
                mock_firestore.update_video_status.assert_called_once()
                call_args = mock_firestore.update_video_status.call_args[1]
                assert call_args["status"] == "FAILED"
                assert call_args["error"] == "Analysis failed"


class TestConsistencyVerification:
    """Test consistency verification between Firestore and in-memory"""

    @patch('backend.api.services.job_service.os.path.exists')
    def test_verify_consistency_logs_warnings(self, mock_exists):
        """Test _verify_consistency logs warnings for mismatches"""
        mock_exists.return_value = True

        with patch.dict('os.environ', {
            'ENABLE_FIRESTORE': 'true',
            'FIRESTORE_PRIORITY': 'true'
        }), patch('backend.api.services.firestore_service.get_firestore_service') as mock_get_fs, \
           patch('backend.api.services.job_service.logger') as mock_logger:

            mock_firestore = MagicMock()
            mock_firestore.create_video.return_value = True
            mock_firestore.is_enabled.return_value = True

            # Mock Firestore returning different data
            mock_firestore.get_video.return_value = {
                "video_id": "video_001",
                "upload_path": "/test.mp4",
                "processing": {
                    "status": "COMPLETED",  # Different status
                    "progress": 100.0,      # Different progress
                    "current_step": "Done",
                    "hands_count": 10       # Different hands count
                }
            }
            mock_get_fs.return_value = mock_firestore

            service = JobService()
            job = service.create_job(video_path="/test.mp4")

            # Set different in-memory values
            job.status = JobStatus.ANALYZING
            job.progress = 50.0
            job.hands_detected = 5

            # Retrieve job (triggers consistency check)
            retrieved = service.get_job(job.job_id)

            # Verify warning was logged
            assert mock_logger.warning.called
            warning_message = mock_logger.warning.call_args[0][0]
            assert "CONSISTENCY" in warning_message
            assert "inconsistencies found" in warning_message

    @patch('backend.api.services.job_service.os.path.exists')
    def test_verify_consistency_no_warnings_when_consistent(self, mock_exists):
        """Test _verify_consistency does not log when data is consistent"""
        mock_exists.return_value = True

        with patch.dict('os.environ', {
            'ENABLE_FIRESTORE': 'true',
            'FIRESTORE_PRIORITY': 'true'
        }), patch('backend.api.services.firestore_service.get_firestore_service') as mock_get_fs, \
           patch('backend.api.services.job_service.logger') as mock_logger:

            mock_firestore = MagicMock()
            mock_firestore.create_video.return_value = True
            mock_firestore.is_enabled.return_value = True

            # Mock Firestore returning same data
            mock_firestore.get_video.return_value = {
                "video_id": "video_001",
                "upload_path": "/test.mp4",
                "processing": {
                    "status": "ANALYZING",
                    "progress": 50.0,
                    "current_step": "Processing...",
                    "hands_count": 5
                }
            }
            mock_get_fs.return_value = mock_firestore

            service = JobService()
            job = service.create_job(video_path="/test.mp4")

            # Set same in-memory values
            job.status = JobStatus.ANALYZING
            job.progress = 50.0
            job.hands_detected = 5

            # Retrieve job (triggers consistency check)
            retrieved = service.get_job(job.job_id)

            # Verify NO warning was logged (data is consistent)
            warning_calls = [
                call for call in mock_logger.warning.call_args_list
                if "CONSISTENCY" in str(call)
            ]
            assert len(warning_calls) == 0


class TestConversionHelpers:
    """Test conversion helper methods"""

    def test_firestore_to_job_conversion(self, mock_firestore_video_doc):
        """Test _firestore_to_job converts Firestore doc to Job object"""
        with patch.dict('os.environ', {'ENABLE_FIRESTORE': 'false'}):
            service = JobService()

            job = service._firestore_to_job(
                firestore_video=mock_firestore_video_doc,
                job_id="job_test_001"
            )

            assert job.job_id == "job_test_001"
            assert job.video_id == "video_test_001"
            assert job.video_path == "/uploads/test_video.mp4"
            assert job.tournament_id == "WSOP2024"
            assert job.day == 7
            assert job.table_no == 3
            assert job.status == JobStatus.ANALYZING
            assert job.progress == 50.0
            assert job.hands_detected == 3

    def test_job_to_firestore_conversion(self):
        """Test _job_to_firestore converts Job object to Firestore format"""
        with patch.dict('os.environ', {'ENABLE_FIRESTORE': 'false'}):
            service = JobService()

            job = Job(
                job_id="job_001",
                video_id="video_001",
                video_path="/test.mp4",
                tournament_id="WSOP2024",
                day=7,
                table_no=3
            )
            job.status = JobStatus.ANALYZING
            job.progress = 75.0
            job.current_step = "Processing..."
            job.hands_detected = 5
            job.error = None

            firestore_doc = service._job_to_firestore(job)

            assert firestore_doc["video_id"] == "video_001"
            assert firestore_doc["upload_path"] == "/test.mp4"
            assert firestore_doc["tournament"]["id"] == "WSOP2024"
            assert firestore_doc["processing"]["status"] == "ANALYZING"
            assert firestore_doc["processing"]["progress"] == 75.0
            assert firestore_doc["processing"]["hands_count"] == 5

    def test_job_to_firestore_status_mapping(self):
        """Test _job_to_firestore correctly maps JobStatus enum"""
        with patch.dict('os.environ', {'ENABLE_FIRESTORE': 'false'}):
            service = JobService()

            test_cases = [
                (JobStatus.PENDING, "UPLOADED"),
                (JobStatus.UPLOADING, "UPLOADED"),
                (JobStatus.ANALYZING, "ANALYZING"),
                (JobStatus.REFINING, "ANALYZING"),
                (JobStatus.COMPLETED, "COMPLETED"),
                (JobStatus.FAILED, "FAILED"),
            ]

            for job_status, expected_firestore_status in test_cases:
                job = Job(
                    job_id="job_001",
                    video_id="video_001",
                    video_path="/test.mp4"
                )
                job.status = job_status

                firestore_doc = service._job_to_firestore(job)

                assert firestore_doc["processing"]["status"] == expected_firestore_status


class TestGetAllJobs:
    """Test get_all_jobs operation"""

    def test_get_all_jobs_empty(self):
        """Test get_all_jobs returns empty list when no jobs"""
        with patch.dict('os.environ', {'ENABLE_FIRESTORE': 'false'}):
            service = JobService()

            jobs = service.get_all_jobs()

            assert jobs == []

    def test_get_all_jobs_multiple(self):
        """Test get_all_jobs returns all created jobs"""
        with patch.dict('os.environ', {'ENABLE_FIRESTORE': 'false'}):
            service = JobService()

            # Create multiple jobs
            job1 = service.create_job(video_path="/test1.mp4")
            job2 = service.create_job(video_path="/test2.mp4")
            job3 = service.create_job(video_path="/test3.mp4")

            jobs = service.get_all_jobs()

            assert len(jobs) == 3
            assert job1 in jobs
            assert job2 in jobs
            assert job3 in jobs


class TestSingletonGetter:
    """Test singleton getter function"""

    def test_get_job_service_singleton(self):
        """Test get_job_service returns singleton instance"""
        with patch.dict('os.environ', {'ENABLE_FIRESTORE': 'false'}):
            service1 = get_job_service()
            service2 = get_job_service()

            assert service1 is service2

    def test_get_job_service_with_firestore(self):
        """Test get_job_service with Firestore enabled"""
        with patch.dict('os.environ', {'ENABLE_FIRESTORE': 'true'}):
            with patch('backend.api.services.firestore_service.get_firestore_service') as mock_get_fs:
                mock_firestore = MagicMock()
                mock_firestore.is_enabled.return_value = True
                mock_get_fs.return_value = mock_firestore

                service = get_job_service()

                assert service._firestore_enabled is True
