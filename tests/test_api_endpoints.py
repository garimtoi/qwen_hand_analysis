"""
FastAPI 엔드포인트 테스트

Usage:
    # 기본 테스트
    pytest tests/test_api_endpoints.py -v

    # HTML 리포트 생성
    pytest tests/test_api_endpoints.py --html=report.html --self-contained-html

    # Allure 리포트 생성
    pytest tests/test_api_endpoints.py --alluredir=allure-results
    allure serve allure-results
"""

import pytest
from fastapi.testclient import TestClient
from backend.api.main import app

client = TestClient(app)


class TestHealthEndpoints:
    """Health check endpoints"""

    def test_health_check(self):
        """GET /health - 헬스 체크"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "gemini_api" in data

    def test_root_endpoint(self):
        """GET / - 루트 엔드포인트"""
        response = client.get("/")
        assert response.status_code == 200


class TestVideoEndpoints:
    """Video management endpoints"""

    def test_list_gcs_videos(self):
        """GET /api/videos/gcs - GCS 영상 목록 조회"""
        response = client.get("/api/videos/gcs")
        assert response.status_code == 200
        data = response.json()

        # Response structure validation
        assert "bucket" in data
        assert "total_count" in data
        assert "videos" in data
        assert isinstance(data["videos"], list)

        # Data validation (if videos exist)
        if data["total_count"] > 0:
            video = data["videos"][0]
            assert "filename" in video
            assert "gcs_uri" in video
            assert "size_mb" in video

    def test_list_completed_videos(self):
        """GET /api/videos/completed - 완료된 영상 목록 조회"""
        response = client.get("/api/videos/completed")
        assert response.status_code == 200
        data = response.json()

        # Response structure validation
        assert "completed_videos" in data
        assert "statistics" in data
        assert isinstance(data["completed_videos"], dict)

    def test_list_uploaded_videos(self):
        """GET /api/videos - 업로드된 영상 목록 조회"""
        response = client.get("/api/videos")
        assert response.status_code == 200
        data = response.json()

        # Response structure validation
        assert "total_count" in data
        assert "videos" in data
        assert isinstance(data["videos"], list)


class TestQueueEndpoints:
    """PRD-0002: Queue management endpoints"""

    @pytest.mark.skip(reason="Not yet implemented")
    def test_scan_queue(self):
        """GET /api/queue/scan - 미분석 영상 스캔"""
        response = client.get("/api/queue/scan")
        assert response.status_code == 200
        data = response.json()
        assert "unanalyzed_count" in data
        assert "videos" in data

    @pytest.mark.skip(reason="Not yet implemented")
    def test_queue_status(self):
        """GET /api/queue/status - 큐 상태 조회"""
        response = client.get("/api/queue/status")
        assert response.status_code == 200
        data = response.json()
        assert "pending" in data
        assert "processing" in data
        assert "completed" in data
        assert "failed" in data


class TestErrorHandling:
    """Error handling tests"""

    def test_invalid_video_id(self):
        """GET /api/videos/{video_id} - 존재하지 않는 영상"""
        response = client.get("/api/videos/nonexistent_video_123")
        assert response.status_code == 404
        assert "detail" in response.json()

    def test_invalid_gcs_filename(self):
        """GET /api/videos/gcs/{filename} - 존재하지 않는 GCS 파일"""
        response = client.get("/api/videos/gcs/nonexistent_file.mp4")
        assert response.status_code == 404


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--html=report.html", "--self-contained-html"])
