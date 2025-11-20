"""
로컬 영상 파일을 Gemini API로 분석
"""

import os
import sys
import time
from pathlib import Path
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).parent.parent))
load_dotenv()

import google.generativeai as genai
from backend.prompts.master_prompt import get_prompt
from backend.parsers.json_parser import parse_json_response
from backend.parsers.jsonl_converter import convert_and_save


def analyze_local_video(
    video_path: str,
    tournament_id: str = "wsop_archive",
    day: int = 1,
    table_no: int = 1,
    expected_hands: int = None
):
    """
    로컬 영상 파일을 Gemini API로 분석

    Args:
        video_path: 로컬 영상 파일 경로
        tournament_id: 토너먼트 ID
        day: Day 번호
        table_no: 테이블 번호
        expected_hands: 예상 핸드 수

    Returns:
        분석된 Hand 리스트
    """
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY not set in .env file")

    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Video file not found: {video_path}")

    # 파일 크기 확인
    file_size_mb = os.path.getsize(video_path) / (1024 * 1024)

    print(f"\n{'='*60}")
    print(f"[*] Analyzing local video")
    print(f"{'='*60}\n")
    print(f"Video: {video_path}")
    print(f"Size: {file_size_mb:.2f} MB")
    print()

    # Gemini API 초기화
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel("gemini-1.5-flash")

    # 영상 업로드
    print("[1/4] Uploading video to Gemini...")
    print("      (This may take several minutes for large videos)")
    upload_start = time.time()

    video_file = genai.upload_file(path=video_path, resumable=True)

    # ACTIVE 상태 대기
    print(f"      File URI: {video_file.name}")
    print(f"      Waiting for processing...")

    while video_file.state.name != "ACTIVE":
        time.sleep(10)
        video_file = genai.get_file(name=video_file.name)
        print(f"      Status: {video_file.state.name}")

    upload_time = time.time() - upload_start
    print(f"      [OK] Video uploaded and ready!")
    print(f"      Upload + Processing time: {upload_time:.2f}s")

    # 프롬프트 생성
    print("\n[2/4] Generating analysis prompt...")
    prompt = get_prompt(
        tournament_id=tournament_id,
        day=day,
        table_no=table_no,
        expected_hands=expected_hands
    )
    print(f"      Prompt length: {len(prompt)} characters")

    # 분석 시작
    print("\n[3/4] Analyzing video with Gemini 1.5 Flash...")
    print(f"      (This may take several minutes for {file_size_mb:.0f} MB video)")

    start_time = time.time()

    response = model.generate_content(
        [video_file, prompt],
        generation_config={
            "temperature": 0.1,
            "max_output_tokens": 8192,
        }
    )

    elapsed = time.time() - start_time
    print(f"      [OK] Analysis complete in {elapsed:.2f} seconds")

    # JSON 파싱
    print("\n[4/4] Parsing JSON response...")
    hands = parse_json_response(response.text)
    print(f"      Detected {len(hands)} hands")

    # 결과 출력
    print(f"\n{'='*60}")
    print(f"ANALYSIS RESULTS")
    print(f"{'='*60}")
    print(f"Video size: {file_size_mb:.2f} MB")
    print(f"Total hands: {len(hands)}")
    print(f"Upload time: {upload_time:.2f} seconds")
    print(f"Analysis time: {elapsed:.2f} seconds")
    print(f"Total time: {upload_time + elapsed:.2f} seconds")
    print(f"Average per hand: {elapsed/len(hands):.2f} seconds" if hands else "N/A")

    # 첫 5개 핸드 요약
    if hands:
        print(f"\nFirst 5 hands summary:")
        for i, hand in enumerate(hands[:5], 1):
            print(f"\n  Hand #{hand.hand_number}:")
            print(f"    Time: {hand.start_sec:.1f}s - {hand.end_sec:.1f}s")
            print(f"    Board: {', '.join(hand.board_cards) if hand.board_cards else 'N/A'}")
            print(f"    Players: {len(hand.players)}")
            if hand.winner:
                print(f"    Winner: {hand.winner}")

    return hands


def main():
    """
    메인 실행
    """
    import argparse

    parser = argparse.ArgumentParser(description="Analyze local video with Gemini API")
    parser.add_argument("video_path", help="Path to local video file")
    parser.add_argument("--tournament-id", default="wsop_archive", help="Tournament ID")
    parser.add_argument("--day", type=int, default=1, help="Day number")
    parser.add_argument("--table", type=int, default=1, help="Table number")
    parser.add_argument("--expected-hands", type=int, help="Expected number of hands")
    parser.add_argument("--output-dir", default="output", help="Output directory for JSONL")

    args = parser.parse_args()

    try:
        # 분석 실행
        hands = analyze_local_video(
            video_path=args.video_path,
            tournament_id=args.tournament_id,
            day=args.day,
            table_no=args.table,
            expected_hands=args.expected_hands
        )

        # JSONL 저장
        video_id = f"{args.tournament_id}_day{args.day}_table{args.table}"
        output_dir = os.path.join(args.output_dir, video_id)

        print(f"\n[*] Saving results to {output_dir}...")
        convert_and_save(hands, video_id=video_id, output_dir=output_dir)
        print(f"    [OK] Saved to {output_dir}/")

        print(f"\n{'='*60}")
        print("DONE!")
        print(f"{'='*60}\n")

    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
