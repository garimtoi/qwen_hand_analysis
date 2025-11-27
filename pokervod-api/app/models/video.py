"""Video model"""
from sqlalchemy import Column, String, BigInteger, Float, Integer, DateTime, Text, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class Video(Base):
    """Video metadata model"""
    __tablename__ = "videos"

    id = Column(String(200), primary_key=True)
    nas_path = Column(Text, nullable=False, unique=True, index=True)
    filename = Column(String(500), nullable=False)
    folder_path = Column(Text, nullable=True, index=True)

    # Video metadata
    size_bytes = Column(BigInteger, nullable=True)
    duration_sec = Column(Float, nullable=True)
    resolution = Column(String(20), nullable=True)  # e.g., "1920x1080"
    codec = Column(String(50), nullable=True)
    bitrate = Column(Integer, nullable=True)

    # Tournament metadata
    tournament_id = Column(String(100), nullable=True, index=True)
    tournament_name = Column(String(200), nullable=True)
    event_name = Column(String(200), nullable=True)
    day = Column(Integer, nullable=True)
    table_number = Column(Integer, nullable=True)
    stream_date = Column(DateTime, nullable=True)

    # Analysis status
    analysis_status = Column(String(20), default="pending", index=True)
    # Values: pending, processing, completed, failed
    hands_count = Column(Integer, default=0)
    analysis_error = Column(Text, nullable=True)

    # Timestamps
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    hands = relationship("Hand", back_populates="video", cascade="all, delete-orphan")

    # Indexes
    __table_args__ = (
        Index('idx_videos_tournament_day', 'tournament_id', 'day'),
        Index('idx_videos_analysis_status', 'analysis_status'),
    )

    def to_dict(self):
        """Convert to dictionary"""
        return {
            "id": self.id,
            "nas_path": self.nas_path,
            "filename": self.filename,
            "folder_path": self.folder_path,
            "size_bytes": self.size_bytes,
            "duration_sec": self.duration_sec,
            "resolution": self.resolution,
            "codec": self.codec,
            "bitrate": self.bitrate,
            "tournament_id": self.tournament_id,
            "tournament_name": self.tournament_name,
            "event_name": self.event_name,
            "day": self.day,
            "table_number": self.table_number,
            "stream_date": self.stream_date.isoformat() if self.stream_date else None,
            "analysis_status": self.analysis_status,
            "hands_count": self.hands_count,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }
