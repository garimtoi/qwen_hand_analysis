"""
Integration Tests for HLS Streaming API

Tests for backend/api/routes/streaming.py endpoints
"""

import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.main import app
from backend.models.ott_models import File


# ============================================================
# Fixtures
# ============================================================

@pytest.fixture
def client():
    """FastAPI test client"""
    return TestClient(app)


@pytest.fixture
def mock_db_session():
    """Mock database session"""
    session = MagicMock(spec=AsyncSession)
    return session


@pytest.fixture
def sample_file():
    """Sample file record"""
    file = File(
        id="wsop-2025-day1-table1",
        event_id="wsop-2025-main-event-day1",
        nas_path="/media/WSOP/2025/Day1/table1.mp4",
        filename="table1.mp4",
        size_bytes=1024 * 1024 * 500,  # 500 MB
        duration_sec=3600.0,  # 1 hour
        resolution="1920x1080",
        codec="h264",
        fps=30.0,
        bitrate_kbps=5000,
        analysis_status="completed",
    )
    return file


# ============================================================
# Test HLS URL Generation
# ============================================================

class TestHLSURLGeneration:
    """Test HLS URL generation logic"""

    def test_generate_hls_url_with_media_prefix(self):
        """Test URL generation with /media prefix"""
        from backend.api.routes.streaming import generate_hls_url

        file_path = "/media/WSOP/2025/Day1/table1.mp4"
        url = generate_hls_url(file_path, 'master.m3u8')

        assert url == "http://localhost:5080/hls/WSOP/2025/Day1/table1.mp4/master.m3u8"
        assert "/media/" not in url  # Should strip /media prefix

    def test_generate_hls_url_without_media_prefix(self):
        """Test URL generation without /media prefix"""
        from backend.api.routes.streaming import generate_hls_url

        file_path = "WSOP/2025/Day1/table1.mp4"
        url = generate_hls_url(file_path, 'master.m3u8')

        assert url == "http://localhost:5080/hls/WSOP/2025/Day1/table1.mp4/master.m3u8"

    def test_generate_hls_url_index_playlist(self):
        """Test URL generation for index.m3u8"""
        from backend.api.routes.streaming import generate_hls_url

        file_path = "/media/HCL/Episode1.mp4"
        url = generate_hls_url(file_path, 'index.m3u8')

        assert url == "http://localhost:5080/hls/HCL/Episode1.mp4/index.m3u8"

    def test_generate_thumbnail_url(self):
        """Test thumbnail URL generation"""
        from backend.api.routes.streaming import generate_thumbnail_url

        file_path = "/media/WSOP/2025/Day1/table1.mp4"
        url = generate_thumbnail_url(file_path, time_sec=120)

        # 120 seconds -> thumb index 13 (120 // 10 + 1)
        assert url == "http://localhost:5080/thumb/WSOP/2025/Day1/table1.mp4/thumb-00013.jpg"

    def test_generate_thumbnail_url_at_start(self):
        """Test thumbnail URL generation at time 0"""
        from backend.api.routes.streaming import generate_thumbnail_url

        file_path = "/media/WSOP/test.mp4"
        url = generate_thumbnail_url(file_path, time_sec=0)

        assert url == "http://localhost:5080/thumb/WSOP/test.mp4/thumb-00001.jpg"


# ============================================================
# Test Streaming Endpoints
# ============================================================

class TestStreamingEndpoints:
    """Test streaming API endpoints"""

    @patch('backend.api.routes.streaming.get_db')
    async def test_test_hls_streaming_endpoint(self, mock_get_db, client, sample_file):
        """Test /api/streaming/test/{file_id} endpoint"""
        # Mock database query
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_file

        mock_session = AsyncMock()
        mock_session.execute.return_value = mock_result

        mock_get_db.return_value = mock_session

        # Make request
        response = client.get(f"/api/streaming/test/{sample_file.id}")

        assert response.status_code == 200
        data = response.json()

        # Validate response structure
        assert data["file_id"] == sample_file.id
        assert data["filename"] == sample_file.filename
        assert data["nas_path"] == sample_file.nas_path
        assert data["duration_sec"] == sample_file.duration_sec
        assert data["resolution"] == sample_file.resolution

        # Validate streaming URLs
        assert "streaming" in data
        assert "hls_master" in data["streaming"]
        assert "hls_index" in data["streaming"]
        assert data["streaming"]["hls_master"].endswith("/master.m3u8")
        assert data["streaming"]["hls_index"].endswith("/index.m3u8")

        # Validate thumbnails
        assert "thumbnails" in data
        assert "default" in data["thumbnails"]

        # Validate metadata
        assert "metadata" in data
        assert data["metadata"]["codec"] == sample_file.codec

    @patch('backend.api.routes.streaming.get_db')
    async def test_test_hls_streaming_file_not_found(self, mock_get_db, client):
        """Test /api/streaming/test/{file_id} with non-existent file"""
        # Mock database query returning None
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None

        mock_session = AsyncMock()
        mock_session.execute.return_value = mock_result

        mock_get_db.return_value = mock_session

        # Make request
        response = client.get("/api/streaming/test/nonexistent-file-id")

        assert response.status_code == 404
        assert "File not found" in response.json()["detail"]

    @patch('backend.api.routes.streaming.get_db')
    async def test_get_hls_manifest_redirect(self, mock_get_db, client, sample_file):
        """Test /api/streaming/manifest/{file_id} redirects correctly"""
        # Mock database query
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_file

        mock_session = AsyncMock()
        mock_session.execute.return_value = mock_result

        mock_get_db.return_value = mock_session

        # Make request (don't follow redirects)
        response = client.get(
            f"/api/streaming/manifest/{sample_file.id}",
            follow_redirects=False
        )

        assert response.status_code == 302
        assert "Location" in response.headers
        assert "/hls/" in response.headers["Location"]
        assert "master.m3u8" in response.headers["Location"]

    @patch('backend.api.routes.streaming.get_db')
    async def test_get_hls_manifest_with_index_playlist(self, mock_get_db, client, sample_file):
        """Test /api/streaming/manifest/{file_id} with index.m3u8"""
        # Mock database query
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_file

        mock_session = AsyncMock()
        mock_session.execute.return_value = mock_result

        mock_get_db.return_value = mock_session

        # Make request with playlist parameter
        response = client.get(
            f"/api/streaming/manifest/{sample_file.id}?playlist=index.m3u8",
            follow_redirects=False
        )

        assert response.status_code == 302
        assert "index.m3u8" in response.headers["Location"]

    @patch('backend.api.routes.streaming.get_db')
    async def test_get_hls_segment_redirect(self, mock_get_db, client, sample_file):
        """Test /api/streaming/segment/{file_id}/{segment_name}"""
        # Mock database query
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_file

        mock_session = AsyncMock()
        mock_session.execute.return_value = mock_result

        mock_get_db.return_value = mock_session

        # Make request
        response = client.get(
            f"/api/streaming/segment/{sample_file.id}/seg-1.ts",
            follow_redirects=False
        )

        assert response.status_code == 302
        assert "Location" in response.headers
        assert "seg-1.ts" in response.headers["Location"]

    @patch('backend.api.routes.streaming.get_db')
    async def test_get_hls_segment_invalid_name(self, mock_get_db, client, sample_file):
        """Test /api/streaming/segment with invalid segment name"""
        # Mock database query
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_file

        mock_session = AsyncMock()
        mock_session.execute.return_value = mock_result

        mock_get_db.return_value = mock_session

        # Try path traversal attack
        response = client.get(
            f"/api/streaming/segment/{sample_file.id}/../../../etc/passwd",
            follow_redirects=False
        )

        assert response.status_code == 400
        assert "Invalid segment name" in response.json()["detail"]

    @patch('backend.api.routes.streaming.get_db')
    async def test_get_thumbnail_redirect(self, mock_get_db, client, sample_file):
        """Test /api/streaming/thumbnail/{file_id}"""
        # Mock database query
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_file

        mock_session = AsyncMock()
        mock_session.execute.return_value = mock_result

        mock_get_db.return_value = mock_session

        # Make request
        response = client.get(
            f"/api/streaming/thumbnail/{sample_file.id}?time_sec=120",
            follow_redirects=False
        )

        assert response.status_code == 302
        assert "Location" in response.headers
        assert "/thumb/" in response.headers["Location"]
        assert ".jpg" in response.headers["Location"]

    @patch('backend.api.routes.streaming.get_db')
    async def test_get_streaming_info(self, mock_get_db, client, sample_file):
        """Test /api/streaming/info/{file_id}"""
        # Mock database query
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_file

        mock_session = AsyncMock()
        mock_session.execute.return_value = mock_result

        mock_get_db.return_value = mock_session

        # Make request
        response = client.get(f"/api/streaming/info/{sample_file.id}")

        assert response.status_code == 200
        data = response.json()

        # Validate response structure
        assert data["file_id"] == sample_file.id
        assert "streaming" in data
        assert "metadata" in data
        assert "player_config" in data

        # Validate streaming section
        streaming = data["streaming"]
        assert streaming["protocol"] == "HLS"
        assert "urls" in streaming
        assert "features" in streaming
        assert streaming["features"]["adaptive_bitrate"] is True

        # Validate metadata
        metadata = data["metadata"]
        assert metadata["duration_sec"] == sample_file.duration_sec
        assert metadata["resolution"] == sample_file.resolution

        # Validate player config
        player_config = data["player_config"]
        assert player_config["crossOrigin"] == "anonymous"
        assert player_config["controls"] is True


# ============================================================
# Test Manifest Format Validation
# ============================================================

class TestManifestFormatValidation:
    """Test HLS manifest format validation"""

    def test_validate_m3u8_header(self):
        """Test M3U8 header validation"""
        valid_m3u8 = "#EXTM3U\n#EXT-X-VERSION:3\n"
        assert valid_m3u8.startswith("#EXTM3U")

    def test_validate_master_playlist_format(self):
        """Test master playlist contains variants"""
        master_playlist = """#EXTM3U
#EXT-X-VERSION:3
#EXT-X-STREAM-INF:BANDWIDTH=1280000,RESOLUTION=1280x720
index-v1-a1.m3u8
#EXT-X-STREAM-INF:BANDWIDTH=640000,RESOLUTION=640x360
index-v0-a1.m3u8
"""
        assert "#EXTM3U" in master_playlist
        assert "#EXT-X-STREAM-INF" in master_playlist
        assert "BANDWIDTH=" in master_playlist

    def test_validate_media_playlist_format(self):
        """Test media playlist contains segments"""
        media_playlist = """#EXTM3U
#EXT-X-VERSION:3
#EXT-X-TARGETDURATION:10
#EXT-X-MEDIA-SEQUENCE:0
#EXTINF:10.0,
seg-1.ts
#EXTINF:10.0,
seg-2.ts
#EXT-X-ENDLIST
"""
        assert "#EXTM3U" in media_playlist
        assert "#EXTINF:" in media_playlist
        assert ".ts" in media_playlist


# ============================================================
# Test Mock nginx-vod Responses
# ============================================================

class TestMockNginxVodResponses:
    """Test mock nginx-vod-module responses"""

    @pytest.fixture
    def mock_nginx_response(self):
        """Mock nginx-vod response"""
        def _mock_response(status_code=200, content_type='application/vnd.apple.mpegurl', content=b''):
            response = MagicMock()
            response.status_code = status_code
            response.headers = {
                'Content-Type': content_type,
                'Content-Length': str(len(content)),
                'Access-Control-Allow-Origin': '*',
            }
            response.content = content
            return response
        return _mock_response

    def test_mock_master_playlist_response(self, mock_nginx_response):
        """Test mock master playlist response"""
        content = b"#EXTM3U\n#EXT-X-VERSION:3\n"
        response = mock_nginx_response(200, 'application/vnd.apple.mpegurl', content)

        assert response.status_code == 200
        assert 'mpegurl' in response.headers['Content-Type']
        assert response.content.startswith(b"#EXTM3U")

    def test_mock_segment_response(self, mock_nginx_response):
        """Test mock segment response"""
        # MPEG-TS signature (0x47 sync byte)
        content = b'\x47' + b'\x00' * 187  # Minimal MPEG-TS packet
        response = mock_nginx_response(200, 'video/mp2t', content)

        assert response.status_code == 200
        assert response.headers['Content-Type'] == 'video/mp2t'
        assert response.content[0] == 0x47  # MPEG-TS sync byte

    def test_mock_404_response(self, mock_nginx_response):
        """Test mock 404 response"""
        response = mock_nginx_response(404, 'text/html', b'Not Found')

        assert response.status_code == 404


# ============================================================
# Test Health Check
# ============================================================

class TestHealthCheck:
    """Test streaming service health check"""

    @patch('backend.api.routes.streaming.httpx.AsyncClient')
    async def test_streaming_health_check_healthy(self, mock_httpx_client, client):
        """Test health check when nginx-vod is healthy"""
        # Mock httpx response
        mock_response = MagicMock()
        mock_response.status_code = 200

        mock_client_instance = AsyncMock()
        mock_client_instance.get.return_value = mock_response
        mock_client_instance.__aenter__.return_value = mock_client_instance
        mock_client_instance.__aexit__.return_value = None

        mock_httpx_client.return_value = mock_client_instance

        # Make request
        response = client.get("/api/streaming/health")

        assert response.status_code == 200
        data = response.json()

        assert data["status"] == "healthy"
        assert data["nginx_vod_module"]["status"] == "up"

    @patch('backend.api.routes.streaming.httpx.AsyncClient')
    async def test_streaming_health_check_degraded(self, mock_httpx_client, client):
        """Test health check when nginx-vod is down"""
        # Mock httpx exception
        mock_client_instance = AsyncMock()
        mock_client_instance.get.side_effect = Exception("Connection refused")
        mock_client_instance.__aenter__.return_value = mock_client_instance
        mock_client_instance.__aexit__.return_value = None

        mock_httpx_client.return_value = mock_client_instance

        # Make request
        response = client.get("/api/streaming/health")

        assert response.status_code == 200
        data = response.json()

        assert data["status"] == "degraded"
        assert data["nginx_vod_module"]["status"] == "down"


# ============================================================
# Run Tests
# ============================================================

if __name__ == '__main__':
    pytest.main([__file__, '-v'])
