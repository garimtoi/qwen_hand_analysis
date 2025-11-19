"""
JSON 응답 직접 파서 (V2, V3 프롬프트용)
"""

import json
import re
from typing import List, Dict, Any, Optional
from backend.models.schemas import (
    Hand, Player, PlayerAction, StreetCards,
    Street, ActionType, WinMethod
)


def extract_json_from_response(response_text: str) -> Optional[Dict]:
    """
    Gemini 응답에서 JSON 추출

    Args:
        response_text: Gemini 응답 텍스트

    Returns:
        파싱된 JSON 딕셔너리 또는 None
    """
    # 패턴 1: ```json ... ``` 코드 블록
    json_match = re.search(r"```json\s*(.*?)\s*```", response_text, re.DOTALL)
    if json_match:
        json_text = json_match.group(1)
    else:
        # 패턴 2: ``` ... ``` 일반 코드 블록
        json_match = re.search(r"```\s*(.*?)\s*```", response_text, re.DOTALL)
        if json_match:
            json_text = json_match.group(1)
        else:
            # 패턴 3: 전체 텍스트가 JSON (코드 블록 없음)
            json_text = response_text.strip()

    # JSON 파싱
    try:
        data = json.loads(json_text)
        return data
    except json.JSONDecodeError as e:
        print(f"[ERROR] JSON parsing failed: {e}")
        print(f"[*] Attempting to find JSON object in text...")

        # 패턴 4: { ... } 중괄호 찾기
        brace_match = re.search(r"\{.*\}", response_text, re.DOTALL)
        if brace_match:
            try:
                data = json.loads(brace_match.group(0))
                return data
            except json.JSONDecodeError:
                pass

        return None


def parse_timestamp_to_seconds(timestamp_str: str) -> float:
    """
    타임스탬프 문자열을 초로 변환

    Args:
        timestamp_str: "mm:ss" or "hh:mm:ss" or float

    Returns:
        초 단위 float
    """
    if isinstance(timestamp_str, (int, float)):
        return float(timestamp_str)

    if not timestamp_str:
        return 0.0

    parts = timestamp_str.split(":")
    if len(parts) == 2:
        minutes, seconds = parts
        return int(minutes) * 60 + float(seconds)
    elif len(parts) == 3:
        hours, minutes, seconds = parts
        return int(hours) * 3600 + int(minutes) * 60 + float(seconds)
    else:
        try:
            return float(timestamp_str)
        except ValueError:
            return 0.0


def json_to_hand(hand_json: Dict) -> Hand:
    """
    JSON 딕셔너리를 Hand 객체로 변환

    Args:
        hand_json: JSON 핸드 데이터

    Returns:
        Hand 객체
    """
    # 기본 정보
    hand_number = hand_json.get("hand_number", 0)
    start_sec = parse_timestamp_to_seconds(hand_json.get("start_timestamp", "0:00"))
    end_sec = parse_timestamp_to_seconds(hand_json.get("end_timestamp", "0:00"))

    # 보드 카드
    board_cards_data = hand_json.get("board_cards", {})
    board_cards = []
    flop = None
    turn = None
    river = None

    if isinstance(board_cards_data, dict):
        # V3 형식: {"flop": {...}, "turn": {...}, "river": {...}}
        if "flop" in board_cards_data and board_cards_data["flop"]:
            flop_data = board_cards_data["flop"]
            flop_cards = flop_data.get("cards", [])
            flop_timestamp = parse_timestamp_to_seconds(flop_data.get("timestamp", "0:00"))
            flop = StreetCards(timestamp_sec=flop_timestamp, cards=flop_cards)
            board_cards.extend(flop_cards)

        if "turn" in board_cards_data and board_cards_data["turn"]:
            turn_data = board_cards_data["turn"]
            turn_cards = turn_data.get("cards", [])
            turn_timestamp = parse_timestamp_to_seconds(turn_data.get("timestamp", "0:00"))
            turn = StreetCards(timestamp_sec=turn_timestamp, cards=turn_cards)
            board_cards.extend(turn_cards)

        if "river" in board_cards_data and board_cards_data["river"]:
            river_data = board_cards_data["river"]
            river_cards = river_data.get("cards", [])
            river_timestamp = parse_timestamp_to_seconds(river_data.get("timestamp", "0:00"))
            river = StreetCards(timestamp_sec=river_timestamp, cards=river_cards)
            board_cards.extend(river_cards)

    elif isinstance(board_cards_data, list):
        # 간단한 리스트 형식
        board_cards = board_cards_data

    # 플레이어
    players = []
    players_data = hand_json.get("players", [])

    for player_json in players_data:
        name = player_json.get("name", "Unknown")
        seat_no = player_json.get("seat")
        hole_cards = player_json.get("hole_cards")
        starting_stack_bb = player_json.get("starting_stack_bb")
        ending_stack_bb = player_json.get("ending_stack_bb")
        is_winner = player_json.get("is_winner", False)
        final_hand = player_json.get("final_hand")

        # 액션
        actions = []
        actions_data = player_json.get("actions", [])

        for action_json in actions_data:
            street_str = action_json.get("street", "PREFLOP")
            action_type_str = action_json.get("action", "FOLD")
            amount_bb = action_json.get("amount_bb")
            timestamp_sec = parse_timestamp_to_seconds(action_json.get("timestamp", "0:00"))

            # Enum 변환
            try:
                street = Street[street_str]
            except KeyError:
                street = Street.PREFLOP

            try:
                action_type = ActionType[action_type_str.replace("-", "_")]
            except KeyError:
                action_type = ActionType.FOLD

            action = PlayerAction(
                street=street,
                action_type=action_type,
                amount_bb=amount_bb,
                timestamp_sec=timestamp_sec
            )
            actions.append(action)

        player = Player(
            name=name,
            seat_no=seat_no,
            hole_cards=hole_cards,
            starting_stack_bb=starting_stack_bb,
            ending_stack_bb=ending_stack_bb,
            actions=actions,
            is_winner=is_winner,
            final_hand=final_hand
        )
        players.append(player)

    # 기타 정보
    pot_size_bb = hand_json.get("pot_size_bb")
    winner = hand_json.get("winner")
    win_method_str = hand_json.get("win_method")

    # WinMethod Enum 변환
    win_method = None
    if win_method_str:
        try:
            win_method = WinMethod[win_method_str.lower()]
        except KeyError:
            pass

    tags = hand_json.get("tags", [])
    confidence = hand_json.get("confidence", 0.8)

    hand = Hand(
        hand_number=hand_number,
        start_sec=start_sec,
        end_sec=end_sec,
        duration_sec=end_sec - start_sec if end_sec > start_sec else 0.0,
        board_cards=board_cards,
        flop=flop,
        turn=turn,
        river=river,
        players=players,
        pot_size_bb=pot_size_bb,
        winner=winner,
        win_method=win_method,
        tags=tags,
        confidence=confidence
    )

    return hand


def parse_json_response(response_text: str, video_id: str = "unknown") -> List[Hand]:
    """
    JSON 응답을 Hand 객체 리스트로 파싱

    Args:
        response_text: Gemini JSON 응답
        video_id: 영상 ID

    Returns:
        Hand 객체 리스트
    """
    # JSON 추출
    data = extract_json_from_response(response_text)

    if not data:
        print("[ERROR] Failed to extract JSON from response")
        return []

    # hands 배열 추출
    hands_data = data.get("hands", [])

    if not hands_data:
        print("[WARNING] No hands found in JSON response")
        return []

    # 각 핸드를 Hand 객체로 변환
    hands = []
    for hand_json in hands_data:
        try:
            hand = json_to_hand(hand_json)
            hands.append(hand)
        except Exception as e:
            print(f"[WARNING] Failed to parse hand {hand_json.get('hand_number')}: {e}")
            continue

    return hands


if __name__ == "__main__":
    # 테스트
    sample_json = """
    ```json
    {
      "hands": [
        {
          "hand_number": 1,
          "start_timestamp": "02:00",
          "end_timestamp": "02:15",
          "board_cards": null,
          "players": [
            {
              "name": "Green",
              "hole_cards": ["Ah", "Kc"],
              "actions": [
                {"street": "PREFLOP", "action": "RAISE", "amount_bb": 3.0, "timestamp": "02:08"}
              ],
              "is_winner": true
            }
          ],
          "pot_size_bb": 1.5,
          "winner": "Green",
          "win_method": "fold",
          "confidence": 0.95
        }
      ]
    }
    ```
    """

    hands = parse_json_response(sample_json, "test")
    print(f"Parsed {len(hands)} hands")
    for hand in hands:
        print(f"  Hand {hand.hand_number}: {hand.start_sec}s - {hand.end_sec}s")
        print(f"    Winner: {hand.winner}")
        print(f"    Confidence: {hand.confidence}")
