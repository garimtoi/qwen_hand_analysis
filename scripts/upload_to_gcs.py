"""
GCS 업로드 및 Firestore 인덱스 생성 스크립트

JSONL 파일을 GCS에 업로드하고 Firestore에 메타데이터 인덱스를 생성합니다.
schema.json, preview.json, README.txt도 함께 업로드합니다.
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
from google.cloud import storage, firestore
import argparse

# 메타데이터 생성 함수 import
import sys
sys.path.append(str(Path(__file__).parent))
from generate_gcs_metadata import generate_schema, generate_preview, generate_readme


class DataUploader:
    """JSONL 파일을 GCS에 업로드하고 Firestore 인덱스를 생성"""

    def __init__(
        self,
        bucket_name: str,
        firestore_db: Optional[firestore.Client] = None
    ):
        self.storage_client = storage.Client()
        self.bucket = self.storage_client.bucket(bucket_name)
        self.firestore_db = firestore_db or firestore.Client()

    def upload_analysis_results(
        self,
        output_dir: str,
        video_id: str,
        tournament_id: str,
        day: int,
        table: int,
        gcs_video_uri: str,
        notify_pubsub: bool = False
    ) -> Dict:
        """
        분석 결과를 GCS에 업로드하고 Firestore 인덱스 생성

        Args:
            output_dir: 로컬 output 디렉토리 (예: "output/wsop_2025_day1_table1")
            video_id: Video ID (예: "wsop_2025_day1_table1")
            tournament_id: Tournament ID (예: "wsop_2025")
            day: Day number
            table: Table number
            gcs_video_uri: 원본 영상 GCS URI
            notify_pubsub: Pub/Sub 알림 전송 여부

        Returns:
            업로드 결과 요약
        """
        print("=" * 70)
        print("  GCS 업로드 및 Firestore 인덱스 생성")
        print("=" * 70)
        print(f"Output Dir: {output_dir}")
        print(f"Video ID: {video_id}")
        print(f"Bucket: gs://{self.bucket.name}")
        print("=" * 70)

        # 1. JSONL 파일 읽기
        print("\n[1/5] Reading JSONL files...")
        jsonl_files = self._read_jsonl_files(output_dir)
        print(f"      Found {len(jsonl_files)} JSONL files")

        # 2. GCS 경로 생성
        gcs_base_path = f"raw/{tournament_id}/day{day}/table{table}"
        print(f"\n[2/5] GCS base path: gs://{self.bucket.name}/{gcs_base_path}")

        # 3. JSONL 파일 업로드
        print("\n[3/5] Uploading JSONL files to GCS...")
        uploaded_files = {}

        for file_type, local_path in jsonl_files.items():
            filename = f"{video_id}_{file_type}.jsonl"
            gcs_path = f"{gcs_base_path}/{filename}"

            blob = self.bucket.blob(gcs_path)
            blob.upload_from_filename(local_path)

            line_count = self._count_lines(local_path)
            file_size = os.path.getsize(local_path)

            uploaded_files[file_type] = {
                "uri": f"gs://{self.bucket.name}/{gcs_path}",
                "size_bytes": file_size,
                "line_count": line_count,
                "schema_version": "1.0"
            }

            print(f"      [OK] {file_type}: {filename} ({file_size:,} bytes, {line_count} lines)")

        # 4. metadata.json 생성 및 업로드
        print("\n[4/8] Creating and uploading metadata.json...")
        metadata = self._create_metadata(
            video_id=video_id,
            tournament_id=tournament_id,
            day=day,
            table=table,
            gcs_video_uri=gcs_video_uri,
            uploaded_files=uploaded_files,
            jsonl_files=jsonl_files
        )

        metadata_path = f"{gcs_base_path}/metadata.json"
        metadata_blob = self.bucket.blob(metadata_path)
        metadata_blob.upload_from_string(
            json.dumps(metadata, indent=2),
            content_type="application/json"
        )
        print(f"      [OK] metadata.json uploaded")

        # 5. schema.json 생성 및 업로드
        print("\n[5/8] Creating and uploading schema.json...")
        schema = generate_schema()
        schema_path = f"{gcs_base_path}/schema.json"
        schema_blob = self.bucket.blob(schema_path)
        schema_blob.upload_from_string(
            json.dumps(schema, indent=2, ensure_ascii=False),
            content_type="application/json"
        )
        print(f"      [OK] schema.json uploaded (field definitions)")

        # 6. preview.json 생성 및 업로드
        print("\n[6/8] Creating and uploading preview.json...")
        preview = generate_preview(output_dir, max_samples=5)
        preview_path = f"{gcs_base_path}/preview.json"
        preview_blob = self.bucket.blob(preview_path)
        preview_blob.upload_from_string(
            json.dumps(preview, indent=2, ensure_ascii=False),
            content_type="application/json"
        )
        total_previews = sum(
            v.get('samples_shown', 0)
            for v in preview['files'].values()
            if isinstance(v, dict)
        )
        print(f"      [OK] preview.json uploaded ({total_previews} sample records)")

        # 7. README.txt 생성 및 업로드
        print("\n[7/8] Creating and uploading README.txt...")
        readme = generate_readme(video_id, tournament_id, day, table)
        readme_path = f"{gcs_base_path}/README.txt"
        readme_blob = self.bucket.blob(readme_path)
        readme_blob.upload_from_string(
            readme,
            content_type="text/plain; charset=utf-8"
        )
        print(f"      [OK] README.txt uploaded (folder documentation)")

        # 8. Firestore 인덱스 생성
        print("\n[8/8] Creating Firestore index...")
        self._create_firestore_index(video_id, metadata)
        print(f"      [OK] Firestore index created: video_analysis/{video_id}")

        # 6. Pub/Sub 알림 (선택)
        if notify_pubsub:
            self._send_pubsub_notification(video_id, metadata)

        # 요약
        print("\n" + "=" * 70)
        print("  Upload Summary")
        print("=" * 70)
        print(f"  Video ID: {video_id}")
        print(f"  GCS Path: gs://{self.bucket.name}/{gcs_base_path}")
        print(f"  ")
        print(f"  Files uploaded:")
        print(f"    - JSONL data files: {len(uploaded_files)}")
        print(f"    - metadata.json (statistics + blind structure)")
        print(f"    - schema.json (field definitions)")
        print(f"    - preview.json (sample data)")
        print(f"    - README.txt (folder documentation)")
        print(f"  Total: {len(uploaded_files) + 4} files")
        print(f"  ")
        print(f"  Firestore index: video_analysis/{video_id}")
        print("=" * 70)

        return {
            "video_id": video_id,
            "gcs_base_uri": f"gs://{self.bucket.name}/{gcs_base_path}",
            "uploaded_files": uploaded_files,
            "metadata_uri": f"gs://{self.bucket.name}/{metadata_path}",
            "schema_uri": f"gs://{self.bucket.name}/{schema_path}",
            "preview_uri": f"gs://{self.bucket.name}/{preview_path}",
            "readme_uri": f"gs://{self.bucket.name}/{readme_path}",
            "firestore_path": f"video_analysis/{video_id}"
        }

    def _read_jsonl_files(self, output_dir: str) -> Dict[str, str]:
        """JSONL 파일 경로 찾기"""
        output_path = Path(output_dir)

        files = {
            "hands": output_path / "hands.jsonl",
            "hand_players": output_path / "hand_players.jsonl",
            "actions": output_path / "actions.jsonl"
        }

        # 파일 존재 확인
        for file_type, path in files.items():
            if not path.exists():
                raise FileNotFoundError(f"{file_type} file not found: {path}")

        return {k: str(v) for k, v in files.items()}

    def _count_lines(self, filepath: str) -> int:
        """파일 줄 수 카운트"""
        with open(filepath, 'r', encoding='utf-8') as f:
            return sum(1 for _ in f)

    def _create_metadata(
        self,
        video_id: str,
        tournament_id: str,
        day: int,
        table: int,
        gcs_video_uri: str,
        uploaded_files: Dict,
        jsonl_files: Dict[str, str]
    ) -> Dict:
        """메타데이터 JSON 생성"""
        # 통계 계산
        hands_count = uploaded_files["hands"]["line_count"]
        players_count = uploaded_files["hand_players"]["line_count"]
        actions_count = uploaded_files["actions"]["line_count"]

        return {
            "video_id": video_id,
            "tournament_id": tournament_id,
            "day": day,
            "table": table,
            "gcs_video_uri": gcs_video_uri,
            "analysis_timestamp": datetime.utcnow().isoformat() + "Z",
            "analyzer_version": "0.1.0",
            "gemini_model": "gemini-2.0-flash-exp",
            "files": uploaded_files,
            "statistics": {
                "total_hands": hands_count,
                "total_players": players_count,
                "total_actions": actions_count
            }
        }

    def _create_firestore_index(self, video_id: str, metadata: Dict):
        """Firestore에 메타데이터 인덱스 생성"""
        doc_ref = self.firestore_db.collection("video_analysis").document(video_id)

        # 메인 document
        doc_data = {
            "tournament_id": metadata["tournament_id"],
            "day": metadata["day"],
            "table": metadata["table"],
            "gcs_video_uri": metadata["gcs_video_uri"],
            "gcs_uris": {
                "hands": metadata["files"]["hands"]["uri"],
                "players": metadata["files"]["hand_players"]["uri"],
                "actions": metadata["files"]["actions"]["uri"],
                "metadata": f"gs://{self.bucket.name}/raw/{metadata['tournament_id']}/day{metadata['day']}/table{metadata['table']}/metadata.json"
            },
            "stats": metadata["statistics"],
            "created_at": metadata["analysis_timestamp"],
            "analyzer_version": metadata["analyzer_version"],
            "status": "completed"
        }

        doc_ref.set(doc_data)

    def _send_pubsub_notification(self, video_id: str, metadata: Dict):
        """Pub/Sub 알림 전송 (향후 구현)"""
        # TODO: Pub/Sub 구현
        print(f"      [INFO] Pub/Sub notification skipped (not implemented)")


def main():
    parser = argparse.ArgumentParser(
        description="Upload JSONL files to GCS and create Firestore index"
    )
    parser.add_argument(
        "output_dir",
        help="Output directory containing JSONL files (e.g., output/wsop_2025_day1_table1)"
    )
    parser.add_argument(
        "--bucket",
        default="poker-analysis-data",
        help="GCS bucket name (default: poker-analysis-data)"
    )
    parser.add_argument(
        "--tournament-id",
        required=True,
        help="Tournament ID (e.g., wsop_2025)"
    )
    parser.add_argument(
        "--day",
        type=int,
        required=True,
        help="Day number (e.g., 1)"
    )
    parser.add_argument(
        "--table",
        type=int,
        required=True,
        help="Table number (e.g., 1)"
    )
    parser.add_argument(
        "--gcs-video-uri",
        required=True,
        help="GCS URI of original video (e.g., gs://wsop-archive-raw/video.mp4)"
    )
    parser.add_argument(
        "--notify",
        action="store_true",
        help="Send Pub/Sub notification"
    )

    args = parser.parse_args()

    # Video ID 생성
    video_id = f"{args.tournament_id}_day{args.day}_table{args.table}"

    # 업로드
    uploader = DataUploader(bucket_name=args.bucket)
    result = uploader.upload_analysis_results(
        output_dir=args.output_dir,
        video_id=video_id,
        tournament_id=args.tournament_id,
        day=args.day,
        table=args.table,
        gcs_video_uri=args.gcs_video_uri,
        notify_pubsub=args.notify
    )

    print("\n[SUCCESS] Upload completed!")
    print(f"\nNext steps:")
    print(f"1. View in GCS: https://console.cloud.google.com/storage/browser/{args.bucket}/raw/{args.tournament_id}/day{args.day}/table{args.table}")
    print(f"   - README.txt: Folder documentation")
    print(f"   - schema.json: Field definitions and types")
    print(f"   - preview.json: Sample data (first 5 records per file)")
    print(f"   - metadata.json: Statistics + blind structure")
    print(f"2. View in Firestore: https://console.cloud.google.com/firestore/data/video_analysis/{video_id}")


if __name__ == "__main__":
    main()
