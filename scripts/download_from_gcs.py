"""
GCS에서 영상 다운로드 (Service Account 인증 사용)
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

def download_from_gcs(gcs_uri: str, local_path: str = None):
    """
    GCS에서 파일 다운로드 (Service Account 인증)

    Args:
        gcs_uri: GCS URI (예: gs://bucket/path/to/file.mp4)
        local_path: 로컬 저장 경로 (None이면 uploads/ 폴더)

    Returns:
        다운로드된 파일 경로
    """
    try:
        from google.cloud import storage
    except ImportError:
        print("[ERROR] Google Cloud Storage SDK not installed")
        print("Install with: pip install google-cloud-storage")
        sys.exit(1)

    # Service Account 인증
    credentials_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    if not credentials_path:
        print("[ERROR] GOOGLE_APPLICATION_CREDENTIALS not set in .env file")
        print("Add to .env:")
        print("  GOOGLE_APPLICATION_CREDENTIALS=path/to/service-account.json")
        sys.exit(1)

    if not os.path.exists(credentials_path):
        print(f"[ERROR] Service account file not found: {credentials_path}")
        sys.exit(1)

    # GCS URI 파싱
    if not gcs_uri.startswith("gs://"):
        print(f"[ERROR] Invalid GCS URI: {gcs_uri}")
        print("Expected format: gs://bucket-name/path/to/file.mp4")
        sys.exit(1)

    parts = gcs_uri.replace("gs://", "").split("/", 1)
    bucket_name = parts[0]
    blob_name = parts[1] if len(parts) > 1 else ""

    # 로컬 저장 경로 결정
    if local_path is None:
        os.makedirs("uploads", exist_ok=True)
        local_path = os.path.join("uploads", os.path.basename(blob_name))

    print(f"\n{'='*60}")
    print(f"[*] Downloading from GCS")
    print(f"{'='*60}")
    print(f"Source: {gcs_uri}")
    print(f"Destination: {local_path}")
    print(f"Auth: {credentials_path}")
    print()

    # Storage 클라이언트 생성
    try:
        client = storage.Client.from_service_account_json(credentials_path)
        print("[OK] Authenticated with service account")
    except Exception as e:
        print(f"[ERROR] Authentication failed: {e}")
        sys.exit(1)

    # 다운로드
    try:
        bucket = client.bucket(bucket_name)
        blob = bucket.blob(blob_name)

        # 파일 존재 확인
        if not blob.exists():
            print(f"[ERROR] File not found in GCS: {gcs_uri}")
            sys.exit(1)

        # 파일 크기 확인
        blob.reload()
        file_size_mb = blob.size / (1024 * 1024)
        print(f"[*] File size: {file_size_mb:.2f} MB")

        # 다운로드 시작
        print(f"[*] Downloading...")
        import time
        start_time = time.time()

        blob.download_to_filename(local_path)

        elapsed = time.time() - start_time
        speed_mbps = file_size_mb / elapsed if elapsed > 0 else 0

        print(f"[OK] Download complete!")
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

    parser = argparse.ArgumentParser(description="Download file from GCS")
    parser.add_argument("gcs_uri", help="GCS URI (e.g., gs://bucket/file.mp4)")
    parser.add_argument("--output", "-o", help="Local output path")

    args = parser.parse_args()

    download_from_gcs(args.gcs_uri, args.output)


if __name__ == "__main__":
    main()
