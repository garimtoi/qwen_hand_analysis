"""
GCS Signed URL 생성 (Service Account 사용)
"""

import os
import sys
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()

def generate_signed_url(
    bucket_name: str,
    blob_name: str,
    expiration_minutes: int = 60
):
    """
    GCS Signed URL 생성

    Args:
        bucket_name: 버킷 이름
        blob_name: 파일 경로
        expiration_minutes: URL 유효 시간 (분)

    Returns:
        Signed URL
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

    print(f"\n{'='*60}")
    print(f"[*] Generating Signed URL")
    print(f"{'='*60}")
    print(f"Bucket: {bucket_name}")
    print(f"File: {blob_name}")
    print(f"Expiration: {expiration_minutes} minutes")
    print()

    try:
        # Storage 클라이언트 생성
        client = storage.Client.from_service_account_json(credentials_path)
        print("[✓] Authenticated with service account")

        # 버킷 및 Blob 가져오기
        bucket = client.bucket(bucket_name)
        blob = bucket.blob(blob_name)

        # 파일 존재 확인
        if not blob.exists():
            print(f"[ERROR] File not found: gs://{bucket_name}/{blob_name}")
            sys.exit(1)

        # Signed URL 생성
        url = blob.generate_signed_url(
            version="v4",
            expiration=timedelta(minutes=expiration_minutes),
            method="GET"
        )

        print(f"[✓] Signed URL generated successfully!")
        print(f"\nURL (valid for {expiration_minutes} minutes):")
        print(f"{url}")
        print(f"\n{'='*60}\n")

        return url

    except Exception as e:
        print(f"[ERROR] Failed to generate signed URL: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


def main():
    """
    CLI 실행
    """
    import argparse

    parser = argparse.ArgumentParser(description="Generate GCS Signed URL")
    parser.add_argument("gcs_uri", help="GCS URI (e.g., gs://bucket/file.mp4)")
    parser.add_argument("--expiration", type=int, default=60, help="URL expiration in minutes (default: 60)")

    args = parser.parse_args()

    # GCS URI 파싱
    if not args.gcs_uri.startswith("gs://"):
        print(f"[ERROR] Invalid GCS URI: {args.gcs_uri}")
        print("Expected format: gs://bucket-name/path/to/file.mp4")
        sys.exit(1)

    parts = args.gcs_uri.replace("gs://", "").split("/", 1)
    bucket_name = parts[0]
    blob_name = parts[1] if len(parts) > 1 else ""

    generate_signed_url(bucket_name, blob_name, args.expiration)


if __name__ == "__main__":
    main()
