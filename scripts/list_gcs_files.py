"""
List files in GCS bucket
"""
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from google.cloud import storage

sys.path.insert(0, str(Path(__file__).parent.parent))
load_dotenv()

def list_gcs_files(folder_path: str = None):
    """List all files in GCS bucket or folder"""
    credentials_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    bucket_name = os.getenv("GCS_RESULTS_BUCKET", "wsop-archive-raw")

    client = storage.Client.from_service_account_json(credentials_path)
    bucket = client.bucket(bucket_name)

    print(f"\n{'='*60}")
    print(f"GCS Bucket: gs://{bucket_name}/")
    if folder_path:
        print(f"Folder: {folder_path}")
    print(f"{'='*60}\n")

    # List blobs
    prefix = folder_path if folder_path else None
    blobs = bucket.list_blobs(prefix=prefix)

    files = []
    for blob in blobs:
        files.append({
            'name': blob.name,
            'size': blob.size,
            'updated': blob.updated
        })

    if not files:
        print("No files found")
        return

    # Group by folder
    folders = {}
    for f in files:
        parts = f['name'].split('/')
        if len(parts) > 1:
            folder = parts[0]
            if folder not in folders:
                folders[folder] = []
            folders[folder].append(f)
        else:
            if 'root' not in folders:
                folders['root'] = []
            folders['root'].append(f)

    # Print by folder
    for folder, items in sorted(folders.items()):
        print(f"\n[FOLDER] {folder}/")
        print(f"   {'-'*50}")
        for item in items:
            size_mb = item['size'] / 1024 / 1024
            print(f"   [FILE] {item['name']}")
            print(f"      Size: {size_mb:.2f} MB ({item['size']:,} bytes)")
            print(f"      Updated: {item['updated']}")
            print()

    print(f"\nTotal files: {len(files)}")
    print(f"\nView in Console:")
    if folder_path:
        print(f"https://console.cloud.google.com/storage/browser/{bucket_name}/{folder_path}")
    else:
        print(f"https://console.cloud.google.com/storage/browser/{bucket_name}")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="List files in GCS bucket")
    parser.add_argument("--folder", help="Folder path (e.g., wsop_final_day1_table1)")
    args = parser.parse_args()

    list_gcs_files(args.folder)
