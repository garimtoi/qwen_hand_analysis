"""
Firestore 직접 저장 서비스

GCS 영상 → Gemini 분석 → Firestore 직접 저장
로컬 JSONL 저장 없이 바로 Firestore에 저장합니다.
"""

import os
from typing import List, Dict, Any, Optional
from datetime import datetime
from google.cloud import firestore
from google.cloud.firestore_v1.base_query import FieldFilter

from backend.models.schemas import Hand, Player, PlayerAction


class FirestoreWriter:
    """Firestore 저장 서비스"""

    def __init__(self, project_id: Optional[str] = None):
        """
        Args:
            project_id: GCP 프로젝트 ID (None이면 환경변수에서 읽음)
        """
        self.project_id = project_id or os.getenv("GCP_PROJECT_ID")
        if not self.project_id:
            raise ValueError("GCP_PROJECT_ID not set")

        self.db = firestore.Client(project=self.project_id)
        print(f"[OK] Firestore initialized (project: {self.project_id})")

    def save_video_metadata(
        self,
        video_id: str,
        tournament_id: str,
        day: int,
        table: int,
        gcs_uri: str,
        blind_structure: Dict[str, int],
        video_info: Dict[str, Any],
        analysis_info: Dict[str, Any],
        stats: Dict[str, int]
    ) -> None:
        """
        영상 메타데이터 저장

        Args:
            video_id: 영상 ID
            tournament_id: 토너먼트 ID
            day: Day 번호
            table: 테이블 번호
            gcs_uri: GCS URI
            blind_structure: 블라인드 구조 (small_blind, big_blind, ante)
            video_info: 영상 정보 (duration_sec, resolution, fps)
            analysis_info: 분석 정보 (gemini_model, analyzed_at, hands_detected)
            stats: 통계 (total_hands, total_players, total_actions)
        """
        doc_ref = self.db.collection('videos').document(video_id)

        data = {
            'video_id': video_id,
            'tournament_id': tournament_id,
            'day': day,
            'table': table,
            'gcs_uri': gcs_uri,
            'blind_structure': blind_structure,
            'video_info': video_info,
            'analysis_info': analysis_info,
            'stats': stats,
            'created_at': firestore.SERVER_TIMESTAMP,
            'updated_at': firestore.SERVER_TIMESTAMP
        }

        doc_ref.set(data)
        print(f"[OK] Video metadata saved: videos/{video_id}")

    def save_hand_dict(
        self,
        hand_dict: Dict[str, Any],
        video_id: str,
        big_blind: int,
        summary: Optional[str] = None,
        embedding: Optional[List[float]] = None
    ) -> None:
        """
        핸드 딕셔너리를 Firestore에 직접 저장

        Args:
            hand_dict: 핸드 딕셔너리 (Gemini 응답에서 파싱된 데이터)
            video_id: 영상 ID
            big_blind: Big blind 값
            summary: 핸드 요약 (Vector Search용)
            embedding: 임베딩 벡터 (768-dim)
        """
        hand_id = hand_dict.get('hand_id')
        if not hand_id:
            raise ValueError("hand_id is required in hand_dict")

        doc_ref = self.db.collection('hands').document(hand_id)

        # BB → Chips 변환
        pot_bb = hand_dict.get('pot_bb') or hand_dict.get('pot_size_bb')
        pot_chips = int(pot_bb * big_blind) if pot_bb is not None else None

        # Firestore에 저장할 데이터 준비
        hand_data = {
            'hand_id': hand_id,
            'video_id': video_id,
            'tournament_id': video_id.split('_')[0],
            'hand_number': hand_dict.get('hand_number'),
            'start_sec': hand_dict.get('start_sec'),
            'end_sec': hand_dict.get('end_sec'),
            'duration_sec': hand_dict.get('duration_sec') or (hand_dict.get('end_sec', 0) - hand_dict.get('start_sec', 0)),
            'board_cards': hand_dict.get('board_cards', []),
            'pot_bb': pot_bb,
            'pot_chips': pot_chips,
            'winner': hand_dict.get('winner'),
            'win_method': hand_dict.get('win_method'),
            'players_count': hand_dict.get('players_count') or len(hand_dict.get('players', [])),
            'confidence': hand_dict.get('confidence', 1.0),
            'validation_errors_count': hand_dict.get('validation_errors_count', 0),
            'validation_warnings_count': hand_dict.get('validation_warnings_count', 0),
            'auto_fixes_count': hand_dict.get('auto_fixes_count', 0),
            'validation_issues': hand_dict.get('validation_issues', []),
            'tags': hand_dict.get('tags', []),
            'summary': summary,
            'embedding': embedding,
            'created_at': firestore.SERVER_TIMESTAMP,
            'updated_at': firestore.SERVER_TIMESTAMP
        }

        # None 값 제거
        hand_data = {k: v for k, v in hand_data.items() if v is not None}

        # 핸드 저장
        doc_ref.set(hand_data)

        # 플레이어 서브컬렉션 저장
        players = hand_dict.get('players', [])
        if players:
            players_ref = doc_ref.collection('players')
            for i, player in enumerate(players):
                player_id = f"{hand_id}_p{i}"
                player_data = {
                    'player_id': player_id,
                    'player_name': player.get('player_name'),
                    'position': player.get('position'),
                    'seat': player.get('seat'),
                    'stack_before': player.get('stack_before'),
                    'stack_after': player.get('stack_after'),
                    'hole_cards': player.get('hole_cards', []),
                    'is_winner': player.get('is_winner', False)
                }
                player_data = {k: v for k, v in player_data.items() if v is not None}
                players_ref.document(player_id).set(player_data)

        # 액션 서브컬렉션 저장
        players_with_actions = [p for p in players if p.get('actions')]
        for player in players_with_actions:
            actions = player.get('actions', [])
            for j, action in enumerate(actions):
                action_id = f"{hand_id}_a{j}"
                action_data = {
                    'action_id': action_id,
                    'player_name': player.get('player_name'),
                    'street': action.get('street'),
                    'action_type': action.get('action_type'),
                    'amount': action.get('amount'),
                    'timestamp_sec': action.get('timestamp_sec')
                }
                action_data = {k: v for k, v in action_data.items() if v is not None}
                doc_ref.collection('actions').document(action_id).set(action_data)

    def save_hand(
        self,
        hand: Hand,
        hand_id: str,
        video_id: str,
        big_blind: int,
        summary: Optional[str] = None,
        embedding: Optional[List[float]] = None
    ) -> None:
        """
        핸드 데이터 저장 (players, actions 포함)

        Args:
            hand: Hand 객체
            hand_id: 핸드 ID (예: video_001_h001)
            video_id: 영상 ID (예: wsop_day1_table1)
            big_blind: Big blind 값 (BB → Chips 변환용)
            summary: 핸드 요약 (Vector Search용)
            embedding: 임베딩 벡터 (768-dim)
        """
        doc_ref = self.db.collection('hands').document(hand_id)

        # BB → Chips 변환
        pot_size_chips = None
        if hand.pot_size_bb is not None:
            pot_size_chips = int(hand.pot_size_bb * big_blind)

        # 핸드 데이터
        hand_data = {
            # 기본 식별자
            'hand_id': hand_id,
            'video_id': video_id,
            'tournament_id': video_id.split('_')[0],  # Extract from video_id
            'hand_number': hand.hand_number,

            # 타임스탬프
            'start_sec': hand.start_sec,
            'end_sec': hand.end_sec,
            'duration_sec': hand.end_sec - hand.start_sec if hand.end_sec and hand.start_sec else None,

            # 보드 카드
            'board_cards': hand.board_cards or [],
            'timestamps': {
                'flop': hand.flop_timestamp,
                'turn': hand.turn_timestamp,
                'river': hand.river_timestamp
            },

            # 팟 정보
            'pot_size_bb': hand.pot_size_bb,
            'pot_size_chips': pot_size_chips,

            # 결과
            'winner': hand.winner,
            'win_method': hand.win_method,

            # 플레이어
            'players_count': hand.players_count or 0,

            # AI 신뢰도
            'confidence': hand.confidence or 0.0,

            # Vector Search (optional)
            'summary': summary,
            'embedding': embedding,

            # 메타데이터
            'tags': hand.tags or [],
            'created_at': firestore.SERVER_TIMESTAMP,
            'updated_at': firestore.SERVER_TIMESTAMP
        }

        # None 값 제거
        hand_data = {k: v for k, v in hand_data.items() if v is not None}

        # 핸드 저장
        doc_ref.set(hand_data)
        print(f"[OK] Hand saved: hands/{hand.hand_id}")

        # 플레이어 저장 (서브컬렉션)
        if hasattr(hand, 'players') and hand.players:
            self._save_players(hand.hand_id, hand.players, big_blind)

        # 액션 저장 (서브컬렉션)
        if hasattr(hand, 'actions') and hand.actions:
            self._save_actions(hand.hand_id, hand.actions, big_blind)

    def _save_players(
        self,
        hand_id: str,
        players: List[Player],
        big_blind: int
    ) -> None:
        """
        플레이어 서브컬렉션 저장

        Args:
            hand_id: 핸드 ID
            players: Player 리스트
            big_blind: Big blind 값
        """
        players_ref = self.db.collection('hands').document(hand_id).collection('players')

        for player in players:
            # 플레이어 데이터
            player_data = {
                'player_name': player.player_name,
                'seat_no': player.seat_no,
                'hole_cards': player.hole_cards or [],
                'hole_cards_visible': player.hole_cards_visible or False,
                'starting_stack_bb': player.starting_stack_bb,
                'ending_stack_bb': player.ending_stack_bb,
                'stack_change_bb': player.stack_change_bb,
                'is_winner': player.is_winner or False,
                'final_hand': player.final_hand
            }

            # Computed 필드 (표시용)
            if player.starting_stack_bb is not None:
                player_data['starting_stack_display'] = f"{int(player.starting_stack_bb * big_blind)} ({player.starting_stack_bb:.1f} bb)"
            if player.ending_stack_bb is not None:
                player_data['ending_stack_display'] = f"{int(player.ending_stack_bb * big_blind)} ({player.ending_stack_bb:.1f} bb)"

            # None 값 제거
            player_data = {k: v for k, v in player_data.items() if v is not None}

            # 자동 생성 ID 사용
            players_ref.add(player_data)

        print(f"      [OK] {len(players)} players saved")

    def _save_actions(
        self,
        hand_id: str,
        actions: List[PlayerAction],
        big_blind: int
    ) -> None:
        """
        액션 서브컬렉션 저장

        Args:
            hand_id: 핸드 ID
            actions: PlayerAction 리스트
            big_blind: Big blind 값
        """
        actions_ref = self.db.collection('hands').document(hand_id).collection('actions')

        for action in actions:
            # 액션 데이터
            action_data = {
                'action_index': action.action_index,
                'player_name': action.player_name,
                'street': action.street,
                'action_type': action.action_type,
                'amount_bb': action.amount_bb or 0.0,
                'timestamp_sec': action.timestamp_sec
            }

            # Computed 필드 (표시용)
            if action.amount_bb is not None:
                action_data['amount_display'] = f"{int(action.amount_bb * big_blind)} ({action.amount_bb:.1f} bb)"

            # None 값 제거
            action_data = {k: v for k, v in action_data.items() if v is not None}

            # 자동 생성 ID 사용
            actions_ref.add(action_data)

        print(f"      [OK] {len(actions)} actions saved")

    def save_tournament(
        self,
        tournament_id: str,
        name: str,
        year: int,
        venue: str = "",
        blind_schedule: Optional[List[Dict]] = None
    ) -> None:
        """
        토너먼트 메타데이터 저장

        Args:
            tournament_id: 토너먼트 ID
            name: 토너먼트 이름
            year: 연도
            venue: 장소
            blind_schedule: 블라인드 스케줄
        """
        doc_ref = self.db.collection('tournaments').document(tournament_id)

        data = {
            'tournament_id': tournament_id,
            'name': name,
            'year': year,
            'venue': venue,
            'blind_schedule': blind_schedule or [],
            'created_at': firestore.SERVER_TIMESTAMP,
            'updated_at': firestore.SERVER_TIMESTAMP
        }

        doc_ref.set(data)
        print(f"[OK] Tournament saved: tournaments/{tournament_id}")

    def update_video_stats(
        self,
        video_id: str,
        hands: List[Hand]
    ) -> None:
        """
        영상 통계 업데이트

        Args:
            video_id: 영상 ID
            hands: 분석된 Hand 리스트
        """
        doc_ref = self.db.collection('videos').document(video_id)

        # 통계 계산
        total_hands = len(hands)
        total_players = sum(hand.players_count or 0 for hand in hands)
        total_actions = sum(len(hand.actions) if hasattr(hand, 'actions') and hand.actions else 0 for hand in hands)

        pot_sizes = [hand.pot_size_bb for hand in hands if hand.pot_size_bb is not None]
        avg_pot_size_bb = sum(pot_sizes) / len(pot_sizes) if pot_sizes else 0.0

        durations = [
            (hand.end_sec - hand.start_sec)
            for hand in hands
            if hand.end_sec and hand.start_sec
        ]
        avg_hand_duration_sec = sum(durations) / len(durations) if durations else 0.0

        stats = {
            'total_hands': total_hands,
            'total_players': total_players,
            'total_actions': total_actions,
            'avg_pot_size_bb': round(avg_pot_size_bb, 2),
            'avg_hand_duration_sec': round(avg_hand_duration_sec, 1)
        }

        doc_ref.update({
            'stats': stats,
            'updated_at': firestore.SERVER_TIMESTAMP
        })

        print(f"[OK] Video stats updated: {stats}")

    def get_hand(self, hand_id: str) -> Optional[Dict]:
        """
        핸드 조회

        Args:
            hand_id: 핸드 ID

        Returns:
            핸드 데이터 (없으면 None)
        """
        doc_ref = self.db.collection('hands').document(hand_id)
        doc = doc_ref.get()

        if doc.exists:
            return doc.to_dict()
        return None

    def get_hands_by_video(self, video_id: str) -> List[Dict]:
        """
        특정 영상의 모든 핸드 조회

        Args:
            video_id: 영상 ID

        Returns:
            핸드 리스트
        """
        hands_ref = self.db.collection('hands')
        query = hands_ref.where(filter=FieldFilter('video_id', '==', video_id)).order_by('hand_number')

        docs = query.stream()
        return [doc.to_dict() for doc in docs]

    def delete_video_data(self, video_id: str) -> None:
        """
        영상 데이터 전체 삭제 (테스트용)

        Args:
            video_id: 영상 ID
        """
        # 핸드 삭제
        hands_ref = self.db.collection('hands')
        query = hands_ref.where(filter=FieldFilter('video_id', '==', video_id))
        docs = query.stream()

        for doc in docs:
            # 서브컬렉션 삭제 (players, actions)
            self._delete_subcollections(doc.reference)
            # 핸드 삭제
            doc.reference.delete()

        # 영상 메타데이터 삭제
        self.db.collection('videos').document(video_id).delete()

        print(f"[OK] Video data deleted: {video_id}")

    def _delete_subcollections(self, doc_ref) -> None:
        """서브컬렉션 삭제"""
        for collection_name in ['players', 'actions']:
            subcoll_ref = doc_ref.collection(collection_name)
            docs = subcoll_ref.stream()
            for subdoc in docs:
                subdoc.reference.delete()


# 사용 예시
if __name__ == "__main__":
    """
    테스트 예시:

    python -m backend.storage.firestore_writer
    """
    from backend.models.schemas import Hand, Player, PlayerAction

    writer = FirestoreWriter()

    # 테스트 데이터
    hand = Hand(
        hand_id="test_hand_001",
        hand_number=1,
        video_id="test_video",
        start_sec=10.0,
        end_sec=50.0,
        board_cards=["As", "Kh", "Qd"],
        pot_size_bb=25.5,
        winner="TestPlayer",
        players_count=9,
        confidence=0.85
    )

    # 핸드 저장
    writer.save_hand(hand, big_blind=100)

    # 조회
    result = writer.get_hand("test_hand_001")
    print(f"\nRetrieved: {result}")

    # 삭제 (테스트 후 정리)
    writer.delete_video_data("test_video")
