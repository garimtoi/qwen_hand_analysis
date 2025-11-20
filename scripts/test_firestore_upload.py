"""
Firestore 업로드 테스트 스크립트

GCS 영상을 분석하고 Firestore에 자동 업로드하는 과정을 테스트합니다.
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from scripts.analyze_gcs_direct import analyze_gcs_video_direct
from backend.storage.firestore_writer import FirestoreWriter


def test_firestore_upload():
    """Firestore 업로드 테스트"""

    print("\n" + "="*60)
    print("FIRESTORE 업로드 테스트 시작")
    print("="*60 + "\n")

    # 테스트용 GCS URI (실제 존재하는 영상)
    gcs_uri = "gs://wsop-archive-raw/Archive-MAM_Sample.mp4"
    tournament_id = "test_firestore"
    day = 1
    table_no = 1
    small_blind = 50
    big_blind = 100
    ante = 0

    print(f"[1/4] GCS 영상 분석 시작...")
    print(f"      GCS URI: {gcs_uri}")
    print(f"      Tournament: {tournament_id}")
    print(f"      Blinds: {small_blind}/{big_blind} (Ante: {ante})")
    print()

    try:
        # 분석 실행 (Firestore 업로드 포함)
        hands = analyze_gcs_video_direct(
            gcs_uri=gcs_uri,
            tournament_id=tournament_id,
            day=day,
            table_no=table_no,
            small_blind=small_blind,
            big_blind=big_blind,
            ante=ante,
            upload_to_gcs=False  # GCS 백업 비활성화 (Firestore만 테스트)
        )

        print(f"\n[2/4] 분석 완료: {len(hands)}개 핸드 감지")

        # Firestore에서 데이터 조회 테스트
        print(f"\n[3/4] Firestore에서 데이터 조회 중...")

        firestore_writer = FirestoreWriter()
        video_id = f"{tournament_id}_day{day}_table{table_no}"

        # 영상 메타데이터 조회
        video_ref = firestore_writer.db.collection('videos').document(video_id)
        video_doc = video_ref.get()

        if video_doc.exists:
            print(f"      [OK] 영상 메타데이터 발견: {video_id}")
            video_data = video_doc.to_dict()
            print(f"         - 토너먼트: {video_data.get('tournament_id')}")
            print(f"         - 블라인드: {video_data.get('blind_structure')}")
            print(f"         - 통계: {video_data.get('stats')}")
        else:
            print(f"      [ERROR] 영상 메타데이터 없음: {video_id}")

        # 핸드 데이터 조회
        hands_ref = firestore_writer.db.collection('hands')
        query = hands_ref.where('video_id', '==', video_id).order_by('hand_number')
        hands_docs = list(query.stream())

        print(f"\n[4/4] Firestore 핸드 데이터 조회 결과:")
        print(f"      총 {len(hands_docs)}개 핸드 발견")

        if hands_docs:
            # 첫 번째 핸드 상세 정보
            first_hand = hands_docs[0].to_dict()
            print(f"\n      첫 번째 핸드 상세:")
            print(f"         - Hand ID: {hands_docs[0].id}")
            print(f"         - Hand Number: {first_hand.get('hand_number')}")
            print(f"         - 시간: {first_hand.get('start_sec')}s - {first_hand.get('end_sec')}s")
            print(f"         - 보드 카드: {first_hand.get('board_cards')}")
            print(f"         - 팟 크기: {first_hand.get('pot_bb')} BB ({first_hand.get('pot_chips')} chips)")
            print(f"         - 승자: {first_hand.get('winner')}")
            print(f"         - Confidence: {first_hand.get('confidence')}")

            # 플레이어 서브컬렉션 확인
            players_ref = hands_docs[0].reference.collection('players')
            players = list(players_ref.stream())
            print(f"         - 플레이어 수: {len(players)}명")

            # 액션 서브컬렉션 확인
            actions_ref = hands_docs[0].reference.collection('actions')
            actions = list(actions_ref.stream())
            print(f"         - 액션 수: {len(actions)}개")

        print(f"\n" + "="*60)
        print("[OK] FIRESTORE 업로드 테스트 성공!")
        print("="*60)
        print(f"\nFirebase Console에서 확인:")
        print(f"https://console.firebase.google.com/project/{firestore_writer.project_id}/firestore/data/videos/{video_id}")

        return True

    except Exception as e:
        print(f"\n[ERROR] 테스트 실패: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = test_firestore_upload()
    sys.exit(0 if success else 1)
