#!/usr/bin/env python3
"""
Upload OHH JSON files to Google Cloud Storage

Uploads both raw JSONL and converted OHH files to GCS in organized structure.

Usage:
    python scripts/upload_ohh_to_gcs.py --input output/wsop_complete_day1_table1
    python scripts/upload_ohh_to_gcs.py --input output/wsop_complete_day1_table1 --bucket poker-analysis-data
"""

import argparse
import json
from pathlib import Path
from google.cloud import storage
from datetime import datetime


class OHHUploader:
    """Upload OHH files to GCS with organized structure"""

    def __init__(self, bucket_name: str = "poker-analysis-data"):
        self.client = storage.Client()
        self.bucket = self.client.bucket(bucket_name)
        self.bucket_name = bucket_name

    def upload_analysis_results(
        self,
        input_dir: str,
        video_id: str = None,
        tournament_id: str = "wsop_2025",
        day: int = 1,
        table: int = 1
    ):
        """
        Upload analysis results to GCS

        Structure:
            gs://bucket/
            ├── raw/{tournament}/{day}/{table}/
            │   ├── hands.jsonl
            │   ├── hand_players.jsonl
            │   ├── actions.jsonl
            │   └── metadata.json
            └── ohh/{tournament}/{day}/{table}.ohh.json
        """
        input_path = Path(input_dir)

        if not input_path.exists():
            raise FileNotFoundError(f"Directory not found: {input_dir}")

        if not video_id:
            video_id = input_path.name

        print(f"\n{'='*60}")
        print(f"  OHH Uploader")
        print(f"{'='*60}\n")
        print(f"Source: {input_dir}")
        print(f"Bucket: gs://{self.bucket_name}")
        print(f"Video ID: {video_id}\n")

        # 1. Upload raw JSONL files
        print("[1/3] Uploading raw JSONL files...")
        raw_base = f"raw/{tournament_id}/day{day}/table{table}"
        self._upload_jsonl_files(input_path, raw_base)

        # 2. Upload metadata
        print("[2/3] Creating and uploading metadata...")
        metadata = self._create_metadata(video_id, tournament_id, day, table)
        self._upload_metadata(metadata, raw_base)

        # 3. Upload OHH JSON
        print("[3/3] Uploading OHH JSON...")
        ohh_path = f"{input_dir}.ohh.json"
        if Path(ohh_path).exists():
            self._upload_ohh(ohh_path, tournament_id, day, table)
        else:
            print(f"[WARNING] OHH file not found: {ohh_path}")
            print(f"          Run: python scripts/convert_to_ohh.py --input {input_dir}")

        print(f"\n{'='*60}")
        print(f"  Upload Complete!")
        print(f"{'='*60}\n")
        print(f"Raw JSONL: gs://{self.bucket_name}/{raw_base}/")
        print(f"OHH JSON: gs://{self.bucket_name}/ohh/{tournament_id}/day{day}/table{table}.ohh.json")

    def _upload_jsonl_files(self, input_path: Path, base_path: str):
        """Upload 3 JSONL files to GCS"""
        jsonl_files = ['hands.jsonl', 'hand_players.jsonl', 'actions.jsonl']

        for filename in jsonl_files:
            local_file = input_path / filename

            if not local_file.exists():
                print(f"  [SKIP] {filename} not found")
                continue

            gcs_path = f"{base_path}/{filename}"
            blob = self.bucket.blob(gcs_path)
            blob.upload_from_filename(local_file)

            print(f"  [OK] Uploaded {filename} ({local_file.stat().st_size / 1024:.1f} KB)")

    def _create_metadata(self, video_id: str, tournament_id: str, day: int, table: int) -> dict:
        """Create metadata.json"""
        # Read hands count
        hands_file = Path(f"output/{video_id}/hands.jsonl")
        hands_count = 0
        if hands_file.exists():
            with open(hands_file, 'r', encoding='utf-8') as f:
                hands_count = sum(1 for line in f if line.strip())

        metadata = {
            "video_id": video_id,
            "tournament_id": tournament_id,
            "day": day,
            "table": table,
            "hands_count": hands_count,
            "format_version": "jsonl_v1.0",
            "ohh_version": "1.4.7",
            "created_at": datetime.utcnow().isoformat() + "Z",
            "source": "qwen_hand_analysis_v0.5.5"
        }

        return metadata

    def _upload_metadata(self, metadata: dict, base_path: str):
        """Upload metadata.json"""
        gcs_path = f"{base_path}/metadata.json"
        blob = self.bucket.blob(gcs_path)
        blob.upload_from_string(
            json.dumps(metadata, indent=2),
            content_type='application/json'
        )

        print(f"  [OK] Uploaded metadata.json ({len(json.dumps(metadata)) / 1024:.1f} KB)")

    def _upload_ohh(self, local_file: str, tournament_id: str, day: int, table: int):
        """Upload OHH JSON file"""
        gcs_path = f"ohh/{tournament_id}/day{day}/table{table}.ohh.json"
        blob = self.bucket.blob(gcs_path)
        blob.upload_from_filename(local_file)

        file_size = Path(local_file).stat().st_size / 1024
        print(f"  [OK] Uploaded OHH JSON ({file_size:.1f} KB)")


def main():
    parser = argparse.ArgumentParser(
        description="Upload OHH files to Google Cloud Storage"
    )
    parser.add_argument(
        '--input',
        required=True,
        help="Input directory containing JSONL files"
    )
    parser.add_argument(
        '--bucket',
        default='poker-analysis-data',
        help="GCS bucket name (default: poker-analysis-data)"
    )
    parser.add_argument(
        '--tournament-id',
        default='wsop_2025',
        help="Tournament ID (default: wsop_2025)"
    )
    parser.add_argument(
        '--day',
        type=int,
        default=1,
        help="Day number (default: 1)"
    )
    parser.add_argument(
        '--table',
        type=int,
        default=1,
        help="Table number (default: 1)"
    )

    args = parser.parse_args()

    try:
        uploader = OHHUploader(bucket_name=args.bucket)
        uploader.upload_analysis_results(
            input_dir=args.input,
            tournament_id=args.tournament_id,
            day=args.day,
            table=args.table
        )

        print("\n[OK] Upload successful!")
        print("\nNext steps:")
        print("  1. Verify in GCS console")
        print("  2. Share with MAM team")
        print(f"  3. Access via: gsutil ls gs://{args.bucket}/ohh/")

    except Exception as e:
        print(f"\n[ERROR] Upload failed: {e}")
        import traceback
        traceback.print_exc()
        return 1

    return 0


if __name__ == "__main__":
    exit(main())
