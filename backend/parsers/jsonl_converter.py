"""
Hand 객체를 JSONL 파일로 변환
"""

import json
from typing import List
from pathlib import Path
from backend.models.schemas import (
    Hand, HandFlat, HandPlayerFlat, ActionFlat
)


def hands_to_jsonl(hands: List[Hand], video_id: str) -> dict:
    """
    Hand 객체 리스트를 JSONL 형식으로 변환

    Args:
        hands: Hand 객체 리스트
        video_id: 영상 ID

    Returns:
        {
            "hands": [hand_dict, ...],
            "hand_players": [player_dict, ...],
            "actions": [action_dict, ...]
        }
    """
    hands_data = []
    players_data = []
    actions_data = []

    for hand in hands:
        hand_id = f"{video_id}_h{hand.hand_number:03d}"

        # hands.jsonl
        hand_flat = HandFlat(
            hand_id=hand_id,
            hand_number=hand.hand_number,
            video_id=video_id,
            start_sec=hand.start_sec,
            end_sec=hand.end_sec,
            duration_sec=hand.duration_sec or (hand.end_sec - hand.start_sec),
            board_cards=hand.board_cards,
            flop_timestamp=hand.flop.timestamp_sec if hand.flop else None,
            turn_timestamp=hand.turn.timestamp_sec if hand.turn else None,
            river_timestamp=hand.river.timestamp_sec if hand.river else None,
            pot_size_bb=hand.pot_size_bb,
            players_count=len(hand.players),
            winner=hand.winner,
            win_method=hand.win_method.value if hand.win_method else None,
            tags=hand.tags,
            confidence=hand.confidence
        )
        hands_data.append(hand_flat.model_dump())

        # hand_players.jsonl
        for player in hand.players:
            stack_change = None
            if player.starting_stack_bb and player.ending_stack_bb:
                stack_change = player.ending_stack_bb - player.starting_stack_bb

            player_flat = HandPlayerFlat(
                hand_id=hand_id,
                player_name=player.name,
                seat_no=player.seat_no,
                hole_cards=player.hole_cards,
                hole_cards_visible=bool(player.hole_cards),
                starting_stack_bb=player.starting_stack_bb,
                ending_stack_bb=player.ending_stack_bb,
                stack_change_bb=stack_change,
                is_winner=player.is_winner,
                final_hand=player.final_hand
            )
            players_data.append(player_flat.model_dump())

            # actions.jsonl
            for action_idx, action in enumerate(player.actions, 1):
                action_flat = ActionFlat(
                    hand_id=hand_id,
                    action_index=action_idx,
                    player_name=player.name,
                    street=action.street.value,
                    action_type=action.action_type.value,
                    amount_bb=action.amount_bb,
                    timestamp_sec=action.timestamp_sec,
                    description=action.description
                )
                actions_data.append(action_flat.model_dump())

    return {
        "hands": hands_data,
        "hand_players": players_data,
        "actions": actions_data
    }


def save_jsonl(data: List[dict], output_path: str):
    """
    딕셔너리 리스트를 JSONL 파일로 저장

    Args:
        data: 딕셔너리 리스트
        output_path: 출력 파일 경로
    """
    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    with open(output_file, "w", encoding="utf-8") as f:
        for item in data:
            json_line = json.dumps(item, ensure_ascii=False)
            f.write(json_line + "\n")

    print(f"[OK] Saved {len(data)} records to {output_path}")


def convert_and_save(hands: List[Hand], video_id: str, output_dir: str = "./output"):
    """
    Hand 객체를 JSONL 파일로 변환 및 저장

    Args:
        hands: Hand 객체 리스트
        video_id: 영상 ID
        output_dir: 출력 디렉토리
    """
    print(f"\n[*] Converting {len(hands)} hands to JSONL...")

    # 변환
    jsonl_data = hands_to_jsonl(hands, video_id)

    # 저장
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    save_jsonl(jsonl_data["hands"], output_path / "hands.jsonl")
    save_jsonl(jsonl_data["hand_players"], output_path / "hand_players.jsonl")
    save_jsonl(jsonl_data["actions"], output_path / "actions.jsonl")

    print(f"\n[OK] Conversion complete!")
    print(f"  - hands.jsonl: {len(jsonl_data['hands'])} records")
    print(f"  - hand_players.jsonl: {len(jsonl_data['hand_players'])} records")
    print(f"  - actions.jsonl: {len(jsonl_data['actions'])} records")

    return jsonl_data


if __name__ == "__main__":
    # 테스트용
    from backend.models.schemas import Hand, Player, StreetCards

    # 샘플 데이터
    hand = Hand(
        hand_number=1,
        start_sec=20.0,
        end_sec=46.0,
        duration_sec=26.0,
        board_cards=["Ah", "Kd", "7c"],
        flop=StreetCards(timestamp_sec=25.0, cards=["Ah", "Kd", "7c"]),
        players=[
            Player(name="Green", hole_cards=["3h", "3c"], is_winner=False),
            Player(name="Cassell", hole_cards=["Qh", "5d"], is_winner=True)
        ],
        winner="Cassell",
        confidence=0.95
    )

    jsonl_data = convert_and_save([hand], video_id="test_video", output_dir="./test_output")
