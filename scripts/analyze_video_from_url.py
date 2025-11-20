"""
URL에서 직접 영상을 Gemini에 업로드하여 분석하는 스크립트
"""

import os
import sys
import time
from pathlib import Path
from dotenv import load_dotenv
import urllib.request

sys.path.insert(0, str(Path(__file__).parent.parent))
load_dotenv()

import google.generativeai as genai
from backend.prompts.master_prompt import get_prompt
from backend.parsers.json_parser import parse_json_response
from backend.parsers.jsonl_converter import convert_and_save

def download_file(url: str, local_path: str):
    """URL에서 파일 다운로드"""
    print(f"[*] Downloading from URL...")
    print(f"    URL: {url}")
    print(f"    Destination: {local_path}")

    def reporthook(count, block_size, total_size):
        if total_size > 0:
            percent = int(count * block_size * 100 / total_size)
            downloaded_mb = count * block_size / (1024 * 1024)
            total_mb = total_size / (1024 * 1024)
            print(f"\r    Progress: {percent}% ({downloaded_mb:.1f}/{total_mb:.1f} MB)", end='')

    try:
        urllib.request.urlretrieve(url, local_path, reporthook)
        print()  # 새 줄
        print(f"[✓] Download complete!")
        return local_path
    except Exception as e:
        print(f"\n[ERROR] Download failed: {e}")
        raise

def analyze_video_from_url(
    video_url: str,
    tournament_id: str = "wsop_archive",
    day: int = 1,
    table_no: int = 1,
    expected_hands: int = None
):
    """
    URL에서 영상을 다운로드하고 Gemini API로 분석

    Args:
        video_url: HTTP(S) URL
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

    print(f"\n{'='*60}")
    print(f"[*] Analyzing video from URL")
    print(f"{'='*60}\n")

    # 임시 파일 경로
    os.makedirs("uploads", exist_ok=True)
    filename = video_url.split('/')[-1].split('?')[0]
    temp_path = os.path.join("uploads", filename)

    # 다운로드
    print("[1/4] Downloading video...")
    download_file(video_url, temp_path)

    # Gemini API 초기화
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel("gemini-1.5-flash")

    # 영상 업로드
    print("\n[2/4] Uploading video to Gemini...")
    upload_start = time.time()
    video_file = genai.upload_file(temp_path)
    upload_time = time.time() - upload_start
    print(f"      ✓ Video uploaded: {video_file.name}")
    print(f"      Upload time: {upload_time:.2f}s")

    # 프롬프트 생성
    print("\n[3/4] Generating analysis prompt...")
    prompt = get_prompt(
        tournament_id=tournament_id,
        day=day,
        table_no=table_no,
        expected_hands=expected_hands
    )
    print(f"      ✓ Prompt length: {len(prompt)} characters")

    # 분석 시작
    print("\n[4/4] Analyzing video with Gemini 1.5 Flash...")
    print("      (This may take 1-3 minutes for a 5-minute video)")

    start_time = time.time()

    response = model.generate_content(
        [video_file, prompt],
        generation_config={
            "temperature": 0.1,
            "max_output_tokens": 8192,
        }
    )

    elapsed = time.time() - start_time
    print(f"      ✓ Analysis complete in {elapsed:.2f} seconds")

    # JSON 파싱
    print("\n[5/5] Parsing JSON response...")
    hands = parse_json_response(response.text)
    print(f"      ✓ Detected {len(hands)} hands")

    # 결과 출력
    print(f"\n{'='*60}")
    print(f"ANALYSIS RESULTS")
    print(f"{'='*60}")
    print(f"Total hands: {len(hands)}")
    print(f"Upload time: {upload_time:.2f} seconds")
    print(f"Analysis time: {elapsed:.2f} seconds")
    print(f"Total time: {upload_time + elapsed:.2f} seconds")
    print(f"Average per hand: {elapsed/len(hands):.2f} seconds" if hands else "N/A")

    # 첫 3개 핸드 요약
    if hands:
        print(f"\nFirst 3 hands summary:")
        for i, hand in enumerate(hands[:3], 1):
            print(f"\n  Hand #{hand.hand_number}:")
            print(f"    Time: {hand.start_sec:.1f}s - {hand.end_sec:.1f}s")
            print(f"    Board: {', '.join(hand.board_cards) if hand.board_cards else 'N/A'}")
            print(f"    Players: {len(hand.players)}")
            if hand.winner:
                print(f"    Winner: {hand.winner}")

    # 임시 파일 삭제 옵션
    print(f"\n[*] Temporary file kept at: {temp_path}")
    print(f"    (You can delete it manually if no longer needed)")

    return hands


def main():
    """
    메인 실행
    """
    import argparse

    parser = argparse.ArgumentParser(description="Analyze video from URL with Gemini API")
    parser.add_argument("video_url", help="HTTP(S) URL to video file")
    parser.add_argument("--tournament-id", default="wsop_archive", help="Tournament ID")
    parser.add_argument("--day", type=int, default=1, help="Day number")
    parser.add_argument("--table", type=int, default=1, help="Table number")
    parser.add_argument("--expected-hands", type=int, help="Expected number of hands")
    parser.add_argument("--output-dir", default="output", help="Output directory for JSONL")

    args = parser.parse_args()

    try:
        # 분석 실행
        hands = analyze_video_from_url(
            video_url=args.video_url,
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
        print(f"    ✓ Saved to {output_dir}/")

        print(f"\n{'='*60}")
        print("DONE! ✓")
        print(f"{'='*60}\n")

    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
