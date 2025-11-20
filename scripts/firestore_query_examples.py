"""
Firestore 검색 쿼리 예시

다양한 검색 시나리오에 대한 실제 코드 예시
"""

from google.cloud import firestore
from typing import List, Dict


# Firestore 클라이언트 초기화
db = firestore.Client()
hands_ref = db.collection("hands")


# ============================================================
# 1. 기본 검색 (Equality Filter)
# ============================================================

def get_hand_by_id(hand_id: str) -> Dict:
    """
    특정 Hand 조회 (Primary Key 검색)

    예시: wsop_2025_day1_table1_h001
    """
    doc = hands_ref.document(hand_id).get()

    if doc.exists:
        return doc.to_dict()
    else:
        return None


def get_hands_by_winner(winner_name: str) -> List[Dict]:
    """
    특정 플레이어가 이긴 핸드 찾기

    예시: "Phil Hellmuth"가 이긴 모든 핸드
    """
    query = hands_ref.where("game.winner", "==", winner_name)
    results = query.stream()

    return [doc.to_dict() for doc in results]


def get_hands_by_video(video_id: str) -> List[Dict]:
    """
    특정 영상의 모든 핸드 조회

    예시: "wsop_2025_day1a_table1"의 모든 핸드
    """
    query = hands_ref.where("metadata.video_id", "==", video_id)
    results = query.stream()

    return [doc.to_dict() for doc in results]


# ============================================================
# 2. 범위 검색 (Range Filter)
# ============================================================

def get_hands_by_pot_range(min_bb: float, max_bb: float) -> List[Dict]:
    """
    팟 사이즈 범위로 검색

    예시: 100bb ~ 500bb 사이의 핸드
    """
    query = (hands_ref
             .where("game.pot_size_bb", ">=", min_bb)
             .where("game.pot_size_bb", "<=", max_bb)
             .order_by("game.pot_size_bb", direction=firestore.Query.DESCENDING))

    results = query.stream()
    return [doc.to_dict() for doc in results]


def get_hands_by_duration(min_sec: float, max_sec: float) -> List[Dict]:
    """
    핸드 길이(duration)로 검색

    예시: 60초 ~ 120초 사이의 핸드 (빠른 핸드)
    """
    query = (hands_ref
             .where("timing.duration_sec", ">=", min_sec)
             .where("timing.duration_sec", "<=", max_sec)
             .order_by("timing.duration_sec"))

    results = query.stream()
    return [doc.to_dict() for doc in results]


def get_high_confidence_hands(min_confidence: float = 0.8) -> List[Dict]:
    """
    고품질 핸드만 필터링 (confidence 기준)

    예시: confidence >= 0.8인 핸드만
    """
    query = (hands_ref
             .where("quality.confidence", ">=", min_confidence)
             .order_by("quality.confidence", direction=firestore.Query.DESCENDING))

    results = query.stream()
    return [doc.to_dict() for doc in results]


# ============================================================
# 3. Array 검색
# ============================================================

def get_hands_with_specific_board(board_cards: List[str]) -> List[Dict]:
    """
    특정 보드 카드가 포함된 핸드 검색

    예시: 플랍에 "As"가 나온 핸드
    """
    query = hands_ref.where("game.board_cards", "array_contains", board_cards[0])
    results = query.stream()

    # 추가 필터링 (Firestore는 array_contains_any 제한 있음)
    hands = []
    for doc in results:
        data = doc.to_dict()
        board = data.get("game", {}).get("board_cards", [])

        if all(card in board for card in board_cards):
            hands.append(data)

    return hands


def get_hands_with_tag(tag: str) -> List[Dict]:
    """
    특정 태그가 있는 핸드 검색

    예시: "bluff", "all-in", "bad-beat" 등
    """
    query = hands_ref.where("quality.tags", "array_contains", tag)
    results = query.stream()

    return [doc.to_dict() for doc in results]


# ============================================================
# 4. Subcollection 검색
# ============================================================

def get_players_in_hand(hand_id: str) -> List[Dict]:
    """
    특정 핸드의 모든 플레이어 조회
    """
    players_ref = hands_ref.document(hand_id).collection("players")
    results = players_ref.stream()

    return [doc.to_dict() for doc in results]


def get_actions_in_hand(hand_id: str, street: str = None) -> List[Dict]:
    """
    특정 핸드의 액션 조회 (스트리트 필터링 옵션)

    Args:
        hand_id: Hand ID
        street: "PREFLOP", "FLOP", "TURN", "RIVER" (옵션)
    """
    actions_ref = hands_ref.document(hand_id).collection("actions")

    if street:
        query = actions_ref.where("street", "==", street).order_by("action_index")
        results = query.stream()
    else:
        results = actions_ref.order_by("action_index").stream()

    return [doc.to_dict() for doc in results]


def get_player_winrate(player_name: str) -> Dict:
    """
    특정 플레이어의 승률 계산

    Firestore Aggregation Query 사용
    """
    # 전체 참여 핸드 수 (Subcollection 검색 필요)
    # Note: Firestore는 collection group query 필요
    players_query = db.collection_group("players").where("player_name", "==", player_name)
    total_hands = len(list(players_query.stream()))

    # 승리 핸드 수
    winners_query = hands_ref.where("game.winner", "==", player_name)
    wins = len(list(winners_query.stream()))

    return {
        "player_name": player_name,
        "total_hands": total_hands,
        "wins": wins,
        "winrate": wins / total_hands if total_hands > 0 else 0
    }


# ============================================================
# 5. 복합 검색 (Composite Query)
# ============================================================

def get_big_pots_with_winner(min_bb: float, winner: str) -> List[Dict]:
    """
    복합 조건: 큰 팟 + 특정 승자

    예시: 100bb 이상 팟에서 "Phil Hellmuth"가 이긴 핸드
    """
    query = (hands_ref
             .where("game.pot_size_bb", ">=", min_bb)
             .where("game.winner", "==", winner)
             .order_by("game.pot_size_bb", direction=firestore.Query.DESCENDING))

    results = query.stream()
    return [doc.to_dict() for doc in results]


def get_all_in_hands(min_stack_change: float = 20.0) -> List[Dict]:
    """
    올인 의심 핸드 찾기 (스택 변화가 큰 핸드)

    Note: Subcollection 검색 필요 (Collection Group Query)
    """
    # Collection Group Query로 모든 players 검색
    players_query = (db.collection_group("players")
                     .where("stack_change_bb", ">=", min_stack_change))

    results = players_query.stream()

    # Hand ID 추출
    hand_ids = set()
    for doc in results:
        # Document path: hands/{hand_id}/players/{player_id}
        hand_id = doc.reference.parent.parent.id
        hand_ids.add(hand_id)

    # 해당 Hand 문서들 조회
    hands = []
    for hand_id in hand_ids:
        hand_doc = hands_ref.document(hand_id).get()
        if hand_doc.exists:
            hands.append(hand_doc.to_dict())

    return hands


# ============================================================
# 6. 페이지네이션 (Pagination)
# ============================================================

def get_hands_paginated(page_size: int = 10, last_doc_id: str = None) -> Dict:
    """
    페이지네이션 검색

    Args:
        page_size: 한 페이지 크기
        last_doc_id: 이전 페이지 마지막 문서 ID (None이면 첫 페이지)

    Returns:
        {
            "hands": [...],
            "last_doc_id": "...",
            "has_more": True/False
        }
    """
    query = hands_ref.order_by("metadata.hand_number").limit(page_size + 1)

    if last_doc_id:
        # 이전 페이지 마지막 문서부터 시작
        last_doc = hands_ref.document(last_doc_id).get()
        query = query.start_after(last_doc)

    results = list(query.stream())

    has_more = len(results) > page_size
    hands = [doc.to_dict() for doc in results[:page_size]]
    last_id = results[page_size - 1].id if len(results) >= page_size else None

    return {
        "hands": hands,
        "last_doc_id": last_id,
        "has_more": has_more
    }


# ============================================================
# 7. 집계 쿼리 (Aggregation)
# ============================================================

def get_video_statistics(video_id: str) -> Dict:
    """
    특정 영상의 통계 계산

    Returns:
        {
            "total_hands": 100,
            "total_pot_bb": 5000,
            "avg_pot_bb": 50,
            "avg_duration_sec": 120,
            "unique_winners": ["Player1", "Player2", ...]
        }
    """
    query = hands_ref.where("metadata.video_id", "==", video_id)
    results = list(query.stream())

    total_hands = len(results)
    total_pot = 0
    total_duration = 0
    winners = set()

    for doc in results:
        data = doc.to_dict()
        total_pot += data.get("game", {}).get("pot_size_bb", 0)
        total_duration += data.get("timing", {}).get("duration_sec", 0)

        winner = data.get("game", {}).get("winner")
        if winner:
            winners.add(winner)

    return {
        "video_id": video_id,
        "total_hands": total_hands,
        "total_pot_bb": total_pot,
        "avg_pot_bb": total_pot / total_hands if total_hands > 0 else 0,
        "avg_duration_sec": total_duration / total_hands if total_hands > 0 else 0,
        "unique_winners": list(winners)
    }


# ============================================================
# 8. 실시간 리스너 (Real-time Listener)
# ============================================================

def watch_new_hands(callback):
    """
    새로운 핸드가 추가되면 실시간 알림

    Args:
        callback: 콜백 함수 (doc_snapshot, changes, read_time)
    """
    # 최근 1시간 이내 추가된 핸드만 감시
    from datetime import datetime, timedelta
    one_hour_ago = datetime.utcnow() - timedelta(hours=1)

    query = hands_ref.where("metadata.created_at", ">=", one_hour_ago.isoformat())

    # 리스너 등록
    watch = query.on_snapshot(callback)

    return watch  # watch.unsubscribe()로 중지 가능


# ============================================================
# 9. Full-Text Search (제한적)
# ============================================================

def search_hands_by_prefix(video_id_prefix: str) -> List[Dict]:
    """
    접두사 검색 (Full-text search 제한적 지원)

    예시: "wsop_2025" 로 시작하는 모든 영상
    """
    # Firestore는 >= prefix, < prefix + '\uf8ff' 범위 검색
    query = (hands_ref
             .where("metadata.video_id", ">=", video_id_prefix)
             .where("metadata.video_id", "<", video_id_prefix + "\uf8ff"))

    results = query.stream()
    return [doc.to_dict() for doc in results]


# ============================================================
# 사용 예시
# ============================================================

if __name__ == "__main__":
    # 1. 특정 핸드 조회
    hand = get_hand_by_id("wsop_2025_day1_table1_h001")
    print(f"Hand: {hand}")

    # 2. 큰 팟 찾기
    big_pots = get_hands_by_pot_range(min_bb=50, max_bb=1000)
    print(f"Big pots: {len(big_pots)} hands")

    # 3. 특정 플레이어 승률
    stats = get_player_winrate("Phil Hellmuth")
    print(f"Player stats: {stats}")

    # 4. 페이지네이션
    page1 = get_hands_paginated(page_size=10)
    print(f"Page 1: {len(page1['hands'])} hands, has_more={page1['has_more']}")

    # 5. 영상 통계
    video_stats = get_video_statistics("wsop_2025_day1_table1")
    print(f"Video stats: {video_stats}")
