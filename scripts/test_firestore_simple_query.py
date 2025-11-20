"""
Firestore 단순 조회 테스트 (인덱스 불필요)

복합 인덱스 없이 작동하는 단순 쿼리로 데이터 확인
"""

import sys
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.storage.firestore_writer import FirestoreWriter


def test_simple_query():
    """인덱스 없이 작동하는 단순 조회 테스트"""

    print("\n" + "="*60)
    print("FIRESTORE 단순 조회 테스트 (인덱스 불필요)")
    print("="*60 + "\n")

    try:
        firestore_writer = FirestoreWriter()
        video_id = "test_firestore_day1_table1"

        # 1. 영상 메타데이터 조회 (인덱스 불필요)
        print(f"[1/3] 영상 메타데이터 조회...")
        video_ref = firestore_writer.db.collection('videos').document(video_id)
        video_doc = video_ref.get()

        if video_doc.exists:
            video_data = video_doc.to_dict()
            print(f"      [OK] 영상 발견: {video_id}")
            print(f"         - 토너먼트: {video_data.get('tournament_id')}")
            print(f"         - Day: {video_data.get('day')}, Table: {video_data.get('table')}")
            print(f"         - 블라인드: {video_data.get('blind_structure')}")
            print(f"         - 통계: {video_data.get('stats')}")
        else:
            print(f"      [ERROR] 영상 없음: {video_id}")
            return False

        # 2. 전체 핸드 조회 (인덱스 불필요 - where 조건만)
        print(f"\n[2/3] 핸드 데이터 조회 (video_id={video_id})...")
        hands_ref = firestore_writer.db.collection('hands')

        # 단순 where 조건만 (order_by 없음 - 인덱스 불필요!)
        query = hands_ref.where('video_id', '==', video_id)
        hands_docs = list(query.stream())

        print(f"      [OK] {len(hands_docs)}개 핸드 발견")

        # 3. 핸드 상세 정보 출력
        print(f"\n[3/3] 핸드 상세 정보:")
        for i, hand_doc in enumerate(hands_docs, 1):
            hand_data = hand_doc.to_dict()
            print(f"\n      Hand {i}:")
            print(f"         - Hand ID: {hand_doc.id}")
            print(f"         - Hand Number: {hand_data.get('hand_number')}")
            print(f"         - 시간: {hand_data.get('start_sec')}s - {hand_data.get('end_sec')}s")
            print(f"         - 보드 카드: {hand_data.get('board_cards')}")
            print(f"         - 팟 크기: {hand_data.get('pot_bb')} BB ({hand_data.get('pot_chips')} chips)")
            print(f"         - 승자: {hand_data.get('winner')}")
            print(f"         - Confidence: {hand_data.get('confidence')}")
            print(f"         - Validation: errors={hand_data.get('validation_errors_count')}, warnings={hand_data.get('validation_warnings_count')}")

            # 플레이어 서브컬렉션 확인
            players_ref = hand_doc.reference.collection('players')
            players = list(players_ref.stream())
            print(f"         - 플레이어 수: {len(players)}명")

            if players:
                for player_doc in players:
                    player_data = player_doc.to_dict()
                    print(f"            * {player_data.get('player_name')} (Seat {player_data.get('seat')})")
                    print(f"              홀 카드: {player_data.get('hole_cards')}")
                    print(f"              스택: {player_data.get('stack_before')} → {player_data.get('stack_after')}")

            # 액션 서브컬렉션 확인
            actions_ref = hand_doc.reference.collection('actions')
            actions = list(actions_ref.stream())
            print(f"         - 액션 수: {len(actions)}개")

            if actions and len(actions) <= 3:
                for action_doc in actions:
                    action_data = action_doc.to_dict()
                    print(f"            * [{action_data.get('street')}] {action_data.get('player_name')}: {action_data.get('action_type')} {action_data.get('amount') or ''}")

        print(f"\n" + "="*60)
        print("[OK] Firestore 데이터 저장 및 조회 성공!")
        print("="*60)
        print(f"\n[참고] 복합 인덱스 (video_id + hand_number) 빌드 완료 후")
        print(f"       정렬된 조회(order_by)가 가능합니다.")
        print(f"\n인덱스 상태 확인:")
        print(f"https://console.firebase.google.com/project/gg-poker-prod/firestore/indexes")

        return True

    except Exception as e:
        print(f"\n[ERROR] 테스트 실패: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = test_simple_query()
    sys.exit(0 if success else 1)
