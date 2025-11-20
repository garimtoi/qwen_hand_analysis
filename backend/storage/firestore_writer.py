"""
Firestore PHH (Poker Hand History) 표준 저장 서비스

⭐ v3.0-phh (PokerKit PHH Standard)
PHH Standard: https://github.com/uoftcprg/phh-std
Implementation: PokerKit library (https://github.com/uoftcprg/pokerkit)

Schema Migration:
- v2.0 (legacy): hands collection with subcollections → DEPRECATED
- v3.0-phh (current): hands_phh collection with flat structure → ACTIVE

Breaking Changes from v2.0:
- Collection name: hands → hands_phh
- Structure: Hierarchical (subcollections) → Flat (single document)
- Actions: Dict array → PHH notation strings
- Field names: pot_bb, pot_chips (unchanged)
"""

import os
from typing import List, Dict, Any, Optional
from datetime import datetime
from google.cloud import firestore
from google.cloud.firestore_v1.base_query import FieldFilter

# Note: Pydantic models (Hand, Player, PlayerAction) are no longer used
# PHH format uses dict-based approach for flexibility


class FirestoreWriter:
    """
    PokerKit PHH (Poker Hand History) 표준 호환 Firestore 저장 서비스

    PHH Standard Compliance:
    - State Construction: variant, antes, blinds_or_straddles, starting_stacks
    - Progression: actions (PHH notation)
    - Miscellaneous: players, finishing_stacks

    Custom Fields (prefix with _):
    - _video_id, _start_sec, _end_sec, _duration_sec
    - _confidence, _validation_errors_count
    - _board_cards, _winner, _win_method
    """

    def __init__(self, project_id: Optional[str] = None):
        """
        Args:
            project_id: GCP 프로젝트 ID (None이면 환경변수에서 읽음)
        """
        self.project_id = project_id or os.getenv("GCP_PROJECT_ID")
        if not self.project_id:
            raise ValueError("GCP_PROJECT_ID not set")

        self.db = firestore.Client(project=self.project_id)
        print(f"[OK] Firestore initialized (project: {self.project_id}) - PHH v3.0")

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
        영상 메타데이터 저장 (PHH extended)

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
            '_schema_version': 'v3.0-phh',
            'created_at': firestore.SERVER_TIMESTAMP,
            'updated_at': firestore.SERVER_TIMESTAMP
        }

        doc_ref.set(data)
        print(f"[OK] Video metadata saved: videos/{video_id} (PHH v3.0)")

    def save_hand_phh(
        self,
        hand_dict: Dict[str, Any],
        video_id: str,
        blind_structure: Dict[str, int]
    ) -> str:
        """
        PHH (Poker Hand History) 표준 포맷으로 핸드 저장

        PHH Format Fields:
        - State Construction: variant, antes, blinds_or_straddles, starting_stacks
        - Progression: actions (PHH notation)
        - Miscellaneous: players, finishing_stacks

        Args:
            hand_dict: 핸드 딕셔너리 (Gemini 응답 또는 파싱된 데이터)
            video_id: 영상 ID
            blind_structure: {'small_blind': 50, 'big_blind': 100, 'ante': 0}

        Returns:
            hand_id: 저장된 핸드 ID
        """
        hand_id = hand_dict.get('hand_id')
        if not hand_id:
            raise ValueError("hand_id is required in hand_dict")

        # Players 추출
        players = hand_dict.get('players', [])
        players_count = len(players)

        if players_count == 0:
            raise ValueError("No players found in hand_dict")

        # PHH Standard Fields
        phh_data = {
            # Hand identification
            'hand_id': hand_id,
            'hand': hand_dict.get('hand_number'),

            # State Construction (PHH 표준)
            'variant': 'NT',  # No-limit Texas Hold'em
            'antes': [blind_structure.get('ante', 0)] * players_count,
            'blinds_or_straddles': [
                blind_structure['small_blind'],
                blind_structure['big_blind']
            ] + [0] * (players_count - 2),
            'starting_stacks': [p.get('stack_before', 0) for p in players],

            # Progression (PHH notation)
            'actions': self._convert_to_phh_actions(hand_dict),

            # Miscellaneous (PHH 표준)
            'players': [p.get('player_name') for p in players],
            'finishing_stacks': [p.get('stack_after', 0) for p in players],

            # Optional PHH fields
            'seats': [p.get('seat') for p in players if p.get('seat') is not None],

            # Custom fields (prefix with _)
            '_video_id': video_id,
            '_start_sec': hand_dict.get('start_sec'),
            '_end_sec': hand_dict.get('end_sec'),
            '_duration_sec': hand_dict.get('duration_sec'),
            '_board_cards': hand_dict.get('board_cards', []),
            '_winner': hand_dict.get('winner'),
            '_win_method': hand_dict.get('win_method'),
            '_confidence': hand_dict.get('confidence', 1.0),
            '_validation_errors_count': hand_dict.get('validation_errors_count', 0),
            '_validation_warnings_count': hand_dict.get('validation_warnings_count', 0),
            '_tags': hand_dict.get('tags', []),
            '_schema_version': 'v3.0-phh',
            '_created_at': firestore.SERVER_TIMESTAMP,
            '_updated_at': firestore.SERVER_TIMESTAMP
        }

        # Remove None values
        phh_data = {k: v for k, v in phh_data.items() if v is not None}

        # Save to Firestore (hands_phh collection)
        doc_ref = self.db.collection('hands_phh').document(hand_id)
        doc_ref.set(phh_data)

        print(f"[OK] PHH hand saved: hands_phh/{hand_id}")
        return hand_id

    # Alias for backward compatibility
    def save_hand_dict(
        self,
        hand_dict: Dict[str, Any],
        video_id: str,
        big_blind: int,
        summary: Optional[str] = None,
        embedding: Optional[List[float]] = None
    ) -> str:
        """
        Backward compatibility wrapper for save_hand_phh

        Args:
            hand_dict: 핸드 딕셔너리
            video_id: 영상 ID
            big_blind: Big blind 값 (blind_structure 추출용)
            summary: 핸드 요약 (deprecated in PHH)
            embedding: 임베딩 벡터 (deprecated in PHH)

        Returns:
            hand_id: 저장된 핸드 ID
        """
        # Extract blind structure from video metadata
        video_ref = self.db.collection('videos').document(video_id)
        video_doc = video_ref.get()

        if video_doc.exists:
            blind_structure = video_doc.to_dict().get('blind_structure', {
                'small_blind': big_blind // 2,
                'big_blind': big_blind,
                'ante': 0
            })
        else:
            # Fallback: estimate from big_blind
            blind_structure = {
                'small_blind': big_blind // 2,
                'big_blind': big_blind,
                'ante': 0
            }

        # Call PHH save method
        return self.save_hand_phh(hand_dict, video_id, blind_structure)

    def _convert_to_phh_actions(self, hand_dict: Dict[str, Any]) -> List[str]:
        """
        딕셔너리 액션을 PHH notation으로 변환

        PHH Action Notation:
        - d dh p1 AsKh: Deal hole cards to player 1 (As=ace of spades, Kh=king of hearts)
        - p1 cbr 300: Player 1 check/bet/raise 300
        - p2 cc: Player 2 call/check
        - p1 f: Player 1 fold
        - d db AcKd2h: Deal board cards (flop/turn/river)

        Args:
            hand_dict: 핸드 딕셔너리

        Returns:
            PHH notation 액션 리스트
        """
        actions = []
        players = hand_dict.get('players', [])

        # 1. Deal hole cards (preflop)
        for i, player in enumerate(players):
            hole_cards = player.get('hole_cards')
            if hole_cards and len(hole_cards) >= 2:
                # Convert ['As', 'Kh'] to 'AsKh'
                cards_str = ''.join(hole_cards[:2])
                actions.append(f"d dh p{i+1} {cards_str}")

        # 2. Player actions (sorted by timestamp)
        all_actions = []
        for player in players:
            player_actions = player.get('actions', [])
            for action in player_actions:
                all_actions.append({
                    'player_name': player.get('player_name'),
                    'timestamp': action.get('timestamp_sec', 0),
                    'street': action.get('street'),
                    'action_type': action.get('action_type'),
                    'amount': action.get('amount')
                })

        # Sort by timestamp
        all_actions.sort(key=lambda x: x['timestamp'])

        current_street = None
        for action in all_actions:
            # Deal board cards on street change
            if action['street'] != current_street:
                current_street = action['street']
                board_cards = self._get_board_cards_for_street(hand_dict, current_street)
                if board_cards:
                    cards_str = ''.join(board_cards)
                    actions.append(f"d db {cards_str}")

            # Convert action to PHH notation
            player_idx = next((i for i, p in enumerate(players)
                             if p.get('player_name') == action['player_name']), 0)
            notation = self._action_to_phh_notation(player_idx + 1, action)
            if notation:
                actions.append(notation)

        return actions

    def _get_board_cards_for_street(self, hand_dict: Dict[str, Any], street: str) -> List[str]:
        """
        특정 street의 보드 카드 추출

        Args:
            hand_dict: 핸드 딕셔너리
            street: 'FLOP', 'TURN', 'RIVER'

        Returns:
            보드 카드 리스트 (예: ['Ac', 'Kd', '2h'])
        """
        board_cards = hand_dict.get('board_cards', [])

        if street == 'FLOP' and len(board_cards) >= 3:
            return board_cards[:3]
        elif street == 'TURN' and len(board_cards) >= 4:
            return board_cards[3:4]
        elif street == 'RIVER' and len(board_cards) >= 5:
            return board_cards[4:5]

        return []

    def _action_to_phh_notation(self, player_num: int, action: Dict[str, Any]) -> Optional[str]:
        """
        액션 딕셔너리를 PHH notation으로 변환

        PHH Notation:
        - cbr: check/bet/raise (amount optional)
        - cc: call/check
        - f: fold

        Args:
            player_num: 플레이어 번호 (1-based)
            action: 액션 딕셔너리

        Returns:
            PHH notation 문자열 (예: 'p1 cbr 300')
        """
        action_type = action.get('action_type', '').upper()
        amount = action.get('amount')

        # Action type 매핑
        if action_type in ['BET', 'RAISE', 'ALL_IN']:
            if amount:
                return f"p{player_num} cbr {int(amount)}"
            else:
                return f"p{player_num} cbr"
        elif action_type in ['CALL', 'CHECK']:
            return f"p{player_num} cc"
        elif action_type == 'FOLD':
            return f"p{player_num} f"

        return None

    def get_hand_phh(self, hand_id: str) -> Optional[Dict[str, Any]]:
        """
        PHH 포맷 핸드 조회

        Args:
            hand_id: 핸드 ID

        Returns:
            PHH 포맷 핸드 데이터 (없으면 None)
        """
        doc_ref = self.db.collection('hands_phh').document(hand_id)
        doc = doc_ref.get()

        if doc.exists:
            return doc.to_dict()
        return None

    def query_hands_by_video(self, video_id: str) -> List[Dict[str, Any]]:
        """
        영상 ID로 핸드 목록 조회 (PHH format)

        Args:
            video_id: 영상 ID

        Returns:
            PHH 포맷 핸드 리스트
        """
        hands_ref = self.db.collection('hands_phh')
        query = hands_ref.where(filter=FieldFilter('_video_id', '==', video_id))

        hands = []
        for doc in query.stream():
            hand_data = doc.to_dict()
            hands.append(hand_data)

        # Sort by hand number
        hands.sort(key=lambda x: x.get('hand', 0))

        return hands

    def delete_hand(self, hand_id: str) -> None:
        """
        핸드 삭제

        Args:
            hand_id: 핸드 ID
        """
        doc_ref = self.db.collection('hands_phh').document(hand_id)
        doc_ref.delete()
        print(f"[OK] Hand deleted: hands_phh/{hand_id}")

    def delete_video_and_hands(self, video_id: str) -> int:
        """
        영상 및 관련 핸드 모두 삭제

        Args:
            video_id: 영상 ID

        Returns:
            삭제된 핸드 개수
        """
        # Delete hands
        hands = self.query_hands_by_video(video_id)
        for hand in hands:
            self.delete_hand(hand['hand_id'])

        # Delete video metadata
        video_ref = self.db.collection('videos').document(video_id)
        video_ref.delete()

        print(f"[OK] Video and {len(hands)} hands deleted: {video_id}")
        return len(hands)


# Backward compatibility alias
FirestoreWriterPHH = FirestoreWriter
