"""
JSONL 파일을 Firestore로 변환 및 업로드

Firestore 스키마:
- Collection: hands
  - Document: hand_id
    - Subcollection: players
    - Subcollection: actions
"""

import json
import sys
from pathlib import Path
from typing import Dict, List
from datetime import datetime

try:
    from google.cloud import firestore
    FIRESTORE_AVAILABLE = True
except ImportError:
    FIRESTORE_AVAILABLE = False
    print("[WARNING] google-cloud-firestore not installed")
    print("         Install: pip install google-cloud-firestore")


def read_jsonl(file_path: str) -> List[Dict]:
    """
    JSONL 파일 읽기

    Args:
        file_path: JSONL 파일 경로

    Returns:
        딕셔너리 리스트
    """
    data = []
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                data.append(json.loads(line))
    return data


def convert_to_firestore_schema(
    hands: List[Dict],
    players: List[Dict],
    actions: List[Dict]
) -> Dict[str, Dict]:
    """
    JSONL 데이터를 Firestore 스키마로 변환

    Args:
        hands: hands.jsonl 데이터
        players: hand_players.jsonl 데이터
        actions: actions.jsonl 데이터

    Returns:
        Firestore 스키마 딕셔너리 {hand_id: {hand_data, players, actions}}
    """
    firestore_data = {}

    # 1. Hands 데이터 매핑
    for hand in hands:
        hand_id = hand["hand_id"]

        firestore_data[hand_id] = {
            # 메타데이터
            "metadata": {
                "hand_id": hand_id,
                "hand_number": hand.get("hand_number", 0),
                "video_id": hand.get("video_id", ""),
                "created_at": datetime.utcnow().isoformat(),
                "source": "gemini_2.0_flash"
            },

            # 시간 정보
            "timing": {
                "start_sec": hand.get("start_sec", 0),
                "end_sec": hand.get("end_sec", 0),
                "duration_sec": hand.get("duration_sec", 0),
                "flop_timestamp": hand.get("flop_timestamp"),
                "turn_timestamp": hand.get("turn_timestamp"),
                "river_timestamp": hand.get("river_timestamp")
            },

            # 게임 정보
            "game": {
                "board_cards": hand.get("board_cards", []),
                "pot_size_bb": hand.get("pot_size_bb", 0),
                "pot_size_display": hand.get("pot_size_display", ""),
                "players_count": hand.get("players_count", 0),
                "winner": hand.get("winner"),
                "win_method": hand.get("win_method")
            },

            # 품질 정보
            "quality": {
                "confidence": hand.get("confidence", 0.0),
                "tags": hand.get("tags", [])
            },

            # Subcollections (나중에 추가)
            "players": [],
            "actions": []
        }

    # 2. Players 데이터 매핑
    for player in players:
        hand_id = player["hand_id"]

        if hand_id in firestore_data:
            player_data = {
                "player_name": player.get("player_name", ""),
                "seat_no": player.get("seat_no"),
                "hole_cards": player.get("hole_cards", []),
                "hole_cards_visible": player.get("hole_cards_visible", False),
                "starting_stack_bb": player.get("starting_stack_bb", 0),
                "ending_stack_bb": player.get("ending_stack_bb", 0),
                "stack_change_bb": player.get("stack_change_bb", 0),
                "starting_stack_display": player.get("starting_stack_display", ""),
                "ending_stack_display": player.get("ending_stack_display", ""),
                "stack_change_display": player.get("stack_change_display", ""),
                "is_winner": player.get("is_winner", False),
                "final_hand": player.get("final_hand")
            }

            firestore_data[hand_id]["players"].append(player_data)

    # 3. Actions 데이터 매핑
    for action in actions:
        hand_id = action["hand_id"]

        if hand_id in firestore_data:
            action_data = {
                "action_index": action.get("action_index", 0),
                "player_name": action.get("player_name", ""),
                "street": action.get("street", ""),
                "action_type": action.get("action_type", ""),
                "amount_bb": action.get("amount_bb", 0),
                "amount_display": action.get("amount_display", ""),
                "timestamp_sec": action.get("timestamp_sec", 0),
                "description": action.get("description")
            }

            firestore_data[hand_id]["actions"].append(action_data)

    return firestore_data


def upload_to_firestore(
    firestore_data: Dict[str, Dict],
    collection_name: str = "hands",
    dry_run: bool = False
):
    """
    Firestore에 데이터 업로드

    Args:
        firestore_data: 변환된 Firestore 데이터
        collection_name: Firestore collection 이름
        dry_run: True이면 실제 업로드하지 않고 미리보기만
    """
    if not FIRESTORE_AVAILABLE:
        print("[ERROR] google-cloud-firestore not installed")
        print("        Run: pip install google-cloud-firestore")
        return

    if dry_run:
        print(f"\n[DRY RUN] Firestore 업로드 미리보기")
        print(f"Collection: {collection_name}")
        print(f"Documents: {len(firestore_data)}")

        for hand_id, data in list(firestore_data.items())[:1]:
            print(f"\n샘플 Document: {hand_id}")
            print(f"  Metadata: {data['metadata']}")
            print(f"  Players: {len(data['players'])} players")
            print(f"  Actions: {len(data['actions'])} actions")

        print(f"\n[INFO] --dry-run 플래그 없이 실행하면 실제 업로드됩니다.")
        return

    # Firestore 클라이언트 초기화
    try:
        db = firestore.Client()
    except Exception as e:
        print(f"[ERROR] Firestore 클라이언트 초기화 실패: {e}")
        print(f"        GOOGLE_APPLICATION_CREDENTIALS 환경변수를 설정했는지 확인하세요")
        return

    print(f"\n[*] Firestore 업로드 시작...")
    print(f"    Collection: {collection_name}")
    print(f"    Documents: {len(firestore_data)}")

    uploaded = 0
    failed = 0

    for hand_id, data in firestore_data.items():
        try:
            # Hand 메인 문서 생성
            hand_ref = db.collection(collection_name).document(hand_id)

            # Subcollections 분리
            players_data = data.pop("players", [])
            actions_data = data.pop("actions", [])

            # Hand 문서 저장
            hand_ref.set(data)

            # Players subcollection
            for idx, player in enumerate(players_data):
                player_ref = hand_ref.collection("players").document(f"player_{idx:02d}")
                player_ref.set(player)

            # Actions subcollection
            for idx, action in enumerate(actions_data):
                action_ref = hand_ref.collection("actions").document(f"action_{idx:03d}")
                action_ref.set(action)

            uploaded += 1
            print(f"    [OK] {hand_id} ({len(players_data)} players, {len(actions_data)} actions)")

        except Exception as e:
            failed += 1
            print(f"    [ERROR] {hand_id}: {e}")

    print(f"\n[SUMMARY]")
    print(f"  Uploaded: {uploaded}")
    print(f"  Failed: {failed}")
    print(f"  Total: {len(firestore_data)}")


def main():
    import argparse

    parser = argparse.ArgumentParser(description="JSONL 파일을 Firestore로 변환 및 업로드")
    parser.add_argument(
        "output_dir",
        help="JSONL 파일이 있는 디렉토리 (예: output/wsop_complete_day1_table1)"
    )
    parser.add_argument(
        "--collection",
        default="hands",
        help="Firestore collection 이름 (기본: hands)"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="실제 업로드하지 않고 미리보기만"
    )

    args = parser.parse_args()

    output_dir = Path(args.output_dir)

    if not output_dir.exists():
        print(f"[ERROR] 디렉토리가 존재하지 않습니다: {output_dir}")
        sys.exit(1)

    # JSONL 파일 경로
    hands_file = output_dir / "hands.jsonl"
    players_file = output_dir / "hand_players.jsonl"
    actions_file = output_dir / "actions.jsonl"

    # 파일 존재 확인
    for file in [hands_file, players_file, actions_file]:
        if not file.exists():
            print(f"[ERROR] 파일이 존재하지 않습니다: {file}")
            sys.exit(1)

    print("=" * 70)
    print("  JSONL → Firestore 변환")
    print("=" * 70)
    print(f"Output Dir: {output_dir}")
    print(f"Collection: {args.collection}")
    print("=" * 70)

    # 1. JSONL 파일 읽기
    print("\n[1/3] Reading JSONL files...")
    hands = read_jsonl(hands_file)
    players = read_jsonl(players_file)
    actions = read_jsonl(actions_file)

    print(f"      Hands: {len(hands)}")
    print(f"      Players: {len(players)}")
    print(f"      Actions: {len(actions)}")

    # 2. Firestore 스키마로 변환
    print("\n[2/3] Converting to Firestore schema...")
    firestore_data = convert_to_firestore_schema(hands, players, actions)
    print(f"      Converted {len(firestore_data)} hand documents")

    # 3. Firestore 업로드
    print("\n[3/3] Uploading to Firestore...")
    upload_to_firestore(
        firestore_data,
        collection_name=args.collection,
        dry_run=args.dry_run
    )

    print("\n" + "=" * 70)
    print("  완료!")
    print("=" * 70)


if __name__ == "__main__":
    main()
