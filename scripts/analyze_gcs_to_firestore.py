"""
GCS 영상 → Gemini 분석 → Firestore 직접 저장

로컬 JSONL 저장 없이 바로 Firestore에 저장합니다.
"""

import os
import sys
import time
import argparse
from pathlib import Path
from dotenv import load_dotenv
from typing import Optional

sys.path.insert(0, str(Path(__file__).parent.parent))
load_dotenv()

try:
    import vertexai
    from vertexai.generative_models import GenerativeModel, Part
except ImportError:
    print("[ERROR] Vertex AI SDK not installed")
    print("Install with: pip install google-cloud-aiplatform")
    sys.exit(1)

from backend.prompts.master_prompt import get_prompt
from backend.parsers.json_parser import parse_json_response
from backend.storage.firestore_writer import FirestoreWriter

# Configuration
GCP_PROJECT_ID = os.getenv("GCP_PROJECT_ID")
GCP_LOCATION = os.getenv("GCP_LOCATION", "us-central1")


def analyze_and_save_to_firestore(
    gcs_uri: str,
    tournament_id: str,
    day: int,
    table: int,
    small_blind: int = 50,
    big_blind: int = 100,
    ante: int = 0,
    save_local_jsonl: bool = False
):
    """
    GCS 영상 분석 → Firestore 직접 저장

    Args:
        gcs_uri: GCS URI (예: gs://bucket/video.mp4)
        tournament_id: 토너먼트 ID (예: wsop_2025)
        day: Day 번호
        table: 테이블 번호
        small_blind: Small blind 값
        big_blind: Big blind 값
        ante: Ante 값
        save_local_jsonl: 로컬 JSONL 저장 여부 (디버깅용)

    Returns:
        video_id
    """
    if not GCP_PROJECT_ID:
        raise ValueError("GCP_PROJECT_ID not set in .env file")

    print(f"\n{'='*70}")
    print(f"  GCS → Gemini → Firestore Pipeline")
    print(f"{'='*70}\n")
    print(f"GCS URI: {gcs_uri}")
    print(f"Tournament: {tournament_id} (Day {day}, Table {table})")
    print(f"Blinds: {small_blind}/{big_blind} (Ante: {ante})")
    print(f"Save local JSONL: {save_local_jsonl}")
    print(f"Project: {GCP_PROJECT_ID}")
    print()

    # Video ID 생성
    video_id = f"{tournament_id}_day{day}_table{table}"

    # === Phase 1: Vertex AI 초기화 ===
    print("[1/6] Initializing Vertex AI...")
    vertexai.init(project=GCP_PROJECT_ID, location=GCP_LOCATION)
    model = GenerativeModel("gemini-2.0-flash-exp")
    print("      [OK] Vertex AI initialized")

    # === Phase 2: GCS 영상 로드 ===
    print("\n[2/6] Loading video from GCS...")
    video_part = Part.from_uri(uri=gcs_uri, mime_type="video/mp4")
    print(f"      [OK] Video loaded (NO UPLOAD needed!)")

    # === Phase 3: Gemini 분석 ===
    print("\n[3/6] Analyzing with Gemini 2.0 Flash...")
    prompt = get_prompt(
        version="v4",
        tournament_id=tournament_id,
        day=day,
        table_no=table
    )
    print(f"      Prompt version: v4")
    print(f"      Analyzing...")

    start_time = time.time()

    response = model.generate_content(
        [video_part, prompt],
        generation_config={
            "temperature": 0.1,
            "max_output_tokens": 8192
        }
    )

    analysis_time = time.time() - start_time
    print(f"      [OK] Analysis completed in {analysis_time:.1f}s")

    # === Phase 4: 응답 파싱 ===
    print("\n[4/6] Parsing Gemini response...")
    try:
        hands = parse_json_response(
            response.text,
            video_id=video_id,
            tournament_id=tournament_id,
            day=day,
            table_no=table
        )
        print(f"      [OK] Parsed {len(hands)} hands")
    except Exception as e:
        print(f"      [ERROR] Parsing failed: {e}")
        raise

    # === Phase 5: Firestore 저장 ===
    print("\n[5/6] Saving to Firestore...")
    writer = FirestoreWriter(project_id=GCP_PROJECT_ID)

    # 5.1. 영상 메타데이터 저장
    print("      [5.1/6] Saving video metadata...")
    writer.save_video_metadata(
        video_id=video_id,
        tournament_id=tournament_id,
        day=day,
        table=table,
        gcs_uri=gcs_uri,
        blind_structure={
            'small_blind': small_blind,
            'big_blind': big_blind,
            'ante': ante
        },
        video_info={
            'gcs_uri': gcs_uri,
            # duration은 hands에서 계산 가능
        },
        analysis_info={
            'gemini_model': 'gemini-2.0-flash-exp',
            'prompt_version': 'v4',
            'analyzed_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
            'hands_detected': len(hands),
            'analysis_time_sec': round(analysis_time, 1)
        },
        stats={
            'total_hands': len(hands),
            'total_players': 0,  # 업데이트 예정
            'total_actions': 0   # 업데이트 예정
        }
    )

    # 5.2. 핸드 데이터 저장 (PHH v3.0 format)
    print(f"      [5.2/6] Saving {len(hands)} hands (PHH format)...")

    blind_structure = {
        'small_blind': small_blind,
        'big_blind': big_blind,
        'ante': ante
    }

    for i, hand in enumerate(hands, 1):
        # Convert Hand object to dict if needed
        hand_dict = hand.model_dump() if hasattr(hand, 'model_dump') else hand

        # Save with PHH format
        writer.save_hand_phh(
            hand_dict=hand_dict,
            video_id=video_id,
            blind_structure=blind_structure
        )

        if i % 5 == 0 or i == len(hands):
            print(f"            Progress: {i}/{len(hands)} hands saved (PHH)")

    # 5.3. 통계 업데이트
    print("      [5.3/6] Updating video statistics...")
    # NOTE: PHH migration - stats are in video metadata already
    # writer.update_video_stats(video_id, hands)  # Method removed in PHH migration
    print(f"      [OK] Stats already in video metadata")

    print(f"      [OK] All data saved to Firestore (PHH v3.0)!")

    # === Phase 6: 로컬 JSONL 저장 (Optional) ===
    if save_local_jsonl:
        print("\n[6/6] Saving local JSONL (backup)...")
        from backend.parsers.jsonl_converter import convert_and_save

        output_dir = Path("output") / video_id
        convert_and_save(
            hands=hands,
            output_dir=str(output_dir),
            video_id=video_id
        )
        print(f"      [OK] JSONL saved to: {output_dir}")
    else:
        print("\n[6/6] Skipping local JSONL (not requested)")

    # === 완료 ===
    print(f"\n{'='*70}")
    print(f"  Pipeline Complete!")
    print(f"{'='*70}")
    print(f"Video ID: {video_id}")
    print(f"Hands analyzed: {len(hands)}")
    print(f"Firestore path: videos/{video_id}")
    print(f"Firestore collection: hands (filter: video_id == '{video_id}')")
    print()
    print(f"View in Firestore Console:")
    print(f"https://console.cloud.google.com/firestore/data/videos/{video_id}?project={GCP_PROJECT_ID}")
    print(f"{'='*70}\n")

    return video_id


def main():
    parser = argparse.ArgumentParser(
        description="GCS 영상 → Gemini 분석 → Firestore 직접 저장"
    )

    # 필수 인자
    parser.add_argument(
        "gcs_uri",
        help="GCS URI (예: gs://bucket/video.mp4)"
    )
    parser.add_argument(
        "--tournament-id",
        required=True,
        help="토너먼트 ID (예: wsop_2025)"
    )
    parser.add_argument(
        "--day",
        type=int,
        required=True,
        help="Day 번호 (예: 1)"
    )
    parser.add_argument(
        "--table",
        type=int,
        required=True,
        help="테이블 번호 (예: 1)"
    )

    # 블라인드 구조
    parser.add_argument(
        "--small-blind",
        type=int,
        default=50,
        help="Small blind (기본값: 50)"
    )
    parser.add_argument(
        "--big-blind",
        type=int,
        default=100,
        help="Big blind (기본값: 100)"
    )
    parser.add_argument(
        "--ante",
        type=int,
        default=0,
        help="Ante (기본값: 0)"
    )

    # 옵션
    parser.add_argument(
        "--save-local",
        action="store_true",
        help="로컬 JSONL도 저장 (디버깅용)"
    )

    args = parser.parse_args()

    # 실행
    try:
        video_id = analyze_and_save_to_firestore(
            gcs_uri=args.gcs_uri,
            tournament_id=args.tournament_id,
            day=args.day,
            table=args.table,
            small_blind=args.small_blind,
            big_blind=args.big_blind,
            ante=args.ante,
            save_local_jsonl=args.save_local
        )

        print("[SUCCESS] Pipeline completed successfully!")
        return 0

    except Exception as e:
        print(f"\n[ERROR] Pipeline failed: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit(main())
