"""
Test GCS upload functionality with existing local results
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Load environment variables
load_dotenv()

from backend.storage.gcs_uploader import GCSUploader


def test_upload_local_results():
    """
    Test uploading existing local results to GCS
    """
    print(f"\n{'='*60}")
    print(f"TESTING GCS UPLOAD")
    print(f"{'='*60}\n")

    # Test parameters
    local_dir = "output/wsop_archive_day1_table1"
    video_id = "wsop_archive_day1_table1"
    bucket_name = os.getenv("GCS_RESULTS_BUCKET", "wsop-analysis-results")

    print(f"[1/3] Configuration:")
    print(f"      Local directory: {local_dir}")
    print(f"      Video ID: {video_id}")
    print(f"      GCS bucket: gs://{bucket_name}/")

    # Check local directory exists
    if not Path(local_dir).exists():
        print(f"\n[ERROR] Local directory not found: {local_dir}")
        print("Run analysis first to generate local results")
        sys.exit(1)

    print(f"\n[2/3] Initializing GCS uploader...")
    try:
        uploader = GCSUploader(bucket_name=bucket_name)
        print(f"      [OK] GCS uploader initialized")
    except Exception as e:
        print(f"\n[ERROR] Failed to initialize GCS uploader: {e}")
        print("\nTroubleshooting:")
        print("  1. Check GOOGLE_APPLICATION_CREDENTIALS in .env")
        print("  2. Ensure service account has Storage Object Admin role")
        print("  3. Verify bucket exists: gs://wsop-analysis-results/")
        sys.exit(1)

    print(f"\n[3/3] Uploading to GCS...")
    try:
        uploaded_files = uploader.upload_local_directory(
            local_dir=local_dir,
            video_id=video_id
        )

        print(f"\n{'='*60}")
        print(f"UPLOAD SUCCESS")
        print(f"{'='*60}")
        print(f"\nUploaded files:")
        for file_name, uri in uploaded_files.items():
            print(f"  {file_name}: {uri}")

        print(f"\nTotal files uploaded: {len(uploaded_files)}")
        print(f"\nView in GCS Console:")
        print(f"  https://console.cloud.google.com/storage/browser/{bucket_name}/{video_id}")

    except Exception as e:
        print(f"\n[ERROR] Upload failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


def test_create_bucket_if_not_exists():
    """
    Create GCS bucket if it doesn't exist
    """
    import os
    from google.cloud import storage

    bucket_name = os.getenv("GCS_RESULTS_BUCKET", "wsop-analysis-results")
    credentials_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    project_id = os.getenv("GCP_PROJECT_ID")

    print(f"\n[*] Checking if bucket exists: gs://{bucket_name}/")

    client = storage.Client.from_service_account_json(credentials_path)

    try:
        bucket = client.get_bucket(bucket_name)
        print(f"    [OK] Bucket already exists")
        print(f"    Location: {bucket.location}")
        return True
    except Exception:
        print(f"    [WARN] Bucket does not exist")
        print(f"\n[*] Creating bucket: gs://{bucket_name}/")

        try:
            bucket = client.create_bucket(
                bucket_name,
                location="US"  # or use GCP_LOCATION from .env
            )
            print(f"    [OK] Bucket created: gs://{bucket_name}/")
            print(f"    Location: {bucket.location}")
            return True
        except Exception as e:
            print(f"    [ERROR] Failed to create bucket: {e}")
            print(f"\n    Manual creation:")
            print(f"      gsutil mb -p {project_id} -l us-central1 gs://{bucket_name}/")
            return False


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Test GCS upload functionality")
    parser.add_argument("--create-bucket", action="store_true", help="Create bucket if not exists")
    args = parser.parse_args()

    if args.create_bucket:
        test_create_bucket_if_not_exists()
    else:
        test_upload_local_results()
