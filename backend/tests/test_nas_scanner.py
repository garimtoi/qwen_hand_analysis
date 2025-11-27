"""
Tests for NAS Scanner Service

Tests file scanning and metadata extraction with mock filesystem
"""

import os
import pytest
import tempfile
import json
from pathlib import Path
from unittest.mock import patch, MagicMock

from backend.api.services.nas_scanner import (
    NASScanner,
    FileMetadata,
    get_nas_scanner,
    reset_nas_scanner
)


@pytest.fixture
def temp_video_dir():
    """Create temporary directory with mock video files"""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create directory structure
        base = Path(tmpdir)

        # Create subdirectories
        (base / "2025" / "WSOP" / "day1").mkdir(parents=True)
        (base / "2025" / "WSOP" / "day2").mkdir(parents=True)
        (base / "2024" / "Europe").mkdir(parents=True)

        # Create mock video files
        (base / "2025" / "WSOP" / "day1" / "video1.mp4").write_text("mock video")
        (base / "2025" / "WSOP" / "day1" / "video2.mp4").write_text("mock video")
        (base / "2025" / "WSOP" / "day2" / "video3.mkv").write_text("mock video")
        (base / "2024" / "Europe" / "final_table.mp4").write_text("mock video")

        # Create non-video files (should be ignored)
        (base / "2025" / "WSOP" / "day1" / "notes.txt").write_text("notes")
        (base / "2025" / "WSOP" / "readme.md").write_text("readme")

        yield str(base)


@pytest.fixture
def mock_ffprobe_output():
    """Mock FFprobe JSON output"""
    return {
        "streams": [
            {
                "codec_type": "video",
                "codec_name": "h264",
                "width": 1920,
                "height": 1080,
                "r_frame_rate": "30000/1001"
            }
        ],
        "format": {
            "duration": "3600.5",
            "bit_rate": "5000000"
        }
    }


@pytest.fixture(autouse=True)
def reset_singleton():
    """Reset singleton before each test"""
    reset_nas_scanner()
    yield
    reset_nas_scanner()


class TestNASScanner:
    """Test NAS Scanner"""

    def test_init_default_path(self):
        """Test scanner initialization with default path"""
        scanner = NASScanner()
        assert scanner.base_path == r"\\GGPWSOP\docker\GGPNAs\ARCHIVE"

    def test_init_custom_path(self):
        """Test scanner initialization with custom path"""
        scanner = NASScanner(base_path="/mnt/nas")
        assert scanner.base_path == "/mnt/nas"

    def test_is_video_file(self):
        """Test video file detection"""
        scanner = NASScanner()

        # Valid video files
        assert scanner._is_video_file("video.mp4")
        assert scanner._is_video_file("video.mkv")
        assert scanner._is_video_file("video.avi")
        assert scanner._is_video_file("VIDEO.MP4")  # Case insensitive

        # Invalid files
        assert not scanner._is_video_file("notes.txt")
        assert not scanner._is_video_file("image.jpg")
        assert not scanner._is_video_file("readme.md")

    def test_scan_flat(self, temp_video_dir):
        """Test flat directory scan (no recursion)"""
        scanner = NASScanner(base_path=temp_video_dir)

        scan_path = os.path.join(temp_video_dir, "2025", "WSOP", "day1")
        files = scanner.scan_directory(path=scan_path, recursive=False)

        # Should find 2 video files (video1.mp4, video2.mp4)
        assert len(files) == 2

        # Check metadata
        filenames = {f.filename for f in files}
        assert "video1.mp4" in filenames
        assert "video2.mp4" in filenames

        # Should not include notes.txt
        assert "notes.txt" not in filenames

    def test_scan_recursive(self, temp_video_dir):
        """Test recursive directory scan"""
        scanner = NASScanner(base_path=temp_video_dir)

        files = scanner.scan_directory(path=temp_video_dir, recursive=True)

        # Should find 4 video files total
        assert len(files) == 4

        filenames = {f.filename for f in files}
        assert "video1.mp4" in filenames
        assert "video2.mp4" in filenames
        assert "video3.mkv" in filenames
        assert "final_table.mp4" in filenames

    def test_scan_max_depth(self, temp_video_dir):
        """Test max depth limit"""
        scanner = NASScanner(base_path=temp_video_dir)

        # Max depth 1 - should only scan immediate subdirs
        files = scanner.scan_directory(
            path=temp_video_dir,
            recursive=True,
            max_depth=1
        )

        # Should not reach deep nested files
        assert len(files) == 0  # No files at depth 0 or 1

    def test_extract_metadata_basic(self, temp_video_dir):
        """Test basic metadata extraction"""
        scanner = NASScanner(base_path=temp_video_dir)

        file_path = os.path.join(temp_video_dir, "2025", "WSOP", "day1", "video1.mp4")
        metadata = scanner._extract_metadata(file_path)

        assert metadata is not None
        assert metadata.nas_path == file_path
        assert metadata.filename == "video1.mp4"
        assert metadata.size_bytes > 0

    @patch('subprocess.run')
    def test_extract_video_info_with_ffprobe(self, mock_run, mock_ffprobe_output):
        """Test video info extraction with FFprobe"""
        scanner = NASScanner()
        scanner._ffprobe_available = True

        # Mock subprocess output
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout=json.dumps(mock_ffprobe_output)
        )

        info = scanner.extract_video_info("video.mp4")

        assert info is not None
        assert info['duration_sec'] == 3600.5
        assert info['resolution'] == "1920x1080"
        assert info['codec'] == "h264"
        assert info['fps'] == 29.97  # 30000/1001
        assert info['bitrate_kbps'] == 5000

    def test_extract_video_info_no_ffprobe(self):
        """Test video info extraction when FFprobe is unavailable"""
        scanner = NASScanner()
        scanner._ffprobe_available = False

        info = scanner.extract_video_info("video.mp4")

        assert info is None

    @patch('subprocess.run')
    def test_extract_video_info_ffprobe_error(self, mock_run):
        """Test video info extraction when FFprobe fails"""
        scanner = NASScanner()
        scanner._ffprobe_available = True

        # Mock subprocess error
        mock_run.return_value = MagicMock(returncode=1)

        info = scanner.extract_video_info("video.mp4")

        assert info is None

    def test_scan_nonexistent_directory(self):
        """Test scanning nonexistent directory"""
        scanner = NASScanner()

        with pytest.raises(FileNotFoundError):
            scanner.scan_directory(path="/nonexistent/path")

    def test_generate_file_id(self, temp_video_dir):
        """Test file ID generation"""
        from backend.api.services.ott_file_service import OTTFileService

        service = OTTFileService()

        # Test with NAS path
        nas_path = r"\\GGPWSOP\docker\GGPNAs\ARCHIVE\2025\WSOP\day1\video.mp4"
        file_id = service._generate_file_id(nas_path)

        assert file_id is not None
        assert len(file_id) <= 200
        assert "video" in file_id.lower()


class TestNASScannerSingleton:
    """Test NAS Scanner singleton pattern"""

    def test_singleton_same_instance(self):
        """Test that get_nas_scanner returns same instance"""
        scanner1 = get_nas_scanner()
        scanner2 = get_nas_scanner()

        assert scanner1 is scanner2

    def test_singleton_thread_safe(self):
        """Test thread-safety of singleton"""
        import threading

        instances = []

        def get_instance():
            instances.append(get_nas_scanner())

        threads = [threading.Thread(target=get_instance) for _ in range(10)]

        for t in threads:
            t.start()

        for t in threads:
            t.join()

        # All instances should be the same
        assert len(set(id(i) for i in instances)) == 1

    def test_singleton_reset(self):
        """Test singleton reset for testing"""
        scanner1 = get_nas_scanner()

        reset_nas_scanner()

        scanner2 = get_nas_scanner()

        # Should be different instances after reset
        assert scanner1 is not scanner2


@pytest.mark.asyncio
class TestOTTFileServiceIntegration:
    """Integration tests for OTT File Service with NAS Scanner"""

    async def test_scan_nas_directory_integration(self, temp_video_dir):
        """Test full NAS scan and database save flow"""
        from unittest.mock import AsyncMock
        from backend.api.services.ott_file_service import OTTFileService

        service = OTTFileService()

        # Mock async session
        mock_session = AsyncMock()
        mock_session.commit = AsyncMock()
        mock_session.rollback = AsyncMock()
        mock_session.add = MagicMock()

        # Mock execute result (no existing files)
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute = AsyncMock(return_value=mock_result)

        # Scan directory
        count = await service.scan_nas_directory(
            session=mock_session,
            base_path=temp_video_dir,
            event_id="test-event"
        )

        # Should register 4 files
        assert count == 4

        # Should call session.add 4 times
        assert mock_session.add.call_count == 4

        # Should commit once
        mock_session.commit.assert_called_once()


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
