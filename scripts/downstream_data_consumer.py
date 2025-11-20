"""
뒤 프로젝트용 데이터 소비 예시

GCS + Firestore에서 포커 분석 데이터를 검색하고 다운로드하는 방법을 보여줍니다.
"""

import json
from typing import List, Dict, Optional
from google.cloud import storage, firestore
import tempfile
from pathlib import Path


class PokerDataConsumer:
    """
    뒤 프로젝트가 포커 분석 데이터를 소비하는 클래스

    사용 예시:
        consumer = PokerDataConsumer()

        # 1. 특정 비디오 데이터 찾기
        data = consumer.get_video_analysis("wsop_2025_day1_table1")

        # 2. 조건으로 검색
        videos = consumer.search_videos(tournament_id="wsop_2025", day=1)

        # 3. JSONL 다운로드
        hands = consumer.download_hands("wsop_2025_day1_table1")
    """

    def __init__(self, bucket_name: str = "poker-analysis-data"):
        self.storage_client = storage.Client()
        self.bucket = self.storage_client.bucket(bucket_name)
        self.firestore_db = firestore.Client()

    # ========================================================================
    # 1. Firestore에서 메타데이터 검색
    # ========================================================================

    def get_video_analysis(self, video_id: str) -> Optional[Dict]:
        """
        특정 비디오 분석 결과 조회

        Args:
            video_id: Video ID (예: "wsop_2025_day1_table1")

        Returns:
            메타데이터 dict 또는 None
        """
        doc_ref = self.firestore_db.collection("video_analysis").document(video_id)
        doc = doc_ref.get()

        if doc.exists:
            return doc.to_dict()
        else:
            return None

    def search_videos(
        self,
        tournament_id: Optional[str] = None,
        day: Optional[int] = None,
        table: Optional[int] = None,
        min_hands: Optional[int] = None
    ) -> List[Dict]:
        """
        조건으로 비디오 검색

        Args:
            tournament_id: 토너먼트 ID (예: "wsop_2025")
            day: Day number (예: 1)
            table: Table number (예: 1)
            min_hands: 최소 핸드 수 (예: 10)

        Returns:
            검색 결과 리스트
        """
        query = self.firestore_db.collection("video_analysis")

        # 조건 추가
        if tournament_id:
            query = query.where("tournament_id", "==", tournament_id)
        if day:
            query = query.where("day", "==", day)
        if table:
            query = query.where("table", "==", table)
        if min_hands:
            query = query.where("stats.total_hands", ">=", min_hands)

        results = query.stream()
        return [doc.to_dict() for doc in results]

    def list_all_tournaments(self) -> List[str]:
        """모든 토너먼트 목록 조회"""
        videos = self.firestore_db.collection("video_analysis").stream()
        tournaments = set()

        for video in videos:
            data = video.to_dict()
            tournaments.add(data.get("tournament_id"))

        return sorted(list(tournaments))

    # ========================================================================
    # 2. GCS에서 JSONL 다운로드
    # ========================================================================

    def download_hands(self, video_id: str) -> List[Dict]:
        """
        Hands JSONL 다운로드 및 파싱

        Args:
            video_id: Video ID

        Returns:
            Hands 리스트 (dict)
        """
        # 1. Firestore에서 GCS URI 찾기
        metadata = self.get_video_analysis(video_id)
        if not metadata:
            raise ValueError(f"Video not found: {video_id}")

        hands_uri = metadata["gcs_uris"]["hands"]

        # 2. GCS에서 다운로드
        return self._download_jsonl(hands_uri)

    def download_players(self, video_id: str) -> List[Dict]:
        """Players JSONL 다운로드"""
        metadata = self.get_video_analysis(video_id)
        if not metadata:
            raise ValueError(f"Video not found: {video_id}")

        players_uri = metadata["gcs_uris"]["players"]
        return self._download_jsonl(players_uri)

    def download_actions(self, video_id: str) -> List[Dict]:
        """Actions JSONL 다운로드"""
        metadata = self.get_video_analysis(video_id)
        if not metadata:
            raise ValueError(f"Video not found: {video_id}")

        actions_uri = metadata["gcs_uris"]["actions"]
        return self._download_jsonl(actions_uri)

    def download_all(self, video_id: str) -> Dict[str, List[Dict]]:
        """
        모든 JSONL 파일 한 번에 다운로드

        Returns:
            {
                "hands": [...],
                "players": [...],
                "actions": [...]
            }
        """
        return {
            "hands": self.download_hands(video_id),
            "players": self.download_players(video_id),
            "actions": self.download_actions(video_id)
        }

    def _download_jsonl(self, gcs_uri: str) -> List[Dict]:
        """GCS URI에서 JSONL 다운로드 및 파싱"""
        # GCS URI 파싱 (gs://bucket/path)
        parts = gcs_uri.replace("gs://", "").split("/", 1)
        bucket_name = parts[0]
        blob_path = parts[1]

        # 다운로드
        bucket = self.storage_client.bucket(bucket_name)
        blob = bucket.blob(blob_path)

        # 임시 파일로 다운로드
        with tempfile.NamedTemporaryFile(mode='w+', delete=False, suffix='.jsonl') as tmp:
            blob.download_to_filename(tmp.name)
            tmp.flush()

            # JSONL 파싱
            with open(tmp.name, 'r', encoding='utf-8') as f:
                return [json.loads(line) for line in f]

    # ========================================================================
    # 3. 고급 검색 및 필터링
    # ========================================================================

    def find_big_pots(self, min_bb: float = 100.0) -> List[Dict]:
        """
        큰 팟 핸드 찾기 (Firestore 요약 + GCS 상세 데이터)

        Note: 현재는 전체 JSONL을 다운로드해서 필터링.
              향후 Firestore에 hands_summary Subcollection 추가하면 더 효율적.
        """
        # 모든 비디오 검색
        all_videos = self.search_videos()

        big_pot_hands = []

        for video_metadata in all_videos:
            video_id = video_metadata.get("tournament_id") + "_day" + str(video_metadata.get("day")) + "_table" + str(video_metadata.get("table"))

            # Hands 다운로드
            hands = self.download_hands(video_id)

            # 필터링
            for hand in hands:
                if hand.get("pot_size_bb", 0) >= min_bb:
                    hand["video_id"] = video_id  # 출처 추가
                    big_pot_hands.append(hand)

        return big_pot_hands

    def get_tournament_stats(self, tournament_id: str) -> Dict:
        """
        토너먼트 전체 통계

        Returns:
            {
                "total_videos": 10,
                "total_hands": 250,
                "total_players": 1800,
                "total_actions": 3500,
                "days": [1, 2],
                "tables": [1, 2, 3, 4, 5]
            }
        """
        videos = self.search_videos(tournament_id=tournament_id)

        total_hands = sum(v["stats"]["total_hands"] for v in videos)
        total_players = sum(v["stats"]["total_players"] for v in videos)
        total_actions = sum(v["stats"]["total_actions"] for v in videos)

        days = sorted(set(v["day"] for v in videos))
        tables = sorted(set(v["table"] for v in videos))

        return {
            "tournament_id": tournament_id,
            "total_videos": len(videos),
            "total_hands": total_hands,
            "total_players": total_players,
            "total_actions": total_actions,
            "days": days,
            "tables": tables
        }


# ========================================================================
# 사용 예시
# ========================================================================

def example_usage():
    """뒤 프로젝트 사용 예시"""

    consumer = PokerDataConsumer()

    # 예시 1: 특정 비디오 조회
    print("=" * 70)
    print("  예시 1: 특정 비디오 조회")
    print("=" * 70)

    video_metadata = consumer.get_video_analysis("wsop_2025_day1_table1")
    if video_metadata:
        print(f"Tournament: {video_metadata['tournament_id']}")
        print(f"Day: {video_metadata['day']}, Table: {video_metadata['table']}")
        print(f"Total hands: {video_metadata['stats']['total_hands']}")
        print(f"GCS URIs:")
        for key, uri in video_metadata['gcs_uris'].items():
            print(f"  - {key}: {uri}")

    # 예시 2: 조건 검색
    print("\n" + "=" * 70)
    print("  예시 2: WSOP 2025 Day 1의 모든 테이블 검색")
    print("=" * 70)

    videos = consumer.search_videos(tournament_id="wsop_2025", day=1)
    print(f"Found {len(videos)} videos")

    for video in videos:
        print(f"  - Table {video['table']}: {video['stats']['total_hands']} hands")

    # 예시 3: JSONL 다운로드
    print("\n" + "=" * 70)
    print("  예시 3: Hands JSONL 다운로드")
    print("=" * 70)

    hands = consumer.download_hands("wsop_2025_day1_table1")
    print(f"Downloaded {len(hands)} hands")

    if hands:
        first_hand = hands[0]
        print(f"\nFirst hand:")
        print(f"  - Hand ID: {first_hand['hand_id']}")
        print(f"  - Pot: {first_hand.get('pot_size_bb', 'N/A')} bb")
        print(f"  - Winner: {first_hand.get('winner', 'N/A')}")

    # 예시 4: 큰 팟 검색
    print("\n" + "=" * 70)
    print("  예시 4: 100bb 이상 큰 팟 찾기")
    print("=" * 70)

    big_pots = consumer.find_big_pots(min_bb=100.0)
    print(f"Found {len(big_pots)} big pot hands")

    for hand in big_pots[:5]:  # 처음 5개만
        print(f"  - {hand['hand_id']}: {hand['pot_size_bb']} bb (Winner: {hand.get('winner', 'N/A')})")

    # 예시 5: 토너먼트 통계
    print("\n" + "=" * 70)
    print("  예시 5: 토너먼트 전체 통계")
    print("=" * 70)

    stats = consumer.get_tournament_stats("wsop_2025")
    print(f"Tournament: {stats['tournament_id']}")
    print(f"Total videos: {stats['total_videos']}")
    print(f"Total hands: {stats['total_hands']}")
    print(f"Days: {stats['days']}")
    print(f"Tables: {stats['tables']}")


if __name__ == "__main__":
    example_usage()
