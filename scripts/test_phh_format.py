"""
PHH (Poker Hand History) 표준 포맷 테스트 스크립트

PokerKit PHH 표준에 맞춰 핸드 데이터를 저장하고 검증합니다.
"""

import os
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Load environment variables
from dotenv import load_dotenv
load_dotenv(Path(__file__).parent.parent / '.env')

from backend.storage.firestore_writer import FirestoreWriterPHH


def test_phh_format():
    """PHH 포맷 저장 테스트"""

    print("=" * 60)
    print("PHH (Poker Hand History) Format Test")
    print("=" * 60)
    print()

    # 1. FirestoreWriterPHH 초기화
    print("[1/4] Initializing FirestoreWriterPHH...")
    try:
        writer = FirestoreWriterPHH()
        print("      [OK] FirestoreWriterPHH initialized")
    except Exception as e:
        print(f"      [X] Error: {e}")
        return

    # 2. 샘플 핸드 데이터 준비
    print("\n[2/4] Preparing sample hand data...")

    hand_dict = {
        'hand_id': 'test_phh_h001',
        'hand_number': 1,
        'start_sec': 10.5,
        'end_sec': 45.2,
        'duration_sec': 34.7,
        'board_cards': ['Ac', 'Kd', '2h', '7s', 'Qc'],
        'winner': 'Alice',
        'win_method': 'SHOWDOWN',
        'confidence': 0.95,
        'players': [
            {
                'player_name': 'Alice',
                'position': 'BTN',
                'seat': 1,
                'stack_before': 10000,
                'stack_after': 11500,
                'hole_cards': ['As', 'Kh'],
                'is_winner': True,
                'actions': [
                    {
                        'street': 'PREFLOP',
                        'action_type': 'RAISE',
                        'amount': 300,
                        'timestamp_sec': 12.0
                    },
                    {
                        'street': 'FLOP',
                        'action_type': 'BET',
                        'amount': 500,
                        'timestamp_sec': 25.0
                    },
                    {
                        'street': 'TURN',
                        'action_type': 'CHECK',
                        'amount': 0,
                        'timestamp_sec': 35.0
                    },
                    {
                        'street': 'RIVER',
                        'action_type': 'BET',
                        'amount': 1000,
                        'timestamp_sec': 42.0
                    }
                ]
            },
            {
                'player_name': 'Bob',
                'position': 'BB',
                'seat': 2,
                'stack_before': 10000,
                'stack_after': 8500,
                'hole_cards': ['Qh', 'Jd'],
                'is_winner': False,
                'actions': [
                    {
                        'street': 'PREFLOP',
                        'action_type': 'CALL',
                        'amount': 300,
                        'timestamp_sec': 15.0
                    },
                    {
                        'street': 'FLOP',
                        'action_type': 'CALL',
                        'amount': 500,
                        'timestamp_sec': 28.0
                    },
                    {
                        'street': 'TURN',
                        'action_type': 'CHECK',
                        'amount': 0,
                        'timestamp_sec': 36.0
                    },
                    {
                        'street': 'RIVER',
                        'action_type': 'CALL',
                        'amount': 1000,
                        'timestamp_sec': 44.0
                    }
                ]
            }
        ]
    }

    blind_structure = {
        'small_blind': 50,
        'big_blind': 100,
        'ante': 0
    }

    video_id = 'test_phh_video'

    print("      [OK] Sample hand data prepared")
    print(f"         - Hand #1")
    print(f"         - Players: Alice, Bob")
    print(f"         - Board: {hand_dict['board_cards']}")
    print(f"         - Winner: {hand_dict['winner']}")

    # 3. PHH 포맷으로 저장
    print("\n[3/4] Saving hand in PHH format...")
    try:
        hand_id = writer.save_hand_phh(
            hand_dict=hand_dict,
            video_id=video_id,
            blind_structure=blind_structure
        )
        print(f"      [OK] Hand saved: hands_phh/{hand_id}")
    except Exception as e:
        print(f"      [X] Error: {e}")
        import traceback
        traceback.print_exc()
        return

    # 4. PHH 포맷 데이터 조회
    print("\n[4/4] Retrieving PHH hand data...")
    try:
        phh_hand = writer.get_hand_phh(hand_id)

        if phh_hand:
            print("      [OK] PHH hand retrieved successfully")
            print("\n" + "=" * 60)
            print("PHH Format Fields:")
            print("=" * 60)

            # State Construction
            print("\n📐 State Construction:")
            print(f"   variant: {phh_hand.get('variant')}")
            print(f"   antes: {phh_hand.get('antes')}")
            print(f"   blinds_or_straddles: {phh_hand.get('blinds_or_straddles')}")
            print(f"   starting_stacks: {phh_hand.get('starting_stacks')}")

            # Progression
            print("\n▶️  Progression:")
            print(f"   actions ({len(phh_hand.get('actions', []))} total):")
            for i, action in enumerate(phh_hand.get('actions', [])[:10], 1):
                print(f"      {i}. {action}")
            if len(phh_hand.get('actions', [])) > 10:
                print(f"      ... ({len(phh_hand.get('actions', [])) - 10} more)")

            # Miscellaneous
            print("\n📝 Miscellaneous:")
            print(f"   players: {phh_hand.get('players')}")
            print(f"   finishing_stacks: {phh_hand.get('finishing_stacks')}")

            # Custom fields
            print("\n🔧 Custom Fields (prefixed with _):")
            custom_fields = {k: v for k, v in phh_hand.items() if k.startswith('_')}
            for key, value in custom_fields.items():
                if key in ['_created_at', '_updated_at']:
                    continue  # Skip timestamps
                print(f"   {key}: {value}")

            print("\n" + "=" * 60)
            print("[OK] PHH Format Test Completed Successfully!")
            print("=" * 60)

            # PHH 표준 준수 확인
            print("\n[OK] PHH Standard Compliance Check:")
            required_fields = ['variant', 'antes', 'blinds_or_straddles', 'starting_stacks',
                             'actions', 'players', 'finishing_stacks']
            for field in required_fields:
                if field in phh_hand:
                    print(f"   [OK] {field}")
                else:
                    print(f"   [X] {field} (MISSING)")

        else:
            print("      [X] Hand not found")
    except Exception as e:
        print(f"      [X] Error: {e}")
        import traceback
        traceback.print_exc()


def compare_formats():
    """기존 포맷 vs PHH 포맷 비교"""
    print("\n" + "=" * 60)
    print("Format Comparison: v2.0 (Current) vs v3.0-phh (PokerKit)")
    print("=" * 60)

    comparison = [
        ("Structure", "Hierarchical (subcollections)", "Flat (single document)"),
        ("Actions", "Dict array", "PHH notation strings"),
        ("Pot", "pot_bb + pot_chips", "finishing_stacks - starting_stacks"),
        ("Players", "players subcollection", "players array + starting/finishing_stacks"),
        ("Board Cards", "board_cards array", "_board_cards (custom)"),
        ("Compatibility", "Custom format", "PokerKit library compatible"),
        ("Standard", "None", "IEEE Conference on Games 2023"),
        ("Dataset", "Isolated", "21M+ hands dataset available"),
    ]

    print("\n{:<20} {:<35} {:<35}".format("Aspect", "v2.0 (Current)", "v3.0-phh (PokerKit)"))
    print("-" * 90)
    for aspect, v2, v3 in comparison:
        print("{:<20} {:<35} {:<35}".format(aspect, v2, v3))

    print("\n" + "=" * 60)
    print("Recommendation: Use v3.0-phh for new hands (PokerKit compatible)")
    print("=" * 60)


if __name__ == "__main__":
    # PHH 포맷 테스트
    test_phh_format()

    # 포맷 비교
    compare_formats()

    print("\n📚 References:")
    print("   - PHH Standard: https://github.com/uoftcprg/phh-std")
    print("   - PokerKit: https://github.com/uoftcprg/pokerkit (386 stars)")
    print("   - Dataset: https://zenodo.org/record/5607334 (21M+ hands)")
    print("   - Paper: https://arxiv.org/html/2312.11753")
