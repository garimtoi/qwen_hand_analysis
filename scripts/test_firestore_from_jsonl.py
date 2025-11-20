"""
기존 JSONL 데이터를 Firestore에 저장하는 테스트 스크립트

Usage:
    python scripts/test_firestore_from_jsonl.py output/wsop_complete_day1_table1
"""

import os
import sys
import json
from pathlib import Path
from typing import List, Dict, Any
from dotenv import load_dotenv

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))
load_dotenv()

from backend.models.schemas import Hand, Player, PlayerAction
from backend.storage.firestore_writer import FirestoreWriter


def load_jsonl(file_path: str) -> List[Dict[str, Any]]:
    """JSONL 파일 읽기"""
    data = []
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                data.append(json.loads(line))
    return data


def load_metadata(metadata_path: str) -> Dict[str, Any]:
    """metadata.json 읽기"""
    with open(metadata_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def reconstruct_hands_from_jsonl(
    hands_data: List[Dict],
    players_data: List[Dict],
    actions_data: List[Dict]
) -> List[Hand]:
    """
    JSONL 데이터를 Hand 객체로 재구성

    Args:
        hands_data: hands.jsonl 데이터
        players_data: hand_players.jsonl 데이터
        actions_data: actions.jsonl 데이터

    Returns:
        Hand 객체 리스트
    """
    hands = []

    for hand_dict in hands_data:
        hand_id = hand_dict['hand_id']

        # 이 핸드의 플레이어 찾기
        hand_players = [p for p in players_data if p['hand_id'] == hand_id]

        # 플레이어별 액션 찾기
        players = []
        for player_dict in hand_players:
            player_name = player_dict['player_name']

            # 이 플레이어의 액션 찾기
            player_actions = [
                a for a in actions_data
                if a['hand_id'] == hand_id and a['player_name'] == player_name
            ]

            # PlayerAction 객체 생성
            actions = []
            for action_dict in player_actions:
                action = PlayerAction(
                    action_index=action_dict['action_index'],
                    player_name=action_dict['player_name'],
                    street=action_dict['street'],
                    action_type=action_dict['action_type'],
                    amount_bb=action_dict.get('amount_bb'),
                    timestamp_sec=action_dict.get('timestamp_sec'),
                    description=action_dict.get('description')
                )
                actions.append(action)

            # Player 객체 생성
            player = Player(
                player_name=player_dict['player_name'],
                seat_no=player_dict['seat_no'],
                hole_cards=player_dict.get('hole_cards', []),
                hole_cards_visible=player_dict.get('hole_cards_visible', False),
                starting_stack_bb=player_dict.get('starting_stack_bb'),
                ending_stack_bb=player_dict.get('ending_stack_bb'),
                stack_change_bb=player_dict.get('stack_change_bb'),
                is_winner=player_dict.get('is_winner', False),
                final_hand=player_dict.get('final_hand'),
                actions=actions
            )
            players.append(player)

        # Hand 객체 생성
        hand = Hand(
            hand_id=hand_dict['hand_id'],
            hand_number=hand_dict['hand_number'],
            video_id=hand_dict['video_id'],
            start_sec=hand_dict['start_sec'],
            end_sec=hand_dict['end_sec'],
            duration_sec=hand_dict.get('duration_sec'),
            board_cards=hand_dict.get('board_cards', []),
            flop_timestamp=hand_dict.get('flop_timestamp'),
            turn_timestamp=hand_dict.get('turn_timestamp'),
            river_timestamp=hand_dict.get('river_timestamp'),
            pot_size_bb=hand_dict.get('pot_size_bb'),
            players_count=hand_dict.get('players_count'),
            winner=hand_dict.get('winner'),
            win_method=hand_dict.get('win_method'),
            tags=hand_dict.get('tags', []),
            confidence=hand_dict.get('confidence'),
            players=players
        )
        hands.append(hand)

    return hands


def test_firestore_save(output_dir: str):
    """
    기존 JSONL 데이터를 Firestore에 저장 테스트

    Args:
        output_dir: JSONL 파일이 있는 디렉토리 (예: output/wsop_complete_day1_table1)
    """
    output_path = Path(output_dir)

    if not output_path.exists():
        print(f"[ERROR] Directory not found: {output_dir}")
        sys.exit(1)

    print(f"\n{'='*70}")
    print(f"  Firestore 저장 테스트")
    print(f"{'='*70}\n")
    print(f"Input directory: {output_dir}")

    # 1. metadata.json 읽기
    print("\n[1/5] Loading metadata...")
    metadata_path = output_path / "metadata.json"
    if not metadata_path.exists():
        print(f"[ERROR] metadata.json not found in {output_dir}")
        sys.exit(1)

    metadata = load_metadata(metadata_path)
    video_id = metadata['video_id']
    tournament_id = metadata['tournament_id']
    blind_structure = metadata['blind_structure']
    big_blind = blind_structure['big_blind']

    print(f"      Video ID: {video_id}")
    print(f"      Tournament: {tournament_id}")
    print(f"      Big Blind: {big_blind}")

    # 2. JSONL 파일 읽기
    print("\n[2/5] Loading JSONL files...")
    hands_data = load_jsonl(output_path / "hands.jsonl")
    players_data = load_jsonl(output_path / "hand_players.jsonl")
    actions_data = load_jsonl(output_path / "actions.jsonl")

    print(f"      Hands: {len(hands_data)}")
    print(f"      Players: {len(players_data)}")
    print(f"      Actions: {len(actions_data)}")

    # 3. Hand 객체로 재구성
    print("\n[3/5] Reconstructing Hand objects...")
    hands = reconstruct_hands_from_jsonl(hands_data, players_data, actions_data)
    print(f"      Reconstructed {len(hands)} hands")

    # 4. Firestore에 저장
    print("\n[4/5] Saving to Firestore...")

    # GCP_PROJECT_ID 확인
    gcp_project_id = os.getenv("GCP_PROJECT_ID")
    if not gcp_project_id:
        print("[ERROR] GCP_PROJECT_ID not set in .env file")
        print("Please add: GCP_PROJECT_ID=your_project_id")
        sys.exit(1)

    writer = FirestoreWriter(project_id=gcp_project_id)

    # 4.1. 영상 메타데이터 저장
    print("      [4.1/5] Saving video metadata...")
    writer.save_video_metadata(
        video_id=video_id,
        tournament_id=tournament_id,
        day=1,  # metadata에서 가져오면 좋겠지만, 일단 하드코딩
        table=1,
        gcs_uri="",  # 로컬 테스트라서 GCS URI 없음
        blind_structure=blind_structure,
        video_info=metadata.get('video_info', {}),
        analysis_info=metadata.get('analysis_info', {}),
        stats={
            'total_hands': len(hands),
            'total_players': 0,  # 업데이트 예정
            'total_actions': 0   # 업데이트 예정
        }
    )

    # 4.2. 핸드 데이터 저장
    print(f"      [4.2/5] Saving {len(hands)} hands...")
    for i, hand in enumerate(hands, 1):
        # TODO: Vector embedding 생성 (향후 추가)
        summary = f"Hand {hand.hand_number}: {hand.winner} wins {hand.pot_size_bb}BB pot"
        embedding = None

        writer.save_hand(
            hand=hand,
            big_blind=big_blind,
            summary=summary,
            embedding=embedding
        )

        if i % 5 == 0 or i == len(hands):
            print(f"            Progress: {i}/{len(hands)} hands saved")

    # 4.3. 통계 업데이트
    print("      [4.3/5] Updating video statistics...")
    writer.update_video_stats(video_id, hands)

    # 5. 완료
    print(f"\n{'='*70}")
    print(f"  Test Complete!")
    print(f"{'='*70}")
    print(f"Video ID: {video_id}")
    print(f"Hands saved: {len(hands)}")
    print(f"Firestore path: videos/{video_id}")
    print(f"Firestore collection: hands (filter: video_id == '{video_id}')")
    print()
    print(f"View in Firestore Console:")
    print(f"https://console.cloud.google.com/firestore/data/videos/{video_id}?project={gcp_project_id}")
    print(f"{'='*70}\n")


def main():
    """메인 함수"""
    if len(sys.argv) < 2:
        print("Usage: python scripts/test_firestore_from_jsonl.py <output_dir>")
        print("Example: python scripts/test_firestore_from_jsonl.py output/wsop_complete_day1_table1")
        sys.exit(1)

    output_dir = sys.argv[1]

    try:
        test_firestore_save(output_dir)
        return 0
    except Exception as e:
        print(f"\n[ERROR] Test failed: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit(main())
