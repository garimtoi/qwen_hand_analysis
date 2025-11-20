"""
GCS 영상 다운로드 (Signed URL 사용)
"""

import os
import sys
import time
import urllib.request
from pathlib import Path

def download_from_signed_url(signed_url: str, local_path: str = None):
    """
    Signed URL로 파일 다운로드

    Args:
        signed_url: GCS Signed URL
        local_path: 로컬 저장 경로 (None이면 uploads/ 폴더)

    Returns:
        다운로드된 파일 경로
    """
    # 로컬 저장 경로 결정
    if local_path is None:
        os.makedirs("uploads", exist_ok=True)
        # URL에서 파일명 추출
        filename = signed_url.split('/')[-1].split('?')[0]
        local_path = os.path.join("uploads", filename)

    print(f"\n{'='*60}")
    print(f"[*] Downloading from Signed URL")
    print(f"{'='*60}")
    print(f"Destination: {local_path}")
    print()

    try:
        # 다운로드 시작
        print(f"[*] Downloading...")
        start_time = time.time()

        # 진행상황 표시를 위한 콜백
        def reporthook(count, block_size, total_size):
            if total_size > 0:
                percent = int(count * block_size * 100 / total_size)
                downloaded_mb = count * block_size / (1024 * 1024)
                total_mb = total_size / (1024 * 1024)
                print(f"\r    Progress: {percent}% ({downloaded_mb:.1f}/{total_mb:.1f} MB)", end='')

        urllib.request.urlretrieve(signed_url, local_path, reporthook)
        print()  # 새 줄

        elapsed = time.time() - start_time
        file_size_mb = os.path.getsize(local_path) / (1024 * 1024)
        speed_mbps = file_size_mb / elapsed if elapsed > 0 else 0

        print(f"[✓] Download complete!")
        print(f"    Time: {elapsed:.2f} seconds")
        print(f"    Speed: {speed_mbps:.2f} MB/s")
        print(f"    Saved to: {local_path}")
        print(f"\n{'='*60}\n")

        return local_path

    except Exception as e:
        print(f"[ERROR] Download failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


def main():
    """
    CLI 실행
    """
    import argparse

    parser = argparse.ArgumentParser(description="Download file from GCS using Signed URL")
    parser.add_argument("signed_url", help="GCS Signed URL")
    parser.add_argument("--output", "-o", help="Local output path")

    args = parser.parse_args()

    download_from_signed_url(args.signed_url, args.output)


if __name__ == "__main__":
    main()
