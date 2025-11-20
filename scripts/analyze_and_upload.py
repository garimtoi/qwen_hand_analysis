#!/usr/bin/env python3
"""
영상 분석 후 자동으로 GCS + Firestore에 업로드

One-command pipeline:
    분석 → JSONL 생성 → GCS 업로드 → Firestore 인덱스 생성

Usage:
    python scripts/analyze_and_upload.py \
      "gs://wsop-archive-raw/WSOP_2025_Day1_Table1.mp4" \
      wsop_2025 1 1
"""

import subprocess
import sys
import argparse
from pathlib import Path


def run_command(cmd, description):
    """명령어 실행 및 에러 처리"""
    print(f"\n{'=' * 70}")
    print(f"  {description}")
    print('=' * 70)

    result = subprocess.run(cmd, capture_output=False, text=True)

    if result.returncode != 0:
        print(f"\n[ERROR] {description} failed with exit code {result.returncode}")
        sys.exit(1)

    return result


def main():
    parser = argparse.ArgumentParser(
        description="Analyze video and upload results to GCS + Firestore"
    )
    parser.add_argument(
        "gcs_video_uri",
        help="GCS URI of video to analyze (e.g., gs://wsop-archive-raw/video.mp4)"
    )
    parser.add_argument(
        "tournament_id",
        help="Tournament ID (e.g., wsop_2025)"
    )
    parser.add_argument(
        "day",
        type=int,
        help="Day number (e.g., 1)"
    )
    parser.add_argument(
        "table",
        type=int,
        help="Table number (e.g., 1)"
    )
    parser.add_argument(
        "--bucket",
        default="poker-analysis-data",
        help="GCS bucket name (default: poker-analysis-data)"
    )
    parser.add_argument(
        "--no-slack",
        action="store_true",
        help="Disable Slack notifications"
    )
    parser.add_argument(
        "--skip-analysis",
        action="store_true",
        help="Skip analysis (only upload existing JSONL)"
    )

    args = parser.parse_args()

    # Video ID 생성
    video_id = f"{args.tournament_id}_day{args.day}_table{args.table}"
    output_dir = f"output/{video_id}"

    print("=" * 70)
    print("  Complete Pipeline: Analyze → Upload")
    print("=" * 70)
    print(f"Video URI: {args.gcs_video_uri}")
    print(f"Video ID: {video_id}")
    print(f"Output Dir: {output_dir}")
    print(f"GCS Bucket: gs://{args.bucket}")
    print("=" * 70)

    # Step 1: 분석 (선택적)
    if not args.skip_analysis:
        analyze_cmd = [
            sys.executable,
            "scripts/analyze_monitored.py",
            args.gcs_video_uri,
            "--tournament-id", args.tournament_id,
            "--day", str(args.day),
            "--table", str(args.table)
        ]

        if args.no_slack:
            analyze_cmd.append("--no-slack")

        run_command(analyze_cmd, "Step 1/2: Analyzing video with Gemini")
    else:
        print(f"\n[INFO] Skipping analysis (using existing JSONL in {output_dir})")

    # JSONL 파일 존재 확인
    output_path = Path(output_dir)
    if not output_path.exists():
        print(f"\n[ERROR] Output directory not found: {output_dir}")
        print(f"[INFO] Run without --skip-analysis to analyze the video first")
        sys.exit(1)

    required_files = ["hands.jsonl", "hand_players.jsonl", "actions.jsonl"]
    missing_files = []
    for filename in required_files:
        if not (output_path / filename).exists():
            missing_files.append(filename)

    if missing_files:
        print(f"\n[ERROR] Missing JSONL files: {', '.join(missing_files)}")
        print(f"[INFO] Run without --skip-analysis to generate JSONL files")
        sys.exit(1)

    # Step 2: 업로드
    upload_cmd = [
        sys.executable,
        "scripts/upload_to_gcs.py",
        output_dir,
        "--bucket", args.bucket,
        "--tournament-id", args.tournament_id,
        "--day", str(args.day),
        "--table", str(args.table),
        "--gcs-video-uri", args.gcs_video_uri
    ]

    run_command(upload_cmd, "Step 2/2: Uploading to GCS + Firestore")

    # 완료
    print("\n" + "=" * 70)
    print("  Pipeline Complete!")
    print("=" * 70)
    print(f"✅ Video analyzed: {args.gcs_video_uri}")
    print(f"✅ JSONL generated: {output_dir}")
    print(f"✅ Uploaded to GCS: gs://{args.bucket}/raw/{args.tournament_id}/day{args.day}/table{args.table}")
    print(f"✅ Firestore index: video_analysis/{video_id}")
    print("=" * 70)

    print(f"\nNext steps:")
    print(f"1. View in GCS: https://console.cloud.google.com/storage/browser/{args.bucket}/raw/{args.tournament_id}/day{args.day}/table{args.table}")
    print(f"2. View in Firestore: https://console.cloud.google.com/firestore/data/video_analysis/{video_id}")
    print(f"3. Download in Python:")
    print(f"   >>> from scripts.downstream_data_consumer import PokerDataConsumer")
    print(f"   >>> consumer = PokerDataConsumer()")
    print(f"   >>> hands = consumer.download_hands('{video_id}')")


if __name__ == "__main__":
    main()
