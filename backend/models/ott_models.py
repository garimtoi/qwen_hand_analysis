"""
SQLAlchemy ORM Models for OTT Platform
PostgreSQL database schema mapping
"""

from datetime import datetime
from typing import Optional
from sqlalchemy import (
    Column, String, Integer, BigInteger, Float, Boolean,
    Text, TIMESTAMP, ForeignKey, CheckConstraint, ARRAY
)
from sqlalchemy.dialects.postgresql import TSVECTOR
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class Catalog(Base):
    """Catalog (WSOP, GGPoker Live, etc)"""
    __tablename__ = 'catalogs'

    id = Column(String(50), primary_key=True)
    name = Column(String(200), nullable=False)
    description = Column(Text)
    created_at = Column(TIMESTAMP, default=datetime.utcnow)
    updated_at = Column(TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    tournaments = relationship("Tournament", back_populates="catalog", cascade="all, delete-orphan")


class Tournament(Base):
    """Tournament (WSOP 2025, Europe 2025, etc)"""
    __tablename__ = 'tournaments'

    id = Column(String(100), primary_key=True)
    catalog_id = Column(String(50), ForeignKey('catalogs.id', ondelete='CASCADE'), nullable=False)
    name = Column(String(200), nullable=False)
    year = Column(Integer)
    location = Column(String(100))
    start_date = Column(TIMESTAMP)
    end_date = Column(TIMESTAMP)
    event_count = Column(Integer, default=0)
    created_at = Column(TIMESTAMP, default=datetime.utcnow)

    # Full-text search
    search_vector = Column(TSVECTOR)

    # Relationships
    catalog = relationship("Catalog", back_populates="tournaments")
    events = relationship("Event", back_populates="tournament", cascade="all, delete-orphan")


class Event(Base):
    """Event (Day 1, Day 2, Final Table, etc)"""
    __tablename__ = 'events'

    id = Column(String(150), primary_key=True)
    tournament_id = Column(String(100), ForeignKey('tournaments.id', ondelete='CASCADE'), nullable=False)
    name = Column(String(200), nullable=False)
    day = Column(Integer)
    session = Column(String(50))
    file_count = Column(Integer, default=0)
    created_at = Column(TIMESTAMP, default=datetime.utcnow)

    # Relationships
    tournament = relationship("Tournament", back_populates="events")
    files = relationship("File", back_populates="event", cascade="all, delete-orphan")


class File(Base):
    """Video file metadata from NAS"""
    __tablename__ = 'files'

    id = Column(String(200), primary_key=True)
    event_id = Column(String(150), ForeignKey('events.id', ondelete='CASCADE'))

    # NAS Information
    nas_path = Column(Text, nullable=False, unique=True)
    filename = Column(String(500), nullable=False)

    # Media Information
    size_bytes = Column(BigInteger)
    duration_sec = Column(Float)
    resolution = Column(String(20))
    codec = Column(String(50))
    fps = Column(Float)
    bitrate_kbps = Column(Integer)

    # Analysis Status
    analysis_status = Column(
        String(20),
        default='pending',
        nullable=False
    )
    analysis_error = Column(Text)
    analyzed_at = Column(TIMESTAMP)

    # Statistics
    hands_count = Column(Integer, default=0)
    view_count = Column(Integer, default=0)
    last_viewed_at = Column(TIMESTAMP)

    # Metadata
    created_at = Column(TIMESTAMP, default=datetime.utcnow)
    updated_at = Column(TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Full-text search
    search_vector = Column(TSVECTOR)

    __table_args__ = (
        CheckConstraint(
            "analysis_status IN ('pending', 'analyzing', 'completed', 'failed')",
            name='check_analysis_status'
        ),
    )

    # Relationships
    event = relationship("Event", back_populates="files")
    hands = relationship("Hand", back_populates="file", cascade="all, delete-orphan")


class Hand(Base):
    """Hand timecode with search fields"""
    __tablename__ = 'hands'

    id = Column(Integer, primary_key=True, autoincrement=True)
    file_id = Column(String(200), ForeignKey('files.id', ondelete='CASCADE'), nullable=False)

    # PHH Reference
    phh_hand_id = Column(String(200))  # Firestore hands_phh/{id}
    hand_number = Column(Integer)

    # Timecode
    start_sec = Column(Float, nullable=False)
    end_sec = Column(Float, nullable=False)

    # Search Fields (Denormalized)
    winner = Column(String(100))
    pot_size_bb = Column(Float)
    is_all_in = Column(Boolean, default=False)
    is_showdown = Column(Boolean, default=False)
    players = Column(ARRAY(Text))
    cards_shown = Column(ARRAY(Text))
    board = Column(Text)

    # Highlight
    highlight_score = Column(Float, default=0.0)
    tags = Column(ARRAY(Text))

    # Metadata
    created_at = Column(TIMESTAMP, default=datetime.utcnow)

    # Full-text search
    search_vector = Column(TSVECTOR)

    # Relationships
    file = relationship("File", back_populates="hands")


class Player(Base):
    """Player statistics"""
    __tablename__ = 'players'

    name = Column(String(100), primary_key=True)
    display_name = Column(String(200))
    country = Column(String(50))

    # Statistics
    total_hands = Column(Integer, default=0)
    total_wins = Column(Integer, default=0)
    total_all_ins = Column(Integer, default=0)
    avg_pot_bb = Column(Float, default=0.0)

    # Metadata
    first_seen_at = Column(TIMESTAMP, default=datetime.utcnow)
    last_seen_at = Column(TIMESTAMP, default=datetime.utcnow)

    # Full-text search
    search_vector = Column(TSVECTOR)
