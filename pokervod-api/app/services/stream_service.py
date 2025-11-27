"""Stream service - HLS/DASH URL generation"""
from urllib.parse import quote
from app.config import settings


class StreamService:
    """Service for generating streaming URLs"""

    def __init__(self):
        self.stream_base_url = settings.STREAM_BASE_URL

    def get_hls_url(self, nas_path: str) -> str:
        """
        Generate HLS stream URL from NAS path

        Args:
            nas_path: NAS file path (e.g., "/WSOP2024/Day1/table1.mp4")

        Returns:
            HLS manifest URL (e.g., "http://localhost/hls/WSOP2024/Day1/table1.mp4/master.m3u8")
        """
        # Remove leading slash if present
        clean_path = nas_path.lstrip("/")

        # URL encode the path
        encoded_path = quote(clean_path, safe="/")

        # Generate HLS URL
        hls_url = f"{self.stream_base_url}/{encoded_path}/master.m3u8"

        return hls_url

    def get_dash_url(self, nas_path: str) -> str:
        """
        Generate DASH stream URL (future feature)

        Args:
            nas_path: NAS file path

        Returns:
            DASH manifest URL
        """
        clean_path = nas_path.lstrip("/")
        encoded_path = quote(clean_path, safe="/")

        # Future implementation
        dash_url = f"{self.stream_base_url}/dash/{encoded_path}/manifest.mpd"

        return dash_url

    def get_thumbnail_url(self, nas_path: str, timestamp_sec: float = 0) -> str:
        """
        Generate thumbnail URL for video at specific timestamp

        Args:
            nas_path: NAS file path
            timestamp_sec: Timestamp in seconds

        Returns:
            Thumbnail URL
        """
        clean_path = nas_path.lstrip("/")
        encoded_path = quote(clean_path, safe="/")

        # nginx-vod-module thumbnail endpoint
        thumbnail_url = f"{self.stream_base_url}/thumb/{encoded_path}/thumb-{int(timestamp_sec)}.jpg"

        return thumbnail_url

    def get_jump_url(self, video_id: str, start_sec: float) -> str:
        """
        Generate frontend jump URL to specific timestamp

        Args:
            video_id: Video ID
            start_sec: Start timestamp in seconds

        Returns:
            Frontend URL (e.g., "/watch/abc123?t=150")
        """
        return f"/watch/{video_id}?t={int(start_sec)}"
