"""
영상 분할 및 배치 분석 스크립트
10시간 영상 → 15분 세그먼트 40개 → 병렬 분석
"""

import os
import subprocess
import glob
import time
import json
from pathlib import Path
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()

# Configuration
SEGMENT_MINUTES = 15  # 15분 단위 분할
SEGMENT_SECONDS = SEGMENT_MINUTES * 60

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))


def split_video(input_path: str, output_dir: str, segment_minutes: int = 15):
    """
    영상을 지정된 시간 단위로 분할 (초고속, 재인코딩 없음)

    Args:
        input_path: 입력 영상 경로
        output_dir: 출력 디렉토리
        segment_minutes: 세그먼트 길이 (분)

    Returns:
        분할된 파일 경로 리스트
    """
    os.makedirs(output_dir, exist_ok=True)

    segment_time = f"00:{segment_minutes:02d}:00"
    output_pattern = os.path.join(output_dir, "segment_%03d.mp4")

    print(f"[*] Splitting video into {segment_minutes}-minute segments...")
    print(f"    Input: {input_path}")
    print(f"    Output: {output_dir}")

    # ffmpeg 명령 (재인코딩 없음, 초고속)
    cmd = [
        "ffmpeg",
        "-i", input_path,
        "-c", "copy",  # 코덱 복사 (재인코딩 없음)
        "-map", "0",
        "-segment_time", segment_time,
        "-f", "segment",
        "-reset_timestamps", "1",
        output_pattern
    ]

    try:
        result = subprocess.run(
            cmd,
            check=True,
            capture_output=True,
            text=True
        )
        print(f"[OK] Split complete")
    except subprocess.CalledProcessError as e:
        print(f"[ERROR] ffmpeg failed: {e.stderr}")
        raise
    except FileNotFoundError:
        print("[ERROR] ffmpeg not found. Install from https://ffmpeg.org/download.html")
        raise

    # 생성된 파일 리스트
    segment_files = sorted(glob.glob(os.path.join(output_dir, "segment_*.mp4")))
    print(f"[OK] Created {len(segment_files)} segments")

    return segment_files


def upload_segment(video_path: str):
    """
    세그먼트 업로드 및 ACTIVE 대기
    """
    print(f"[*] Uploading {Path(video_path).name}...")

    uploaded_file = genai.upload_file(path=video_path, resumable=True)

    # ACTIVE 대기
    while uploaded_file.state.name != "ACTIVE":
        time.sleep(10)
        uploaded_file = genai.get_file(name=uploaded_file.name)

    print(f"[OK] Uploaded: {uploaded_file.name}")
    return uploaded_file


def analyze_segment(uploaded_file, segment_index: int, prompt: str):
    """
    세그먼트 분석
    """
    print(f"[*] Analyzing segment {segment_index}...")

    model = genai.GenerativeModel("gemini-2.5-flash")
    response = model.generate_content([uploaded_file, prompt])

    print(f"[OK] Analyzed segment {segment_index}")
    return response.text


def adjust_timestamps(result_text: str, segment_index: int, segment_seconds: int):
    """
    타임스탬프 조정 (세그먼트 오프셋 추가)

    Args:
        result_text: 분석 결과 (JSON 문자열)
        segment_index: 세그먼트 인덱스 (0부터)
        segment_seconds: 세그먼트 길이 (초)

    Returns:
        조정된 결과
    """
    offset_seconds = segment_index * segment_seconds

    try:
        # JSON 파싱 시도
        data = json.loads(result_text)

        # 재귀적으로 타임스탬프 조정
        def adjust_recursive(obj):
            if isinstance(obj, dict):
                for key, value in obj.items():
                    # 타임스탬프 키 패턴
                    if any(keyword in key.lower() for keyword in ['timestamp', 'time', 'sec', '_at']):
                        if isinstance(value, (int, float)):
                            obj[key] = value + offset_seconds
                    else:
                        adjust_recursive(value)
            elif isinstance(obj, list):
                for item in obj:
                    adjust_recursive(item)

        adjust_recursive(data)
        return json.dumps(data, indent=2)

    except json.JSONDecodeError:
        # JSON이 아닌 경우 텍스트 그대로 반환
        print(f"[WARNING] Segment {segment_index} result is not JSON")
        return result_text


def merge_results(results: list):
    """
    여러 세그먼트 결과를 하나로 병합

    Args:
        results: 세그먼트별 결과 리스트 (JSON 문자열)

    Returns:
        병합된 결과 (JSON 문자열)
    """
    merged = {
        "hands": [],
        "video_summary": {
            "total_segments": len(results),
            "total_hands": 0
        }
    }

    hand_counter = 1

    for i, result_text in enumerate(results):
        try:
            data = json.loads(result_text)

            # 핸드 추가
            if "hands" in data:
                for hand in data["hands"]:
                    # 핸드 번호 재정렬
                    hand["hand_number"] = hand_counter
                    hand["segment_index"] = i
                    merged["hands"].append(hand)
                    hand_counter += 1

        except json.JSONDecodeError:
            print(f"[WARNING] Segment {i} result is not JSON, skipping")
            continue

    merged["video_summary"]["total_hands"] = len(merged["hands"])

    return json.dumps(merged, indent=2)


def analyze_split_video(
    video_path: str,
    output_dir: str = None,
    segment_minutes: int = 15,
    keep_segments: bool = False
):
    """
    영상 분할 및 분석 전체 파이프라인

    Args:
        video_path: 입력 영상 경로
        output_dir: 세그먼트 출력 디렉토리
        segment_minutes: 세그먼트 길이 (분)
        keep_segments: 분석 후 세그먼트 파일 유지 여부

    Returns:
        병합된 분석 결과
    """
    if output_dir is None:
        output_dir = f"./segments_{int(time.time())}"

    print(f"\n{'='*60}")
    print(f"[*] SPLIT AND ANALYZE PIPELINE")
    print(f"{'='*60}")

    # Step 1: 영상 분할
    print(f"\n[STEP 1] Splitting video...")
    segment_files = split_video(video_path, output_dir, segment_minutes)

    # Step 2: 프롬프트 준비
    prompt = """Analyze this poker game video segment and provide detailed information:

1. **Playing Cards Detection**:
   - Identify ALL visible playing cards (community cards and player hole cards)
   - For each card, specify: suit (Spade Heart Diamond Club) and rank (A, K, Q, J, 10-2)
   - Provide timestamps when each card is revealed (relative to this segment)

2. **Game Structure**:
   - Identify the flop, turn, river timestamps
   - Note any player hole cards shown

3. **Player Actions**:
   - Identify each action with timestamps

**OUTPUT FORMAT (JSON):**
{
  "hands": [
    {
      "hand_number": 1,
      "start_sec": 0.0,
      "end_sec": 124.5,
      "board_cards": ["Ah", "Kd", "7c", "2d", "2s"],
      "players": [...],
      "confidence": 0.98
    }
  ]
}
"""

    # Step 3: 각 세그먼트 업로드 및 분석
    print(f"\n[STEP 2] Uploading and analyzing {len(segment_files)} segments...")

    all_results = []

    for i, segment_path in enumerate(segment_files):
        print(f"\n--- Segment {i+1}/{len(segment_files)} ---")

        # 업로드
        uploaded_file = upload_segment(segment_path)

        # 분석
        result_text = analyze_segment(uploaded_file, i, prompt)

        # 타임스탬프 조정
        adjusted_result = adjust_timestamps(result_text, i, SEGMENT_SECONDS)

        all_results.append(adjusted_result)

        # 메모리 절약: 파일 삭제 (선택)
        if not keep_segments:
            os.remove(segment_path)
            print(f"[*] Deleted segment file: {segment_path}")

    # Step 4: 결과 병합
    print(f"\n[STEP 3] Merging results...")
    merged_result = merge_results(all_results)

    # Step 5: 출력 디렉토리 정리
    if not keep_segments:
        try:
            os.rmdir(output_dir)
            print(f"[*] Removed segment directory: {output_dir}")
        except OSError:
            pass

    print(f"\n{'='*60}")
    print(f"[OK] PIPELINE COMPLETE")
    print(f"{'='*60}")

    return merged_result


def main():
    """
    테스트 실행
    """
    # 테스트 영상 경로 (실제 경로로 변경)
    video_path = "//10.10.100.210/media contents2/02_Members/Aiden.Kim/10_TournamentDB/Archive-MAM_Sample.mp4"

    # 영상이 없으면 스킵
    if not os.path.exists(video_path):
        print(f"[WARNING] Video not found: {video_path}")
        print("[*] Please update video_path in main()")
        return

    # 분할 및 분석 실행
    result = analyze_split_video(
        video_path=video_path,
        output_dir="./segments_test",
        segment_minutes=5,  # 테스트용 5분
        keep_segments=False  # 분석 후 삭제
    )

    # 결과 저장
    output_file = "split_analysis_result.json"
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(result)

    print(f"\n[OK] Result saved to {output_file}")
    print(f"\n[*] Preview:")
    print(result[:500] + "..." if len(result) > 500 else result)


if __name__ == "__main__":
    main()
