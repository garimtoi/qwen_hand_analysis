"""
Gemini 분석 결과를 파싱하여 JSONL로 변환
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.parsers.gemini_parser import parse_gemini_response
from backend.parsers.jsonl_converter import convert_and_save


def parse_result_file(result_file: str, video_id: str = "archive_mam_sample"):
    """
    결과 파일을 읽어서 파싱 및 JSONL 변환

    Args:
        result_file: Gemini 분석 결과 파일 (.txt 또는 .md)
        video_id: 영상 ID
    """
    print(f"[*] Reading result file: {result_file}")

    with open(result_file, "r", encoding="utf-8") as f:
        response_text = f.read()

    print(f"[*] Response length: {len(response_text)} characters")

    # 파싱
    print(f"\n[*] Parsing Gemini response...")
    hands = parse_gemini_response(response_text, video_id)

    print(f"[OK] Parsed {len(hands)} hands")
    for hand in hands:
        print(f"  Hand {hand.hand_number}:")
        print(f"    Time: {hand.start_sec:.1f}s - {hand.end_sec:.1f}s")
        print(f"    Board: {hand.board_cards}")
        print(f"    Players: {[p.name for p in hand.players]}")
        print(f"    Winner: {hand.winner}")

    # JSONL 변환
    output_dir = "./output"
    jsonl_data = convert_and_save(hands, video_id, output_dir)

    return hands, jsonl_data


def main():
    """
    CLI 실행
    """
    # 백그라운드 프로세스 결과를 텍스트 파일로 저장
    result_text = """Here's a detailed analysis of the poker game video:

**1. Playing Cards Detection & Game Structure:**

**Hand 1 (Highlighted in overlays from 00:20 - 00:46, then a new hand starts)**
- **Green (00:20)**: 3 of Hearts, 3 of Clubs
- **Cassell (00:30)**: Queen of Hearts, 5 of Diamonds (folds)
- **Valdez (00:31)**: 6 of Hearts, 4 of Clubs (folds)
- **Fabregas (00:32)**: King of Spades, 3 of Clubs (folds)
- **Friedman (00:33)**: Queen of Clubs, 7 of Hearts (folds)
- **Zheng (00:39)**: 10 of Hearts, 8 of Diamonds (folds)
- **Kyablue (00:40)**: Ace of Spades, 9 of Hearts (folds)
- **Shaffer (00:42)**: Ace of Spades, 6 of Clubs (folds)
- **Charisky (00:44)**: Queen of Spades, Jack of Hearts (calls)
*(This hand ends with Green raising and Charisky calling, but community cards are not shown in this segment.)*

---

**Hand 2 (Starts around 02:00 in video, Game Hand #42)**
- **Player Holes Shown**:
    - **Cassell (02:00)**: Ace of Spades, 5 of Diamonds (Folds pre-flop at 03:06)
    - **Zheng (02:08)**: 7 of Hearts, 3 of Diamonds (Folds pre-flop)
    - **Kyablue (02:10)**: Ace of Spades, 9 of Hearts (Folds pre-flop)
    - **Shaffer (02:14)**: Queen of Spades, 3 of Diamonds (Folds pre-flop)
    - **Charisky (02:16)**: 7 of Clubs, 6 of Spades (Folds pre-flop)
    - **Green (02:17)**: Ace of Hearts, King of Clubs (Raises pre-flop, Cassell calls. Green wins by Cassell folding).

---

**Hand 3 (Starts around 03:40 in video, Game Hand #43)**
- **Player Holes Shown (pre-flop, active players)**:
    - **Valdez (03:44)**: 10 of Diamonds, 9 of Hearts (Folds pre-flop)
    - **Fabregas (03:49)**: King of Clubs, Jack of Hearts (Calls pre-flop)
    - **Friedman (03:59)**: 6 of Hearts, 4 of Diamonds (Folds pre-flop)
    - **Zheng (04:02)**: Ace of Spades, King of Hearts (Calls pre-flop)
    - **Green (04:13)**: 4 of Spades, 4 of Clubs (Calls pre-flop)
    - **Cassell (04:22)**: Ace of Spades, Ace of Clubs (Raises pre-flop, Fabregas and Green call)

- **Flop (05:09)**: Ace of Diamonds, 3 of Clubs, 6 of Spades
- **Turn (05:29)**: 5 of Spades
- **River (06:14)**: Queen of Hearts
*(Green bets on turn, Cassell calls. Fabregas folds. On the river, Green bets, Cassell calls. Green folds, Cassell wins with top set of Aces.)*

---

**Hand 4 (Starts around 07:30 in video, Game Hand #44)**
- **Player Holes Shown (pre-flop, active players)**:
    - **Fabregas (07:43)**: 6 of Clubs, 4 of Clubs (Folds pre-flop)
    - **Friedman (07:49)**: 6 of Hearts, 4 of Diamonds (Folds pre-flop)
    - **Green (08:00)**: Queen of Hearts, 5 of Diamonds (Folds pre-flop)
    - **Valdez (08:10)**: 8 of Hearts, 6 of Diamonds (Calls pre-flop)
    - **Zheng (07:53)**: Ace of Spades, King of Hearts (Raises pre-flop)
    - **Cassell (08:01)**: Queen of Diamonds, 10 of Hearts (Calls pre-flop)

- **Flop (08:33)**: Queen of Hearts, Jack of Clubs, Ace of Clubs
- **Turn (09:21)**: Queen of Spades
- **River (09:34)**: 5 of Spades
*(Zheng bets on flop, Cassell calls, Valdez folds. On the turn, Zheng bets, Cassell calls. On the river, Zheng bets, Cassell calls. Zheng folds. Cassell wins with a Queen-high straight.)*
"""

    # 임시 파일로 저장
    temp_file = "./test_results/gemini_raw_response.txt"
    os.makedirs("./test_results", exist_ok=True)

    with open(temp_file, "w", encoding="utf-8") as f:
        f.write(result_text)

    print(f"[*] Saved raw response to {temp_file}")

    # 파싱
    hands, jsonl_data = parse_result_file(temp_file, video_id="archive_mam_sample")

    print(f"\n{'='*60}")
    print(f"[*] PARSING COMPLETE")
    print(f"{'='*60}")
    print(f"Hands: {len(hands)}")
    print(f"Players: {len(jsonl_data['hand_players'])}")
    print(f"Actions: {len(jsonl_data['actions'])}")
    print(f"\nOutput files:")
    print(f"  - output/hands.jsonl")
    print(f"  - output/hand_players.jsonl")
    print(f"  - output/actions.jsonl")


if __name__ == "__main__":
    main()
