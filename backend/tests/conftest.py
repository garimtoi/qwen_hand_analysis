"""
Pytest configuration and shared fixtures
"""

import pytest
from unittest.mock import MagicMock, Mock
from datetime import datetime
from typing import Dict, List

from backend.models.schemas import (
    Hand, Player, PlayerAction, StreetCards,
    Street, ActionType, WinMethod
)
from backend.api.schemas import JobStatus


@pytest.fixture
def mock_hand():
    """Mock Hand object for testing"""
    return Hand(
        hand_number=1,
        start_sec=20.0,
        end_sec=56.0,
        duration_sec=36.0,
        board_cards=["Ah", "Kd", "Qs", "Jc", "Th"],
        flop=StreetCards(
            timestamp_sec=25.0,
            cards=["Ah", "Kd", "Qs"]
        ),
        turn=StreetCards(
            timestamp_sec=35.0,
            cards=["Jc"]
        ),
        river=StreetCards(
            timestamp_sec=45.0,
            cards=["Th"]
        ),
        players=[
            Player(
                name="Green",
                seat_no=1,
                hole_cards=["As", "Ad"],
                actions=[
                    PlayerAction(
                        street=Street.PREFLOP,
                        action_type=ActionType.RAISE,
                        amount_bb=3.0,
                        timestamp_sec=22.0
                    )
                ],
                starting_stack_bb=150.0,
                ending_stack_bb=165.5,
                is_winner=True,
                final_hand="top set of Aces"
            ),
            Player(
                name="Blue",
                seat_no=2,
                hole_cards=None,  # Not shown
                actions=[
                    PlayerAction(
                        street=Street.PREFLOP,
                        action_type=ActionType.FOLD,
                        amount_bb=None,
                        timestamp_sec=23.0
                    )
                ],
                starting_stack_bb=120.0,
                ending_stack_bb=118.0,
                is_winner=False
            )
        ],
        pot_size_bb=5.5,
        winner="Green",
        win_method=WinMethod.SHOWDOWN,
        tags=["all-in", "showdown"],
        confidence=0.95,
        raw_text="Hand #1 analysis..."
    )


@pytest.fixture
def mock_hands(mock_hand):
    """Mock list of Hand objects"""
    hands = []
    for i in range(1, 4):
        hand = Hand(
            hand_number=i,
            start_sec=20.0 + (i - 1) * 40,
            end_sec=56.0 + (i - 1) * 40,
            duration_sec=36.0,
            board_cards=["Ah", "Kd", "Qs", "Jc", "Th"],
            players=[
                Player(
                    name=f"Player{i}",
                    seat_no=i,
                    hole_cards=["As", "Ad"],
                    is_winner=True
                )
            ],
            pot_size_bb=5.5 + i,
            winner=f"Player{i}",
            win_method=WinMethod.SHOWDOWN,
            confidence=0.9 + i * 0.01
        )
        hands.append(hand)
    return hands


@pytest.fixture
def mock_firestore_video_doc():
    """Mock Firestore video document"""
    return {
        "video_id": "video_test_001",
        "original_filename": "test_video.mp4",
        "upload_path": "/uploads/test_video.mp4",
        "tournament": {
            "id": "WSOP2024",
            "day": 7,
            "table_no": 3
        },
        "specs": {
            "duration_sec": 300.0,
            "file_size_bytes": 52428800,  # 50 MB
            "format": "mp4"
        },
        "processing": {
            "status": "ANALYZING",
            "progress": 50.0,
            "current_step": "Analyzing video...",
            "hands_count": 3
        },
        "created_at": datetime(2025, 11, 18, 10, 30, 0),
        "updated_at": datetime(2025, 11, 18, 10, 35, 0),
        "is_public": False
    }


@pytest.fixture
def mock_firestore_hand_doc():
    """Mock Firestore hand document"""
    return {
        "hand_id": "h_video_test_001_001",
        "video_id": "video_test_001",
        "hand_number": 1,
        "timeline": {
            "start_sec": 20.0,
            "end_sec": 56.0,
            "duration_sec": 36.0,
            "key_moments": {
                "flop_sec": 25.0,
                "turn_sec": 35.0,
                "river_sec": 45.0
            }
        },
        "board": {
            "full_board": ["Ah", "Kd", "Qs", "Jc", "Th"],
            "flop": ["Ah", "Kd", "Qs"],
            "turn": ["Jc"],
            "river": ["Th"]
        },
        "players": [
            {
                "name": "Green",
                "seat_number": 1,
                "hole_cards": ["As", "Ad"],
                "hand_shown": True,
                "is_winner": True,
                "final_hand": "top set of Aces"
            }
        ],
        "pot": {
            "total": {
                "bb": 5.5,
                "display": "550 (5.5 bb)"
            }
        },
        "result": {
            "winner": "Green",
            "win_method": "showdown"
        },
        "ai_analysis": {
            "confidence": 0.95,
            "tags": ["all-in", "showdown"]
        },
        "created_at": datetime(2025, 11, 18, 10, 35, 0),
        "has_showdown": True,
        "is_all_in": True
    }


@pytest.fixture
def mock_job_dict():
    """Mock job dictionary (in-memory format)"""
    return {
        "job_id": "job_test_001",
        "video_id": "video_test_001",
        "video_path": "/uploads/test_video.mp4",
        "status": "analyzing",
        "progress": 50.0,
        "current_step": "Analyzing video...",
        "hands_detected": 3,
        "error": None,
        "started_at": "2025-11-18T10:30:00Z",
        "completed_at": None
    }


@pytest.fixture
def sample_video_metadata():
    """Sample video metadata for testing"""
    return {
        "video_id": "video_test_001",
        "filename": "test_video.mp4",
        "file_path": "/uploads/test_video.mp4",
        "file_size": 52428800,
        "duration_sec": 300.0,
        "tournament_id": "WSOP2024",
        "day": 7,
        "table_no": 3
    }
