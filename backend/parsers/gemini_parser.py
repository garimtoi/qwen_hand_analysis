"""
Gemini 자연어 응답을 구조화된 데이터로 파싱
"""

import re
from typing import List, Optional, Dict, Any
from backend.models.schemas import (
    Hand, Player, PlayerAction, StreetCards,
    Street, ActionType, WinMethod
)


def parse_timestamp(timestamp_str: str) -> float:
    """
    타임스탬프 문자열을 초 단위로 변환

    Examples:
        "00:20" -> 20.0
        "02:00" -> 120.0
        "05:09" -> 309.0
        "20.5" -> 20.5
    """
    if not timestamp_str:
        return 0.0

    # 이미 숫자인 경우
    if isinstance(timestamp_str, (int, float)):
        return float(timestamp_str)

    # "mm:ss" 형식
    if ":" in timestamp_str:
        parts = timestamp_str.split(":")
        if len(parts) == 2:
            minutes = int(parts[0])
            seconds = float(parts[1])
            return minutes * 60 + seconds
        elif len(parts) == 3:
            hours = int(parts[0])
            minutes = int(parts[1])
            seconds = float(parts[2])
            return hours * 3600 + minutes * 60 + seconds

    # 숫자 문자열
    try:
        return float(timestamp_str)
    except ValueError:
        return 0.0


def parse_card(card_str) -> str:
    """
    카드 문자열을 표준 형식으로 변환

    Examples:
        "Ace of Spades" -> "As"
        "3 of Hearts" -> "3h"
        "King of Clubs" -> "Kc"
        ("Ace", "Spades") -> "As" (tuple도 지원)
    """
    # Tuple인 경우 (rank, suit)
    if isinstance(card_str, tuple) and len(card_str) == 2:
        rank, suit = card_str
        rank = str(rank).lower()
        suit = str(suit).lower()
        card_str = f"{rank} of {suit}"
    else:
        card_str = str(card_str)

    # 이미 표준 형식인 경우 (As, Kh, 7c 등)
    if len(card_str) <= 3 and card_str[0] in "A23456789TJQK" and card_str[-1] in "shdc":
        return card_str

    card_str = card_str.lower()

    # 랭크 매핑
    rank_map = {
        "ace": "A", "king": "K", "queen": "Q", "jack": "J",
        "ten": "T", "10": "T"
    }

    # 슈트 매핑
    suit_map = {
        "spades": "s", "hearts": "h", "diamonds": "d", "clubs": "c"
    }

    rank = None
    suit = None

    # 랭크 추출
    for name, symbol in rank_map.items():
        if name in card_str:
            rank = symbol
            break

    if not rank:
        # 숫자 랭크 (2-9)
        for i in range(2, 10):
            if str(i) in card_str:
                rank = str(i)
                break

    # 슈트 추출
    for name, symbol in suit_map.items():
        if name in card_str:
            suit = symbol
            break

    if rank and suit:
        return f"{rank}{suit}"

    return str(card_str)  # 파싱 실패 시 원본 반환


def parse_hole_cards(text: str) -> Optional[List[str]]:
    """
    홀 카드 추출

    Example:
        "Ace of Spades, King of Hearts" -> ["As", "Kh"]
    """
    # 패턴: "랭크 of 슈트, 랭크 of 슈트"
    pattern = r"([A-Za-z0-9]+)\s+of\s+([A-Za-z]+)"
    matches = re.findall(pattern, text)

    if len(matches) >= 2:
        cards = [parse_card(f"{rank} of {suit}") for rank, suit in matches[:2]]
        return cards

    # 패턴: "As, Kh" 형태
    pattern2 = r"([A-Z0-9][shdc])"
    matches2 = re.findall(pattern2, text)

    if len(matches2) >= 2:
        return matches2[:2]

    return None


def extract_hand_blocks(text: str) -> List[Dict[str, Any]]:
    """
    텍스트에서 핸드 블록 추출

    Returns:
        List of hand block dictionaries with raw text
    """
    hands = []

    # 패턴: "**Hand N (...)**"
    hand_pattern = r"\*\*Hand\s+(\d+)\s+\((.*?)\)\*\*"
    blocks = re.split(hand_pattern, text)

    # blocks = ["intro", "1", "time range", "hand 1 content", "2", "time range", "hand 2 content", ...]
    for i in range(1, len(blocks), 3):
        if i + 2 <= len(blocks):
            hand_number = int(blocks[i])
            time_range = blocks[i + 1]
            content = blocks[i + 2]

            hands.append({
                "hand_number": hand_number,
                "time_range": time_range,
                "content": content
            })

    return hands


def parse_hand_block(block: Dict[str, Any]) -> Hand:
    """
    핸드 블록을 Hand 객체로 파싱
    """
    content = block["content"]
    hand_number = block["hand_number"]
    time_range = block["time_range"]

    # 타임스탬프 추출 (더 유연하게)
    time_patterns = [
        r"(\d{2}:\d{2})\s*-\s*(\d{2}:\d{2})",  # "00:20 - 00:46"
        r"around\s+(\d{2}:\d{2}).*?Game Hand #(\d+)",  # "around 02:00 in video, Game Hand #42"
        r"Starts around\s+(\d{2}:\d{2})"  # "Starts around 03:40"
    ]

    start_sec = 0.0
    end_sec = 0.0

    for pattern in time_patterns:
        time_match = re.search(pattern, time_range)
        if time_match:
            start_sec = parse_timestamp(time_match.group(1))
            # end_sec은 나중에 추정
            break

    # 플레이어 정보 추출 (더 간단하게)
    players = []

    # 패턴: "**PlayerName (timestamp)**: card info"
    player_lines = re.findall(r"\*\*([A-Za-z]+)\s+\((\d{2}:\d{2})\)\*\*:\s+([^\n]+)", content)

    for player_name, timestamp_str, player_text in player_lines:
        hole_cards = parse_hole_cards(player_text)

        # 승자 판단
        is_winner = any(keyword in player_text.lower() for keyword in ["wins", "winning"])

        player = Player(
            name=player_name,
            hole_cards=hole_cards,
            is_winner=is_winner
        )
        players.append(player)

    # 보드 카드 추출
    board_cards = []
    flop = None
    turn = None
    river = None

    # Flop 추출
    flop_match = re.search(r"- \*\*Flop\s+\((\d{2}:\d{2})\)\*\*:\s+([^\n]+)", content)
    if flop_match:
        timestamp_sec = parse_timestamp(flop_match.group(1))
        cards_text = flop_match.group(2)

        # "Ace of Diamonds, 3 of Clubs, 6 of Spades" 형태
        card_tuples = re.findall(r"([A-Za-z0-9]+)\s+of\s+([A-Za-z]+)", cards_text)
        cards = [parse_card(t) for t in card_tuples]

        if cards:
            flop = StreetCards(timestamp_sec=timestamp_sec, cards=cards)
            board_cards.extend(cards)

    # Turn 추출
    turn_match = re.search(r"- \*\*Turn\s+\((\d{2}:\d{2})\)\*\*:\s+([^\n]+)", content)
    if turn_match:
        timestamp_sec = parse_timestamp(turn_match.group(1))
        cards_text = turn_match.group(2)

        card_tuples = re.findall(r"([A-Za-z0-9]+)\s+of\s+([A-Za-z]+)", cards_text)
        cards = [parse_card(t) for t in card_tuples]

        if cards:
            turn = StreetCards(timestamp_sec=timestamp_sec, cards=cards)
            board_cards.extend(cards)

    # River 추출
    river_match = re.search(r"- \*\*River\s+\((\d{2}:\d{2})\)\*\*:\s+([^\n]+)", content)
    if river_match:
        timestamp_sec = parse_timestamp(river_match.group(1))
        cards_text = river_match.group(2)

        card_tuples = re.findall(r"([A-Za-z0-9]+)\s+of\s+([A-Za-z]+)", cards_text)
        cards = [parse_card(t) for t in card_tuples]

        if cards:
            river = StreetCards(timestamp_sec=timestamp_sec, cards=cards)
            board_cards.extend(cards)

            # River 타임스탬프를 end_sec으로 사용 (+30초 여유)
            end_sec = timestamp_sec + 30

    # end_sec이 아직 0이면 추정
    if end_sec == 0.0 and start_sec > 0:
        # 평균 핸드 길이 2분으로 추정
        end_sec = start_sec + 120

    # 승자 추출 (플레이어에서 또는 텍스트에서)
    winner = None

    for player in players:
        if player.is_winner:
            winner = player.name
            break

    if not winner:
        # 텍스트에서 "X wins" 패턴 찾기
        winner_match = re.search(r"([A-Za-z]+)\s+wins", content, re.IGNORECASE)
        if winner_match:
            winner = winner_match.group(1)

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
        winner=winner,
        confidence=0.85,  # 임시
        raw_text=content
    )

    return hand


def parse_gemini_response(response_text: str, video_id: str = "unknown") -> List[Hand]:
    """
    Gemini 자연어 응답을 Hand 객체 리스트로 파싱

    Args:
        response_text: Gemini 응답 텍스트
        video_id: 영상 ID

    Returns:
        Hand 객체 리스트
    """
    hand_blocks = extract_hand_blocks(response_text)

    if not hand_blocks:
        # 간단한 폴백: 전체 텍스트를 하나의 핸드로
        return []

    hands = []
    for block in hand_blocks:
        try:
            hand = parse_hand_block(block)
            hands.append(hand)
        except Exception as e:
            print(f"[WARNING] Failed to parse hand {block.get('hand_number')}: {e}")
            continue

    return hands


if __name__ == "__main__":
    # 테스트
    sample_text = """
    **Hand 1 (00:20 - 00:46)**
    - **Green (00:20)**: 3 of Hearts, 3 of Clubs
    - **Cassell (00:30)**: Queen of Hearts, 5 of Diamonds (folds)

    **Hand 2 (02:00 - 03:10)**
    - **Green (02:17)**: Ace of Hearts, King of Clubs (wins)

    **Hand 3 (03:40 - 06:30)**
    - **Cassell (04:22)**: Ace of Spades, Ace of Clubs
    - **Flop (05:09)**: Ace of Diamonds, 3 of Clubs, 6 of Spades
    - **Turn (05:29)**: 5 of Spades
    - **River (06:14)**: Queen of Hearts
    - Cassell wins with top set of Aces
    """

    hands = parse_gemini_response(sample_text)
    print(f"Parsed {len(hands)} hands")
    for hand in hands:
        print(f"  Hand {hand.hand_number}: {hand.start_sec}s - {hand.end_sec}s")
        print(f"    Board: {hand.board_cards}")
        print(f"    Players: {[p.name for p in hand.players]}")
