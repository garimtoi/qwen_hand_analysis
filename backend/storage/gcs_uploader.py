"""
GCS Uploader - 분석 결과를 GCS에 업로드
"""

import os
import json
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime
from google.cloud import storage


class GCSUploader:
    """GCS에 분석 결과 업로드"""

    def __init__(
        self,
        bucket_name: str = None,
        credentials_path: str = None
    ):
        """
        Initialize GCS uploader

        Args:
            bucket_name: GCS bucket name (기본값: 환경변수에서 읽음)
            credentials_path: Service account JSON path (기본값: 환경변수에서 읽음)
        """
        self.bucket_name = bucket_name or os.getenv("GCS_RESULTS_BUCKET", "wsop-analysis-results")
        self.credentials_path = credentials_path or os.getenv("GOOGLE_APPLICATION_CREDENTIALS")

        if not self.credentials_path:
            raise ValueError("GOOGLE_APPLICATION_CREDENTIALS not set")

        # GCS 클라이언트 초기화
        self.client = storage.Client.from_service_account_json(self.credentials_path)
        self.bucket = self.client.bucket(self.bucket_name)

    def upload_results(
        self,
        video_id: str,
        hands: List[Dict],
        validation_summary: Dict = None,
        source_gcs_uri: str = None
    ) -> Dict[str, str]:
        """
        Upload analysis results to GCS

        Args:
            video_id: Video identifier (e.g., "wsop_archive_day1_table1")
            hands: List of analyzed hands with validation metadata
            validation_summary: Validation summary statistics
            source_gcs_uri: Source video GCS URI

        Returns:
            Dict with uploaded file URIs
        """
        print(f"\n[*] Uploading results to GCS...")
        print(f"    Bucket: gs://{self.bucket_name}/{video_id}/")

        uploaded_files = {}

        # 1. Upload hands.jsonl
        hands_uri = self._upload_jsonl(
            data=hands,
            blob_path=f"{video_id}/hands.jsonl",
            description="hands data"
        )
        uploaded_files['hands'] = hands_uri

        # 2. Upload hand_players.jsonl
        players = self._extract_players(hands)
        players_uri = self._upload_jsonl(
            data=players,
            blob_path=f"{video_id}/hand_players.jsonl",
            description="players data"
        )
        uploaded_files['players'] = players_uri

        # 3. Upload validation report
        if validation_summary:
            validation_uri = self._upload_json(
                data=validation_summary,
                blob_path=f"{video_id}/validation_report.json",
                description="validation report"
            )
            uploaded_files['validation'] = validation_uri

        # 4. Upload metadata
        metadata = self._create_metadata(
            video_id=video_id,
            hands_count=len(hands),
            source_uri=source_gcs_uri,
            validation_summary=validation_summary
        )
        metadata_uri = self._upload_json(
            data=metadata,
            blob_path=f"{video_id}/metadata.json",
            description="metadata"
        )
        uploaded_files['metadata'] = metadata_uri

        print(f"    [OK] Uploaded {len(uploaded_files)} files")
        return uploaded_files

    def _upload_jsonl(
        self,
        data: List[Dict],
        blob_path: str,
        description: str
    ) -> str:
        """Upload JSONL file to GCS"""
        # Convert to JSONL string
        jsonl_content = "\n".join([json.dumps(item, ensure_ascii=False) for item in data])

        # Upload
        blob = self.bucket.blob(blob_path)
        blob.upload_from_string(
            jsonl_content,
            content_type='application/x-ndjson'
        )

        uri = f"gs://{self.bucket_name}/{blob_path}"
        print(f"    [OK] {description}: {uri}")
        return uri

    def _upload_json(
        self,
        data: Dict,
        blob_path: str,
        description: str
    ) -> str:
        """Upload JSON file to GCS"""
        # Convert to JSON string
        json_content = json.dumps(data, ensure_ascii=False, indent=2)

        # Upload
        blob = self.bucket.blob(blob_path)
        blob.upload_from_string(
            json_content,
            content_type='application/json'
        )

        uri = f"gs://{self.bucket_name}/{blob_path}"
        print(f"    [OK] {description}: {uri}")
        return uri

    def _extract_players(self, hands: List[Dict]) -> List[Dict]:
        """Extract players data from hands"""
        players = []

        for hand in hands:
            hand_id = hand.get('hand_id')
            for player in hand.get('players', []):
                player_data = {
                    'hand_id': hand_id,
                    'player_name': player.get('name'),
                    'seat_no': player.get('seat'),
                    'hole_cards': player.get('hole_cards'),
                    'hole_cards_visible': player.get('hole_cards') is not None,
                    'starting_stack_bb': player.get('starting_stack_bb'),
                    'ending_stack_bb': player.get('ending_stack_bb'),
                    'stack_change_bb': self._calculate_stack_change(player),
                    'is_winner': player.get('is_winner', False),
                    'final_hand': player.get('final_hand'),
                    'starting_stack_display': None,  # TODO: Convert from bb
                    'ending_stack_display': None,
                    'stack_change_display': None
                }
                players.append(player_data)

        return players

    def _calculate_stack_change(self, player: Dict) -> Optional[float]:
        """Calculate stack change"""
        starting = player.get('starting_stack_bb')
        ending = player.get('ending_stack_bb')

        if starting is not None and ending is not None:
            return ending - starting
        return None

    def _create_metadata(
        self,
        video_id: str,
        hands_count: int,
        source_uri: str = None,
        validation_summary: Dict = None
    ) -> Dict:
        """Create metadata file"""
        metadata = {
            'video_id': video_id,
            'source_video_uri': source_uri,
            'analysis_timestamp': datetime.utcnow().isoformat() + 'Z',
            'hands_count': hands_count,
            'analyzer': 'Gemini 2.0 Flash (Vertex AI)',
            'prompt_version': 'v4',
            'validation': validation_summary or {},
            'schema_version': '1.0'
        }
        return metadata

    def upload_local_directory(
        self,
        local_dir: str,
        video_id: str
    ) -> Dict[str, str]:
        """
        Upload entire local directory to GCS

        Args:
            local_dir: Path to local directory (e.g., "output/wsop_archive_day1_table1")
            video_id: Video identifier

        Returns:
            Dict with uploaded file URIs
        """
        local_path = Path(local_dir)
        if not local_path.exists():
            raise ValueError(f"Directory not found: {local_dir}")

        print(f"\n[*] Uploading directory to GCS...")
        print(f"    Local: {local_dir}")
        print(f"    GCS: gs://{self.bucket_name}/{video_id}/")

        uploaded_files = {}

        # Upload all files in directory
        for file_path in local_path.glob("*"):
            if file_path.is_file():
                blob_path = f"{video_id}/{file_path.name}"
                blob = self.bucket.blob(blob_path)

                # Determine content type
                content_type = self._get_content_type(file_path.suffix)

                # Upload
                blob.upload_from_filename(str(file_path), content_type=content_type)

                uri = f"gs://{self.bucket_name}/{blob_path}"
                uploaded_files[file_path.stem] = uri
                print(f"    [OK] {file_path.name}: {uri}")

        print(f"    [OK] Uploaded {len(uploaded_files)} files")
        return uploaded_files

    def _get_content_type(self, suffix: str) -> str:
        """Get content type from file suffix"""
        content_types = {
            '.json': 'application/json',
            '.jsonl': 'application/x-ndjson',
            '.txt': 'text/plain',
            '.md': 'text/markdown'
        }
        return content_types.get(suffix.lower(), 'application/octet-stream')


def upload_analysis_results(
    video_id: str,
    hands: List[Dict],
    validation_summary: Dict = None,
    source_gcs_uri: str = None,
    bucket_name: str = None
) -> Dict[str, str]:
    """
    Convenience function to upload analysis results

    Args:
        video_id: Video identifier
        hands: List of analyzed hands
        validation_summary: Validation summary
        source_gcs_uri: Source video URI
        bucket_name: GCS bucket name (optional)

    Returns:
        Dict with uploaded file URIs
    """
    uploader = GCSUploader(bucket_name=bucket_name)
    return uploader.upload_results(
        video_id=video_id,
        hands=hands,
        validation_summary=validation_summary,
        source_gcs_uri=source_gcs_uri
    )
