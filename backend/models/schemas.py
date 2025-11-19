"""
Pydantic schemas for poker hand metadata

v2.0: bb 표기법 통일 ({chips} ({bb} bb) 형식)
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, computed_field
from enum import Enum


class Street(str, Enum):
    """포커 라운드 구분"""
    PREFLOP = "PREFLOP"
    FLOP = "FLOP"
    TURN = "TURN"
    RIVER = "RIVER"


class ActionType(str, Enum):
    """플레이어 액션 타입"""
    FOLD = "FOLD"
    CHECK = "CHECK"
    CALL = "CALL"
    BET = "BET"
    RAISE = "RAISE"
    ALL_IN = "ALL-IN"


class WinMethod(str, Enum):
    """승리 방식"""
    SHOWDOWN = "showdown"
    FOLD = "fold"
    SPLIT = "split"


class PlayerAction(BaseModel):
    """플레이어 액션"""
    street: Street
    action_type: ActionType
    amount_bb: Optional[float] = None
    timestamp_sec: float
    description: Optional[str] = None

    @computed_field
    @property
    def amount_display(self) -> Optional[str]:
        """칩 표기법 통일: 1500 (15 bb)"""
        if self.amount_bb is None:
            return None
        # 기본 BB = 100으로 가정 (amount_chips = amount_bb * 100)
        amount_chips = int(self.amount_bb * 100)
        return f"{amount_chips} ({self.amount_bb:.1f} bb)"


class Player(BaseModel):
    """핸드 내 플레이어 정보"""
    name: str
    seat_no: Optional[int] = None
    hole_cards: Optional[List[str]] = None  # ["As", "Kh"]
    actions: List[PlayerAction] = []
    starting_stack_bb: Optional[float] = None
    ending_stack_bb: Optional[float] = None
    is_winner: bool = False
    final_hand: Optional[str] = None  # "top set of Aces"

    @computed_field
    @property
    def starting_stack_display(self) -> Optional[str]:
        """시작 스택 표기: 15000 (150 bb)"""
        if self.starting_stack_bb is None:
            return None
        chips = int(self.starting_stack_bb * 100)
        return f"{chips} ({self.starting_stack_bb:.1f} bb)"

    @computed_field
    @property
    def ending_stack_display(self) -> Optional[str]:
        """종료 스택 표기: 17000 (170 bb)"""
        if self.ending_stack_bb is None:
            return None
        chips = int(self.ending_stack_bb * 100)
        return f"{chips} ({self.ending_stack_bb:.1f} bb)"


class StreetCards(BaseModel):
    """스트리트별 카드 정보"""
    timestamp_sec: float
    cards: List[str]


class Hand(BaseModel):
    """포커 핸드 메타데이터"""
    hand_number: int
    start_sec: float
    end_sec: float
    duration_sec: Optional[float] = None

    # 보드 카드
    board_cards: List[str] = []
    flop: Optional[StreetCards] = None
    turn: Optional[StreetCards] = None
    river: Optional[StreetCards] = None

    # 플레이어
    players: List[Player] = []

    # 팟 정보
    pot_size_bb: Optional[float] = None

    # 승자
    winner: Optional[str] = None
    win_method: Optional[WinMethod] = None

    # 태그 및 신뢰도
    tags: List[str] = []
    confidence: float = 0.0

    # 원본 데이터
    raw_text: Optional[str] = None

    @computed_field
    @property
    def pot_size_display(self) -> Optional[str]:
        """팟 크기 표기: 4500 (45 bb)"""
        if self.pot_size_bb is None:
            return None
        chips = int(self.pot_size_bb * 100)
        return f"{chips} ({self.pot_size_bb:.1f} bb)"


class VideoAnalysis(BaseModel):
    """전체 영상 분석 결과"""
    video_id: str
    hands: List[Hand]
    total_hands: int
    duration_sec: Optional[float] = None
    confidence_avg: Optional[float] = None


# JSONL 출력용 플랫 스키마

class HandFlat(BaseModel):
    """hands.jsonl용 플랫 스키마"""
    hand_id: str
    hand_number: int
    video_id: str
    start_sec: float
    end_sec: float
    duration_sec: float
    board_cards: List[str]
    flop_timestamp: Optional[float] = None
    turn_timestamp: Optional[float] = None
    river_timestamp: Optional[float] = None
    pot_size_bb: Optional[float] = None
    players_count: int
    winner: Optional[str] = None
    win_method: Optional[str] = None
    tags: List[str]
    confidence: float

    @computed_field
    @property
    def pot_size_display(self) -> Optional[str]:
        """팟 크기 표기: 4500 (45 bb)"""
        if self.pot_size_bb is None:
            return None
        chips = int(self.pot_size_bb * 100)
        return f"{chips} ({self.pot_size_bb:.1f} bb)"


class HandPlayerFlat(BaseModel):
    """hand_players.jsonl용 플랫 스키마"""
    hand_id: str
    player_name: str
    seat_no: Optional[int] = None
    hole_cards: Optional[List[str]] = None
    hole_cards_visible: bool
    starting_stack_bb: Optional[float] = None
    ending_stack_bb: Optional[float] = None
    stack_change_bb: Optional[float] = None
    is_winner: bool
    final_hand: Optional[str] = None

    @computed_field
    @property
    def starting_stack_display(self) -> Optional[str]:
        """시작 스택 표기: 15000 (150 bb)"""
        if self.starting_stack_bb is None:
            return None
        chips = int(self.starting_stack_bb * 100)
        return f"{chips} ({self.starting_stack_bb:.1f} bb)"

    @computed_field
    @property
    def ending_stack_display(self) -> Optional[str]:
        """종료 스택 표기: 17000 (170 bb)"""
        if self.ending_stack_bb is None:
            return None
        chips = int(self.ending_stack_bb * 100)
        return f"{chips} ({self.ending_stack_bb:.1f} bb)"

    @computed_field
    @property
    def stack_change_display(self) -> Optional[str]:
        """스택 변화 표기: +2000 (+20 bb) 또는 -1000 (-10 bb)"""
        if self.stack_change_bb is None:
            return None
        chips = int(self.stack_change_bb * 100)
        sign = "+" if chips >= 0 else ""
        return f"{sign}{chips} ({sign}{self.stack_change_bb:.1f} bb)"


class ActionFlat(BaseModel):
    """actions.jsonl용 플랫 스키마"""
    hand_id: str
    action_index: int
    player_name: str
    street: str
    action_type: str
    amount_bb: Optional[float] = None
    timestamp_sec: float
    description: Optional[str] = None

    @computed_field
    @property
    def amount_display(self) -> Optional[str]:
        """액션 금액 표기: 1500 (15 bb)"""
        if self.amount_bb is None:
            return None
        chips = int(self.amount_bb * 100)
        return f"{chips} ({self.amount_bb:.1f} bb)"
