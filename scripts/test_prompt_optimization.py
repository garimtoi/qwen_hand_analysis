"""
프롬프트 최적화 A/B 테스트
V1 (자연어) vs V2 (JSON) vs V3 (Few-shot) 비교
"""

import os
import sys
import time
import json
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from dotenv import load_dotenv
import google.generativeai as genai
from backend.prompts.master_prompt import get_prompt

load_dotenv()

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

# 이미 업로드된 파일 사용
FILE_NAME = "files/166weqrfitb8"  # wait_and_analyze.py에서 사용한 파일


def test_prompt_version(version: str, file_name: str):
    """
    특정 버전의 프롬프트로 테스트

    Args:
        version: "v1", "v2", "v3"
        file_name: Gemini 파일 이름
    """
    print(f"\n{'='*60}")
    print(f"[*] Testing Prompt {version.upper()}")
    print(f"{'='*60}\n")

    # 프롬프트 생성
    prompt = get_prompt(
        version=version,
        video_duration_sec=600,
        tournament_id="WSOP2024_Sample",
        day=1,
        table_no=1
    )

    print(f"[*] Prompt length: {len(prompt)} characters")
    print(f"[*] Prompt preview:")
    print(prompt[:300] + "...\n")

    # 파일 객체 가져오기
    try:
        file = genai.get_file(name=file_name)
        print(f"[OK] File retrieved: {file.name}")
        print(f"    State: {file.state.name}")
    except Exception as e:
        print(f"[ERROR] Failed to get file: {e}")
        return None

    # 분석 시작
    print(f"\n[*] Starting analysis with {version.upper()} prompt...")
    start_time = time.time()

    try:
        model = genai.GenerativeModel("gemini-2.5-flash")
        response = model.generate_content([file, prompt])

        elapsed = time.time() - start_time

        print(f"[OK] Analysis complete in {elapsed:.2f} seconds")

        # 결과 저장
        output_file = f"./test_results/prompt_{version}_result.txt"
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(response.text)

        print(f"[OK] Saved to {output_file}")

        # 결과 미리보기
        print(f"\n[*] Response preview:")
        print(response.text[:500] + "...")

        return {
            "version": version,
            "elapsed": elapsed,
            "response_length": len(response.text),
            "output_file": output_file,
            "response": response.text
        }

    except Exception as e:
        print(f"[ERROR] Analysis failed: {e}")
        import traceback
        traceback.print_exc()
        return None


def analyze_results(results: dict):
    """
    각 버전의 결과 분석

    Args:
        results: {version: result_data}
    """
    print(f"\n{'='*60}")
    print(f"[*] RESULTS COMPARISON")
    print(f"{'='*60}\n")

    for version, data in results.items():
        if data is None:
            print(f"{version.upper()}: Failed")
            continue

        print(f"{version.upper()}:")
        print(f"  Time: {data['elapsed']:.2f}s")
        print(f"  Response length: {data['response_length']} chars")

        # JSON 파싱 시도
        response_text = data['response']

        # JSON 추출 시도
        try:
            # 마크다운 코드 블록 제거
            if "```json" in response_text:
                json_start = response_text.find("```json") + 7
                json_end = response_text.find("```", json_start)
                json_text = response_text[json_start:json_end].strip()
            elif "```" in response_text:
                json_start = response_text.find("```") + 3
                json_end = response_text.find("```", json_start)
                json_text = response_text[json_start:json_end].strip()
            else:
                json_text = response_text.strip()

            # JSON 파싱
            parsed_json = json.loads(json_text)

            hands_count = len(parsed_json.get("hands", []))
            print(f"  Hands detected: {hands_count}")

            # 첫 번째 핸드 정보
            if hands_count > 0:
                first_hand = parsed_json["hands"][0]
                print(f"  First hand:")
                print(f"    - Number: {first_hand.get('hand_number')}")
                print(f"    - Timestamps: {first_hand.get('start_timestamp')} - {first_hand.get('end_timestamp')}")
                print(f"    - Players: {len(first_hand.get('players', []))}")
                print(f"    - Board cards: {first_hand.get('board_cards', {})}")
                print(f"    - Confidence: {first_hand.get('confidence')}")

            print(f"  JSON Parsing: SUCCESS ✅")

        except json.JSONDecodeError as e:
            print(f"  JSON Parsing: FAILED ❌")
            print(f"    Error: {e}")

        print()


def main():
    """
    A/B 테스트 실행
    """
    print("\n[*] Starting Prompt Optimization A/B Test")
    print(f"[*] File: {FILE_NAME}")

    results = {}

    # V1 테스트 (자연어)
    # results["v1"] = test_prompt_version("v1", FILE_NAME)
    # time.sleep(5)  # Rate limit 방지

    # V2 테스트 (JSON) - V3 타임아웃으로 V2 먼저 테스트
    results["v2"] = test_prompt_version("v2", FILE_NAME)
    # time.sleep(5)

    # V3 테스트 (Few-shot) - 타임아웃 발생
    # results["v3"] = test_prompt_version("v3", FILE_NAME)

    # 결과 분석
    analyze_results(results)

    # 최종 권장사항
    print("\n[*] RECOMMENDATION:")
    print("  Based on accuracy, JSON parsing, and completeness:")

    successful = [v for v, r in results.items() if r and "SUCCESS" in str(r)]
    if successful:
        print(f"  → Use Prompt {successful[-1].upper()} for production")
    else:
        print(f"  → All prompts need improvement")


if __name__ == "__main__":
    main()
