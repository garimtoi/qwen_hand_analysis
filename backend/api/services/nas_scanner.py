"""
NAS Scanner Service

Scans NAS directory and extracts video metadata using FFprobe
Thread-safe singleton pattern
"""

import os
import json
import subprocess
import threading
from pathlib import Path
from typing import List, Optional, Dict, Any
from dataclasses import dataclass
from datetime import datetime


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


class NASScanner:
    """
    NAS Directory Scanner with FFprobe integration

    Scans directory tree and extracts video metadata
    """

    VIDEO_EXTENSIONS = {'.mp4', '.mkv', '.avi', '.mov', '.flv', '.wmv', '.m4v', '.webm'}

    def __init__(self, base_path: str = r"\\GGPWSOP\docker\GGPNAs\ARCHIVE"):
        """
        Initialize NAS Scanner

        Args:
            base_path: Base NAS directory path
        """
        self.base_path = base_path
        self._ffprobe_available = self._check_ffprobe()

    def _check_ffprobe(self) -> bool:
        """Check if ffprobe is available"""
        try:
            result = subprocess.run(
                ['ffprobe', '-version'],
                capture_output=True,
                text=True,
                timeout=5
            )
            return result.returncode == 0
        except (FileNotFoundError, subprocess.TimeoutExpired):
            print("[WARNING] FFprobe not found. Video metadata extraction will be limited.")
            return False

    def scan_directory(
        self,
        path: Optional[str] = None,
        recursive: bool = True,
        max_depth: int = 10
    ) -> List[FileMetadata]:
        """
        Scan directory and collect video file metadata

        Args:
            path: Directory path to scan (defaults to base_path)
            recursive: Scan subdirectories
            max_depth: Maximum recursion depth

        Returns:
            List of FileMetadata objects
        """
        scan_path = path or self.base_path

        if not os.path.exists(scan_path):
            raise FileNotFoundError(f"Directory not found: {scan_path}")

        files = []

        try:
            if recursive:
                files = self._scan_recursive(scan_path, max_depth)
            else:
                files = self._scan_flat(scan_path)
        except Exception as e:
            print(f"[ERROR] Failed to scan directory: {e}")
            raise

        return files

    def _scan_recursive(self, path: str, max_depth: int, current_depth: int = 0) -> List[FileMetadata]:
        """Recursively scan directory tree"""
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
                        # Recurse into subdirectory
                        subfiles = self._scan_recursive(
                            entry.path,
                            max_depth,
                            current_depth + 1
                        )
                        files.extend(subfiles)

                except PermissionError:
                    print(f"[WARNING] Permission denied: {entry.path}")
                    continue
                except Exception as e:
                    print(f"[WARNING] Failed to process {entry.path}: {e}")
                    continue

        except Exception as e:
            print(f"[ERROR] Failed to scan {path}: {e}")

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
            print(f"[ERROR] Failed to scan {path}: {e}")

        return files

    def _is_video_file(self, filename: str) -> bool:
        """Check if file is a video based on extension"""
        ext = os.path.splitext(filename)[1].lower()
        return ext in self.VIDEO_EXTENSIONS

    def _extract_metadata(self, file_path: str) -> Optional[FileMetadata]:
        """
        Extract video metadata from file

        Args:
            file_path: Absolute file path

        Returns:
            FileMetadata object or None if extraction fails
        """
        try:
            # Basic file info
            stat = os.stat(file_path)
            metadata = FileMetadata(
                nas_path=file_path,
                filename=os.path.basename(file_path),
                size_bytes=stat.st_size
            )

            # Extract video info with FFprobe
            if self._ffprobe_available:
                video_info = self.extract_video_info(file_path)
                if video_info:
                    metadata.duration_sec = video_info.get('duration_sec')
                    metadata.resolution = video_info.get('resolution')
                    metadata.codec = video_info.get('codec')
                    metadata.fps = video_info.get('fps')
                    metadata.bitrate_kbps = video_info.get('bitrate_kbps')

            return metadata

        except Exception as e:
            print(f"[ERROR] Failed to extract metadata from {file_path}: {e}")
            return None

    def extract_video_info(self, file_path: str) -> Optional[Dict[str, Any]]:
        """
        Extract video information using FFprobe

        Args:
            file_path: Video file path

        Returns:
            Dictionary with video properties or None
        """
        if not self._ffprobe_available:
            return None

        try:
            # Run ffprobe
            result = subprocess.run(
                [
                    'ffprobe',
                    '-v', 'quiet',
                    '-print_format', 'json',
                    '-show_format',
                    '-show_streams',
                    file_path
                ],
                capture_output=True,
                text=True,
                timeout=30
            )

            if result.returncode != 0:
                print(f"[WARNING] FFprobe failed for {file_path}")
                return None

            data = json.loads(result.stdout)

            # Extract video stream
            video_stream = None
            for stream in data.get('streams', []):
                if stream.get('codec_type') == 'video':
                    video_stream = stream
                    break

            if not video_stream:
                print(f"[WARNING] No video stream found in {file_path}")
                return None

            # Parse metadata
            info = {}

            # Duration
            format_data = data.get('format', {})
            if 'duration' in format_data:
                info['duration_sec'] = float(format_data['duration'])

            # Resolution
            width = video_stream.get('width')
            height = video_stream.get('height')
            if width and height:
                info['resolution'] = f"{width}x{height}"

            # Codec
            codec_name = video_stream.get('codec_name')
            if codec_name:
                info['codec'] = codec_name

            # FPS
            fps_str = video_stream.get('r_frame_rate', '0/1')
            if '/' in fps_str:
                num, denom = fps_str.split('/')
                if float(denom) > 0:
                    info['fps'] = round(float(num) / float(denom), 2)

            # Bitrate
            if 'bit_rate' in format_data:
                info['bitrate_kbps'] = int(float(format_data['bit_rate']) / 1000)

            return info

        except subprocess.TimeoutExpired:
            print(f"[ERROR] FFprobe timeout for {file_path}")
            return None
        except json.JSONDecodeError:
            print(f"[ERROR] Failed to parse FFprobe output for {file_path}")
            return None
        except Exception as e:
            print(f"[ERROR] Failed to extract video info from {file_path}: {e}")
            return None


# =====================================================
# Singleton Pattern
# =====================================================

_scanner_instance: Optional[NASScanner] = None
_scanner_lock = threading.Lock()


def get_nas_scanner(base_path: Optional[str] = None) -> NASScanner:
    """
    Get NAS Scanner singleton instance

    Thread-safe double-checked locking

    Args:
        base_path: Base NAS directory path (only used on first call)

    Returns:
        NASScanner instance
    """
    global _scanner_instance

    if _scanner_instance is None:
        with _scanner_lock:
            if _scanner_instance is None:
                _scanner_instance = NASScanner(
                    base_path=base_path or r"\\GGPWSOP\docker\GGPNAs\ARCHIVE"
                )

    return _scanner_instance


def reset_nas_scanner():
    """Reset singleton (for testing)"""
    global _scanner_instance
    with _scanner_lock:
        _scanner_instance = None
