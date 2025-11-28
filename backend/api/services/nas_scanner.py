"""
NAS Scanner Service

Scans NAS directory and extracts video metadata using FFprobe
Thread-safe singleton pattern with SMB connection support

Features:
- SMB/CIFS authentication (username/password/domain)
- Connection timeout handling
- Automatic reconnection with exponential backoff
- Health check functionality
"""

import os
import json
import subprocess
import threading
import time
import logging
from pathlib import Path
from typing import List, Optional, Dict, Any, Callable
from dataclasses import dataclass
from datetime import datetime
from enum import Enum

logger = logging.getLogger(__name__)


class ConnectionStatus(Enum):
    """SMB Connection status"""
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    ERROR = "error"
    AUTHENTICATING = "authenticating"


class SMBError(Exception):
    """SMB Connection error"""
    def __init__(self, message: str, error_code: Optional[int] = None):
        super().__init__(message)
        self.error_code = error_code


# Windows error codes for SMB
SMB_ERROR_CODES = {
    53: "Network path not found (WinError 53)",
    64: "Network name deleted - connection lost (WinError 64)",
    1219: "Multiple connections not allowed (WinError 1219)",
    1326: "Authentication failed - bad credentials (WinError 1326)",
    5: "Access denied (WinError 5)",
    67: "Network name cannot be found (WinError 67)",
    1203: "No network provider accepted the given path (WinError 1203)",
}


@dataclass
class SMBConfig:
    """SMB Connection configuration"""
    server: str
    share: str
    username: Optional[str] = None
    password: Optional[str] = None
    domain: Optional[str] = None
    timeout_seconds: int = 30
    max_retries: int = 3
    retry_delay_seconds: float = 1.0

    @property
    def unc_path(self) -> str:
        """Get UNC path for the share"""
        return f"\\{self.server}\\{self.share}"

    @classmethod
    def from_env(cls, base_path: str = r"\\GGPWSOP\docker\GGPNAs\ARCHIVE") -> "SMBConfig":
        """
        Create config from environment variables

        Environment variables:
        - SMB_USERNAME: SMB username
        - SMB_PASSWORD: SMB password
        - SMB_DOMAIN: SMB domain (optional)
        - SMB_TIMEOUT: Connection timeout in seconds (default: 30)
        - SMB_MAX_RETRIES: Max retry attempts (default: 3)
        """
        # Parse server and share from base_path
        parts = base_path.strip("\\").split("\\")
        server = parts[0] if parts else ""
        share = parts[1] if len(parts) > 1 else ""

        return cls(
            server=server,
            share=share,
            username=os.getenv("SMB_USERNAME"),
            password=os.getenv("SMB_PASSWORD"),
            domain=os.getenv("SMB_DOMAIN"),
            timeout_seconds=int(os.getenv("SMB_TIMEOUT", "30")),
            max_retries=int(os.getenv("SMB_MAX_RETRIES", "3")),
        )


@dataclass
class FileMetadata:
    """Video file metadata extracted from NAS"""
    nas_path: str
    filename: str
    size_bytes: int
    duration_sec: Optional[float] = None
    resolution: Optional[str] = None
    codec: Optional[str] = None
    fps: Optional[float] = None
    bitrate_kbps: Optional[int] = None


@dataclass
class ConnectionHealth:
    """SMB Connection health status"""
    status: ConnectionStatus
    last_check: datetime
    latency_ms: Optional[float] = None
    error_message: Optional[str] = None
    consecutive_failures: int = 0


class NASScanner:
    """
    NAS Directory Scanner with SMB authentication and FFprobe integration

    Features:
    - SMB/CIFS authentication support
    - Connection timeout handling
    - Automatic reconnection with exponential backoff
    - Health check functionality
    """

    VIDEO_EXTENSIONS = {".mp4", ".mkv", ".avi", ".mov", ".flv", ".wmv", ".m4v", ".webm"}

    def __init__(
        self,
        base_path: str = r"\\GGPWSOP\docker\GGPNAs\ARCHIVE",
        config: Optional[SMBConfig] = None
    ):
        """
        Initialize NAS Scanner with SMB support

        Args:
            base_path: Base NAS directory path (UNC path)
            config: SMB configuration (auto-loaded from env if None)
        """
        self.base_path = base_path
        self.config = config or SMBConfig.from_env(base_path)
        self._ffprobe_available = self._check_ffprobe()
        self._connection_health = ConnectionHealth(
            status=ConnectionStatus.DISCONNECTED,
            last_check=datetime.now()
        )
        self._health_lock = threading.Lock()

    def _check_ffprobe(self) -> bool:
        """Check if ffprobe is available"""
        try:
            result = subprocess.run(
                ["ffprobe", "-version"],
                capture_output=True,
                text=True,
                timeout=5
            )
            return result.returncode == 0
        except (FileNotFoundError, subprocess.TimeoutExpired):
            logger.warning("FFprobe not found. Video metadata extraction will be limited.")
            return False

    def _parse_windows_error(self, error: Exception) -> tuple[int, str]:
        """Parse Windows error code from exception"""
        error_str = str(error)

        if "WinError" in error_str:
            try:
                start = error_str.find("WinError ") + 9
                end = error_str.find("]", start)
                if end == -1:
                    end = error_str.find(")", start)
                error_code = int(error_str[start:end])
                return error_code, SMB_ERROR_CODES.get(error_code, f"Unknown error ({error_code})")
            except (ValueError, IndexError):
                pass

        return 0, str(error)

    def _establish_connection(self) -> bool:
        """
        Establish SMB connection using Windows net use command

        Returns:
            True if connection successful
        """
        if not self.config.username:
            logger.debug("No SMB credentials configured, using Windows session")
            return True

        try:
            self._disconnect()
            cmd = ["net", "use", self.config.unc_path]

            if self.config.password:
                cmd.append(self.config.password)

            if self.config.username:
                user = self.config.username
                if self.config.domain:
                    user = f"{self.config.domain}\\{self.config.username}"
                cmd.extend(["/user:" + user])

            cmd.append("/persistent:no")

            logger.info(f"Connecting to {self.config.unc_path}...")

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=self.config.timeout_seconds
            )

            if result.returncode == 0:
                logger.info(f"Successfully connected to {self.config.unc_path}")
                return True
            else:
                logger.error(f"Failed to connect: {result.stderr}")
                return False

        except subprocess.TimeoutExpired:
            logger.error(f"Connection timeout after {self.config.timeout_seconds}s")
            return False
        except Exception as e:
            error_code, error_msg = self._parse_windows_error(e)
            logger.error(f"Connection error: {error_msg}")
            return False

    def _disconnect(self):
        """Disconnect existing SMB connection"""
        try:
            subprocess.run(
                ["net", "use", self.config.unc_path, "/delete", "/y"],
                capture_output=True,
                timeout=10
            )
        except Exception:
            pass

    def _with_retry(
        self,
        operation: Callable,
        operation_name: str = "operation"
    ) -> Any:
        """Execute operation with retry logic and exponential backoff"""
        last_error = None

        for attempt in range(self.config.max_retries):
            try:
                return operation()
            except OSError as e:
                error_code, error_msg = self._parse_windows_error(e)
                last_error = SMBError(error_msg, error_code)

                if error_code in (53, 64, 1203):
                    logger.warning(
                        f"{operation_name} failed (attempt {attempt + 1}/{self.config.max_retries}): {error_msg}"
                    )

                    if attempt < self.config.max_retries - 1:
                        delay = self.config.retry_delay_seconds * (2 ** attempt)
                        logger.info(f"Retrying in {delay:.1f}s...")
                        time.sleep(delay)
                        self._establish_connection()
                else:
                    raise SMBError(error_msg, error_code)
            except Exception as e:
                last_error = SMBError(str(e))
                logger.warning(
                    f"{operation_name} failed (attempt {attempt + 1}/{self.config.max_retries}): {e}"
                )
                if attempt < self.config.max_retries - 1:
                    delay = self.config.retry_delay_seconds * (2 ** attempt)
                    time.sleep(delay)

        raise last_error or SMBError(f"{operation_name} failed after {self.config.max_retries} attempts")

    def health_check(self) -> ConnectionHealth:
        """Check SMB connection health"""
        start_time = time.time()

        try:
            exists = os.path.exists(self.base_path)
            latency_ms = (time.time() - start_time) * 1000

            with self._health_lock:
                if exists:
                    self._connection_health = ConnectionHealth(
                        status=ConnectionStatus.CONNECTED,
                        last_check=datetime.now(),
                        latency_ms=round(latency_ms, 2),
                        consecutive_failures=0
                    )
                else:
                    self._connection_health = ConnectionHealth(
                        status=ConnectionStatus.DISCONNECTED,
                        last_check=datetime.now(),
                        error_message="Path not accessible",
                        consecutive_failures=self._connection_health.consecutive_failures + 1
                    )

        except Exception as e:
            error_code, error_msg = self._parse_windows_error(e)
            with self._health_lock:
                self._connection_health = ConnectionHealth(
                    status=ConnectionStatus.ERROR,
                    last_check=datetime.now(),
                    error_message=error_msg,
                    consecutive_failures=self._connection_health.consecutive_failures + 1
                )

        return self._connection_health

    def ensure_connected(self) -> bool:
        """Ensure SMB connection is established"""
        health = self.health_check()

        if health.status == ConnectionStatus.CONNECTED:
            return True

        return self._establish_connection()

    def scan_directory(
        self,
        path: Optional[str] = None,
        recursive: bool = True,
        max_depth: int = 10
    ) -> List[FileMetadata]:
        """Scan directory and collect video file metadata with retry logic"""
        scan_path = path or self.base_path

        def _do_scan():
            if not os.path.exists(scan_path):
                raise FileNotFoundError(f"Directory not found: {scan_path}")

            if recursive:
                return self._scan_recursive(scan_path, max_depth)
            else:
                return self._scan_flat(scan_path)

        return self._with_retry(_do_scan, f"scan_directory({scan_path})")

    def _scan_recursive(self, path: str, max_depth: int, current_depth: int = 0) -> List[FileMetadata]:
        """Recursively scan directory tree with error handling"""
        if current_depth >= max_depth:
            return []

        files = []

        try:
            for entry in os.scandir(path):
                try:
                    if entry.is_file() and self._is_video_file(entry.name):
                        metadata = self._extract_metadata(entry.path)
                        if metadata:
                            files.append(metadata)

                    elif entry.is_dir():
                        subfiles = self._scan_recursive(
                            entry.path,
                            max_depth,
                            current_depth + 1
                        )
                        files.extend(subfiles)

                except PermissionError:
                    logger.warning(f"Permission denied: {entry.path}")
                    continue
                except OSError as e:
                    error_code, error_msg = self._parse_windows_error(e)
                    if error_code in (53, 64, 1203):
                        raise
                    logger.warning(f"Failed to process {entry.path}: {error_msg}")
                    continue
                except Exception as e:
                    logger.warning(f"Failed to process {entry.path}: {e}")
                    continue

        except OSError as e:
            error_code, error_msg = self._parse_windows_error(e)
            if error_code in (53, 64, 1203):
                raise
            logger.error(f"Failed to scan {path}: {error_msg}")

        return files

    def _scan_flat(self, path: str) -> List[FileMetadata]:
        """Scan single directory (no recursion)"""
        files = []

        try:
            for entry in os.scandir(path):
                if entry.is_file() and self._is_video_file(entry.name):
                    metadata = self._extract_metadata(entry.path)
                    if metadata:
                        files.append(metadata)

        except Exception as e:
            logger.error(f"Failed to scan {path}: {e}")
            raise

        return files

    def _is_video_file(self, filename: str) -> bool:
        """Check if file is a video based on extension"""
        ext = os.path.splitext(filename)[1].lower()
        return ext in self.VIDEO_EXTENSIONS

    def _extract_metadata(self, file_path: str) -> Optional[FileMetadata]:
        """Extract video metadata from file"""
        try:
            stat = os.stat(file_path)
            metadata = FileMetadata(
                nas_path=file_path,
                filename=os.path.basename(file_path),
                size_bytes=stat.st_size
            )

            if self._ffprobe_available:
                video_info = self.extract_video_info(file_path)
                if video_info:
                    metadata.duration_sec = video_info.get("duration_sec")
                    metadata.resolution = video_info.get("resolution")
                    metadata.codec = video_info.get("codec")
                    metadata.fps = video_info.get("fps")
                    metadata.bitrate_kbps = video_info.get("bitrate_kbps")

            return metadata

        except Exception as e:
            logger.error(f"Failed to extract metadata from {file_path}: {e}")
            return None

    def extract_video_info(self, file_path: str) -> Optional[Dict[str, Any]]:
        """Extract video information using FFprobe"""
        if not self._ffprobe_available:
            return None

        try:
            result = subprocess.run(
                [
                    "ffprobe",
                    "-v", "quiet",
                    "-print_format", "json",
                    "-show_format",
                    "-show_streams",
                    file_path
                ],
                capture_output=True,
                text=True,
                timeout=30
            )

            if result.returncode != 0:
                logger.warning(f"FFprobe failed for {file_path}")
                return None

            data = json.loads(result.stdout)

            video_stream = None
            for stream in data.get("streams", []):
                if stream.get("codec_type") == "video":
                    video_stream = stream
                    break

            if not video_stream:
                logger.warning(f"No video stream found in {file_path}")
                return None

            info = {}

            format_data = data.get("format", {})
            if "duration" in format_data:
                info["duration_sec"] = float(format_data["duration"])

            width = video_stream.get("width")
            height = video_stream.get("height")
            if width and height:
                info["resolution"] = f"{width}x{height}"

            codec_name = video_stream.get("codec_name")
            if codec_name:
                info["codec"] = codec_name

            fps_str = video_stream.get("r_frame_rate", "0/1")
            if "/" in fps_str:
                num, denom = fps_str.split("/")
                if float(denom) > 0:
                    info["fps"] = round(float(num) / float(denom), 2)

            if "bit_rate" in format_data:
                info["bitrate_kbps"] = int(float(format_data["bit_rate"]) / 1000)

            return info

        except subprocess.TimeoutExpired:
            logger.error(f"FFprobe timeout for {file_path}")
            return None
        except json.JSONDecodeError:
            logger.error(f"Failed to parse FFprobe output for {file_path}")
            return None
        except Exception as e:
            logger.error(f"Failed to extract video info from {file_path}: {e}")
            return None


# =====================================================
# Singleton Pattern
# =====================================================

_scanner_instance: Optional[NASScanner] = None
_scanner_lock = threading.Lock()


def get_nas_scanner(
    base_path: Optional[str] = None,
    config: Optional[SMBConfig] = None
) -> NASScanner:
    """Get NAS Scanner singleton instance"""
    global _scanner_instance

    if _scanner_instance is None:
        with _scanner_lock:
            if _scanner_instance is None:
                _scanner_instance = NASScanner(
                    base_path=base_path or r"\\GGPWSOP\docker\GGPNAs\ARCHIVE",
                    config=config
                )

    return _scanner_instance


def reset_nas_scanner():
    """Reset singleton (for testing)"""
    global _scanner_instance
    with _scanner_lock:
        _scanner_instance = None
