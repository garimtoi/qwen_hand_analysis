"""
Vertex AI를 사용하여 GCS 영상을 직접 분석 (업로드 불필요)
"""

import os
import sys
import time
from pathlib import Path
from dotenv import load_dotenv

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
from backend.parsers.jsonl_converter import convert_and_save
from backend.validation.validators import ValidationPipeline
from backend.validation.post_processor import PostProcessor
from backend.storage.firestore_writer import FirestoreWriter
from backend.storage.gcs_uploader import GCSUploader

# Configuration
GCP_PROJECT_ID = os.getenv("GCP_PROJECT_ID")
GCP_LOCATION = os.getenv("GCP_LOCATION", "us-central1")
GCS_RESULTS_BUCKET = os.getenv("GCS_RESULTS_BUCKET", "wsop-analysis-results")


def analyze_gcs_video_direct(
    gcs_uri: str,
    tournament_id: str = "wsop_archive",
    day: int = 1,
    table_no: int = 1,
    small_blind: int = 50,
    big_blind: int = 100,
    ante: int = 0,
    upload_to_gcs: bool = True
):
    """
    GCS 영상을 Vertex AI로 직접 분석 (업로드 불필요)

    Args:
        gcs_uri: GCS URI (예: gs://bucket/video.mp4)
        tournament_id: 토너먼트 ID
        day: Day 번호
        table_no: 테이블 번호
        small_blind: Small blind 값
        big_blind: Big blind 값
        ante: Ante 값
        upload_to_gcs: GCS에 결과 업로드 여부 (기본값: True)

    Returns:
        분석된 Hand 리스트
    """
    if not GCP_PROJECT_ID:
        raise ValueError("GCP_PROJECT_ID not set in .env file")

    print(f"\n{'='*60}")
    print(f"[*] Analyzing GCS video with Vertex AI (NO UPLOAD)")
    print(f"{'='*60}\n")
    print(f"GCS URI: {gcs_uri}")
    print(f"Project: {GCP_PROJECT_ID}")
    print(f"Location: {GCP_LOCATION}")
    print()

    # Vertex AI 초기화
    print("[1/4] Initializing Vertex AI...")
    vertexai.init(project=GCP_PROJECT_ID, location=GCP_LOCATION)
    print("      [OK] Vertex AI initialized")

    # 모델 로드 (Gemini 2.0 Flash)
    model = GenerativeModel("gemini-2.0-flash-exp")

    # GCS URI로 Part 생성 (업로드 불필요!)
    print("\n[2/4] Creating video part from GCS URI...")
    video_part = Part.from_uri(
        uri=gcs_uri,
        mime_type="video/mp4"
    )
    print(f"      [OK] Video part created (NO UPLOAD needed!)")

    # 프롬프트 생성
    print("\n[3/4] Generating analysis prompt...")
    prompt = get_prompt(
        version="v4",  # Strict Validation (최신)
        tournament_id=tournament_id,
        day=day,
        table_no=table_no
    )
    print(f"      [OK] Prompt version: v4 (Strict Validation)")
    print(f"      Prompt length: {len(prompt)} characters")

    # 분석 시작
    print("\n[4/4] Analyzing video with Gemini 2.0 Flash...")
    print("      (This may take several minutes for large videos)")

    start_time = time.time()

    response = model.generate_content(
        [video_part, prompt],
        generation_config={
            "temperature": 0.1,
            "max_output_tokens": 8192,
        }
    )

    elapsed = time.time() - start_time
    print(f"      [OK] Analysis complete in {elapsed:.2f} seconds")

    # JSON 파싱
    print("\n[5/7] Parsing JSON response...")
    hands_objects = parse_json_response(response.text)
    print(f"      [OK] Detected {len(hands_objects)} hands")

    # Convert Hand objects to dicts for processing
    video_id = f"{tournament_id}_day{day}_table{table_no}"
    hands = []
    for i, hand_obj in enumerate(hands_objects, 1):
        hand_dict = hand_obj.model_dump()
        # Generate hand_id if missing
        if not hand_dict.get('hand_id'):
            hand_dict['hand_id'] = f"{video_id}_h{i:03d}"

        # Also add hand_id to each player for foreign key reference
        if 'players' in hand_dict and isinstance(hand_dict['players'], list):
            for player in hand_dict['players']:
                if isinstance(player, dict) and not player.get('hand_id'):
                    player['hand_id'] = hand_dict['hand_id']

        hands.append(hand_dict)

    # Post-processing (자동 수정)
    print("\n[6/7] Applying post-processing fixes...")
    post_processor = PostProcessor()
    hands_with_fixes = post_processor.process(hands)

    total_fixes = sum(h.get('auto_fixes_count', 0) for h in hands_with_fixes)
    print(f"      [OK] Applied {total_fixes} automatic fixes")

    # Validation (검증)
    print("\n[7/7] Running validation pipeline...")
    validator = ValidationPipeline()
    validated_hands = validator.validate(hands_with_fixes)

    # Validation 통계
    total_errors = sum(h.get('validation_errors_count', 0) for h in validated_hands)
    total_warnings = sum(h.get('validation_warnings_count', 0) for h in validated_hands)
    avg_confidence = sum(h.get('confidence', 0) for h in validated_hands) / len(validated_hands) if validated_hands else 0

    print(f"      [OK] Validation complete:")
    print(f"           Errors: {total_errors}")
    print(f"           Warnings: {total_warnings}")
    print(f"           Avg Confidence: {avg_confidence:.2f}")

    # 낮은 confidence 경고
    low_confidence_hands = [h for h in validated_hands if h.get('confidence', 1.0) < 0.7]
    if low_confidence_hands:
        print(f"\n      [WARNING] {len(low_confidence_hands)} hands have confidence < 0.7:")
        for h in low_confidence_hands:
            print(f"        - Hand #{h['hand_number']}: confidence={h['confidence']:.2f}")

    hands = validated_hands

    # 결과 출력
    print(f"\n{'='*60}")
    print(f"ANALYSIS RESULTS")
    print(f"{'='*60}")
    print(f"GCS URI: {gcs_uri}")
    print(f"Total hands: {len(hands)}")
    print(f"Analysis time: {elapsed:.2f} seconds")
    print(f"Upload time: 0 seconds (GCS direct access!)")
    print(f"Average per hand: {elapsed/len(hands):.2f} seconds" if hands else "N/A")
    print(f"\nValidation Summary:")
    print(f"  Total fixes applied: {total_fixes}")
    print(f"  Total errors: {total_errors}")
    print(f"  Total warnings: {total_warnings}")
    print(f"  Average confidence: {avg_confidence:.2f}")

    # 첫 3개 핸드 요약 (with validation info)
    if hands:
        print(f"\nFirst 3 hands summary (with validation):")
        for i, hand in enumerate(hands[:3], 1):
            print(f"\n  Hand #{hand.get('hand_number', i)}:")
            print(f"    Time: {hand.get('start_sec', 0):.1f}s - {hand.get('end_sec', 0):.1f}s")
            board = hand.get('board_cards', [])
            print(f"    Board: {', '.join(board) if board else 'N/A'}")
            print(f"    Players: {len(hand.get('players', []))}")
            if hand.get('winner'):
                print(f"    Winner: {hand['winner']}")

            # Validation info
            confidence = hand.get('confidence', 0)
            errors = hand.get('validation_errors_count', 0)
            warnings = hand.get('validation_warnings_count', 0)
            fixes = hand.get('auto_fixes_count', 0)

            print(f"    Confidence: {confidence:.2f} (errors: {errors}, warnings: {warnings}, fixes: {fixes})")

            # Show validation issues if any
            issues = hand.get('validation_issues', [])
            if issues:
                print(f"    Issues:")
                for issue in issues[:3]:  # Show max 3 issues
                    print(f"      - [{issue['severity'].upper()}] {issue['message']}")
                if len(issues) > 3:
                    print(f"      ... and {len(issues)-3} more issues")

    # Firestore 업로드 (PRIMARY)
    print(f"\n{'='*60}")
    print(f"FIRESTORE UPLOAD")
    print(f"{'='*60}")

    try:
        video_id = f"{tournament_id}_day{day}_table{table_no}"
        firestore_writer = FirestoreWriter()

        # 1. 영상 메타데이터 저장
        print(f"[1/2] Saving video metadata...")
        firestore_writer.save_video_metadata(
            video_id=video_id,
            tournament_id=tournament_id,
            day=day,
            table=table_no,
            gcs_uri=gcs_uri,
            blind_structure={
                'small_blind': small_blind,
                'big_blind': big_blind,
                'ante': ante or 0
            },
            video_info={
                'duration_sec': 0,  # Will be updated if available
                'analyzed_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
            },
            analysis_info={
                'gemini_model': 'gemini-1.5-flash',
                'analyzed_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                'hands_detected': len(hands),
                'total_fixes': total_fixes,
                'total_errors': total_errors,
                'total_warnings': total_warnings,
                'average_confidence': avg_confidence
            },
            stats={
                'total_hands': len(hands),
                'total_players': sum(len(h.get('players', [])) for h in hands),
                'total_actions': 0  # Will be counted if needed
            }
        )
        print(f"      [OK] Video metadata saved")

        # 2. 핸드 데이터 저장
        print(f"[2/2] Saving {len(hands)} hands...")
        for i, hand_dict in enumerate(hands, 1):
            firestore_writer.save_hand_dict(
                hand_dict=hand_dict,
                video_id=video_id,
                big_blind=big_blind,
                summary=None,  # Will add later for vector search
                embedding=None  # Will add later for vector search
            )

            if i % 10 == 0:
                print(f"      Progress: {i}/{len(hands)} hands saved")

        print(f"      [OK] All hands saved to Firestore")
        print(f"\n[OK] Firestore upload complete!")
        print(f"   View at: https://console.firebase.google.com/project/{firestore_writer.project_id}/firestore")

    except Exception as e:
        print(f"\n[ERROR] Firestore upload failed: {e}")
        import traceback
        traceback.print_exc()
        print("\nResults will be returned but not saved to Firestore")

    # GCS 업로드 (SECONDARY - JSONL 백업용)
    if upload_to_gcs:
        try:
            # Validation summary 생성
            validation_summary = {
                'total_hands': len(hands),
                'total_fixes': total_fixes,
                'total_errors': total_errors,
                'total_warnings': total_warnings,
                'average_confidence': avg_confidence,
                'low_confidence_hands': len(low_confidence_hands),
                'needs_qc_review': len(low_confidence_hands),
                'timestamp': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
            }

            # GCS 업로드
            video_id = f"{tournament_id}_day{day}_table{table_no}"
            uploader = GCSUploader(bucket_name=GCS_RESULTS_BUCKET)
            uploaded_files = uploader.upload_results(
                video_id=video_id,
                hands=hands,
                validation_summary=validation_summary,
                source_gcs_uri=gcs_uri
            )

            print(f"\n{'='*60}")
            print(f"GCS JSONL BACKUP COMPLETE")
            print(f"{'='*60}")
            for file_type, uri in uploaded_files.items():
                print(f"{file_type}: {uri}")

        except Exception as e:
            print(f"\n[WARNING] GCS backup failed: {e}")
            print("Results are saved in Firestore")

    return hands


def main():
    """
    메인 실행
    """
    import argparse

    parser = argparse.ArgumentParser(description="Analyze GCS video with Vertex AI (direct access)")
    parser.add_argument("gcs_uri", help="GCS URI (e.g., gs://bucket/video.mp4)")
    parser.add_argument("--tournament-id", default="wsop_archive", help="Tournament ID")
    parser.add_argument("--day", type=int, default=1, help="Day number")
    parser.add_argument("--table", type=int, default=1, help="Table number")
    parser.add_argument("--small-blind", type=int, default=50, help="Small blind value (default: 50)")
    parser.add_argument("--big-blind", type=int, default=100, help="Big blind value (default: 100)")
    parser.add_argument("--ante", type=int, default=0, help="Ante value (default: 0)")
    parser.add_argument("--output-dir", default="output", help="Output directory for local JSONL (deprecated)")
    parser.add_argument("--no-gcs-upload", action="store_true", help="Disable GCS upload (save locally)")

    args = parser.parse_args()

    try:
        # 분석 실행
        hands = analyze_gcs_video_direct(
            gcs_uri=args.gcs_uri,
            tournament_id=args.tournament_id,
            day=args.day,
            table_no=args.table,
            small_blind=args.small_blind,
            big_blind=args.big_blind,
            ante=args.ante,
            upload_to_gcs=not args.no_gcs_upload
        )

        # 로컬 저장 (옵션)
        if args.no_gcs_upload:
            video_id = f"{args.tournament_id}_day{args.day}_table{args.table}"
            output_dir = os.path.join(args.output_dir, video_id)

            print(f"\n[*] Saving results locally to {output_dir}...")
            convert_and_save(hands, video_id=video_id, output_dir=output_dir)
            print(f"    [OK] Saved to {output_dir}/")

        print(f"\n{'='*60}")
        print("DONE!")
        print(f"{'='*60}\n")

        print("\n[*] Key Benefits:")
        print("    Video analysis: 0 seconds upload time (GCS direct access)")
        print("    Results storage: Direct to GCS (no local storage)")
        print("    Ready for search project!")

    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
