"""Hand model"""
from sqlalchemy import Column, String, Float, Boolean, Integer, DateTime, ForeignKey, Index, Text
from sqlalchemy.dialects.postgresql import JSONB, ARRAY
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class Hand(Base):
    """Hand history model"""
    __tablename__ = "hands"

    id = Column(String(200), primary_key=True)
    video_id = Column(String(200), ForeignKey("videos.id", ondelete="CASCADE"), nullable=False, index=True)

    # Hand identification
    hand_number = Column(Integer, nullable=False)
    start_sec = Column(Float, nullable=False)
    end_sec = Column(Float, nullable=False)

    # Hand result
    winner = Column(String(100), nullable=True, index=True)
    pot_size_bb = Column(Float, nullable=True)

    # Hand classification
    is_all_in = Column(Boolean, default=False, index=True)
    is_showdown = Column(Boolean, default=False, index=True)
    is_highlight = Column(Boolean, default=False, index=True)
    highlight_score = Column(Float, default=0.0, index=True)

    # Advanced search fields
    hand_type = Column(String(50), nullable=True, index=True)
    # Values: cooler, bluff, hero_call, bad_beat, set_over_set, etc.

    players_involved = Column(ARRAY(String), nullable=True)
    # List of player names in the hand

    action_summary = Column(String(200), nullable=True)
    # e.g., "3-bet pot, BTN vs BB"

    board_cards = Column(String(20), nullable=True)
    # e.g., "As Kh Qd Jc Tc"

    # PHH data (full hand history)
    phh_data = Column(JSONB, nullable=True)

    # Full-text search (tsvector)
    search_vector = Column(Text, nullable=True)
    # Generated from: winner, players_involved, hand_type, action_summary

    # Timestamps
    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    # Relationships
    video = relationship("Video", back_populates="hands")

    # Indexes
    __table_args__ = (
        Index('idx_hands_video_hand_num', 'video_id', 'hand_number'),
        Index('idx_hands_winner', 'winner'),
        Index('idx_hands_highlight_score', 'highlight_score'),
        Index('idx_hands_hand_type', 'hand_type'),
    )

    def to_dict(self):
        """Convert to dictionary"""
        return {
            "id": self.id,
            "video_id": self.video_id,
            "hand_number": self.hand_number,
            "start_sec": self.start_sec,
            "end_sec": self.end_sec,
            "winner": self.winner,
            "pot_size_bb": self.pot_size_bb,
            "is_all_in": self.is_all_in,
            "is_showdown": self.is_showdown,
            "is_highlight": self.is_highlight,
            "highlight_score": self.highlight_score,
            "hand_type": self.hand_type,
            "players_involved": self.players_involved,
            "action_summary": self.action_summary,
            "board_cards": self.board_cards,
            "phh_data": self.phh_data,
            "created_at": self.created_at.isoformat(),
        }
