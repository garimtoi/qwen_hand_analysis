"""
Firestore Service for poker video analysis data

Handles all Firestore database operations including:
- Video metadata management
- Hand data storage
- Player profile management
- Job status tracking

Features:
- Singleton pattern for Firestore client
- Automatic retry with exponential backoff
- Comprehensive error handling
- Structured logging
"""

import os
import json
import time
import logging
import threading
from typing import Dict, Optional, List, Any
from datetime import datetime, timedelta
from functools import wraps

import firebase_admin
from firebase_admin import credentials, firestore
from google.cloud.firestore_v1 import DocumentSnapshot, Query
from google.cloud.firestore_v1.base_query import FieldFilter
from google.api_core import retry, exceptions

from backend.api.schemas import JobStatus
from backend.models.schemas import Hand, Player, VideoAnalysis

# Configure logging
logger = logging.getLogger(__name__)


def with_retry(max_attempts: int = 3, backoff_base: float = 2.0):
    """
    Decorator for retrying Firestore operations with exponential backoff

    Args:
        max_attempts: Maximum number of retry attempts
        backoff_base: Base for exponential backoff calculation
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None

            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except exceptions.ServiceUnavailable as e:
                    last_exception = e
                    wait_time = backoff_base ** attempt
                    logger.warning(
                        f"Firestore operation failed (attempt {attempt + 1}/{max_attempts}). "
                        f"Retrying in {wait_time}s... Error: {str(e)}"
                    )
                    time.sleep(wait_time)
                except exceptions.DeadlineExceeded as e:
                    last_exception = e
                    wait_time = backoff_base ** attempt
                    logger.warning(
                        f"Firestore operation timed out (attempt {attempt + 1}/{max_attempts}). "
                        f"Retrying in {wait_time}s... Error: {str(e)}"
                    )
                    time.sleep(wait_time)
                except Exception as e:
                    # For other exceptions, don't retry
                    logger.error(f"Firestore operation failed: {str(e)}")
                    raise

            # If all retries failed, raise the last exception
            logger.error(f"All retry attempts failed for Firestore operation")
            raise last_exception

        return wrapper
    return decorator


class FirestoreService:
    """
    Singleton service for Firestore operations (thread-safe)

    Manages all database interactions with proper error handling
    and retry logic for resilient operation.

    Thread-safety: Uses double-checked locking pattern to ensure
    only one instance is created even under concurrent access.
    """

    _instance = None
    _lock = threading.Lock()  # Class-level lock for thread-safe singleton

    def __new__(cls):
        # First check (without lock) - fast path for existing instance
        if cls._instance is None:
            # Acquire lock for initialization
            with cls._lock:
                # Second check (with lock) - prevent race condition
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        """Initialize Firestore client (only once due to singleton)"""
        if not self._initialized:
            self._initialize()
            self._initialized = True

    def _initialize(self):
        """
        Initialize Firebase Admin SDK and Firestore client

        Reads credentials from environment variable and sets up
        the Firestore database connection.
        """
        try:
            # Get credentials path from environment
            cred_path = os.getenv("FIREBASE_CREDENTIALS_PATH")

            if not cred_path:
                logger.warning(
                    "FIREBASE_CREDENTIALS_PATH not set, Firestore service disabled. "
                    "Set this environment variable to enable Firestore integration."
                )
                self.enabled = False
                self.db = None
                return

            # Check if credentials file exists
            if not os.path.exists(cred_path):
                logger.error(
                    f"Firebase credentials file not found at: {cred_path}. "
                    f"Please ensure the file exists or update FIREBASE_CREDENTIALS_PATH."
                )
                self.enabled = False
                self.db = None
                return

            # Initialize Firebase Admin SDK
            try:
                # Check if app is already initialized
                firebase_admin.get_app()
                logger.info("Firebase Admin SDK already initialized")
            except ValueError:
                # App not initialized, initialize now
                cred = credentials.Certificate(cred_path)
                firebase_admin.initialize_app(cred)
                logger.info(f"Firebase Admin SDK initialized with credentials from: {cred_path}")

            # Create Firestore client
            self.db = firestore.client()
            self.enabled = True

            logger.info("Firestore client initialized successfully")

        except Exception as e:
            logger.error(f"Failed to initialize Firestore: {str(e)}")
            self.enabled = False
            self.db = None
            raise

    # ==================== VIDEO OPERATIONS ====================

    @with_retry(max_attempts=3)
    def create_video(
        self,
        video_id: str,
        filename: str,
        file_path: str,
        file_size: int,
        duration_sec: float,
        tournament_id: Optional[str] = None,
        day: Optional[int] = None,
        table_no: Optional[int] = None,
        metadata: Optional[Dict] = None
    ) -> bool:
        """
        Create a new video document in Firestore

        Args:
            video_id: Unique video identifier
            filename: Original filename
            file_path: Path to uploaded file
            file_size: File size in bytes
            duration_sec: Video duration in seconds
            tournament_id: Optional tournament identifier
            day: Optional tournament day number
            table_no: Optional table number
            metadata: Additional metadata

        Returns:
            True if successful, False otherwise
        """
        if not self.enabled:
            logger.warning("Firestore disabled, skipping video creation")
            return False

        try:
            # Prepare video document
            video_doc = {
                "video_id": video_id,
                "original_filename": filename,
                "upload_path": file_path,

                # Tournament information (if provided)
                "tournament": {
                    "id": tournament_id or "unknown",
                    "day": day,
                    "table_no": table_no
                } if tournament_id else None,

                # Technical specifications
                "specs": {
                    "duration_sec": duration_sec,
                    "file_size_bytes": file_size,
                    "format": os.path.splitext(filename)[1].lower().replace(".", ""),
                },

                # Processing status
                "processing": {
                    "status": "UPLOADED",
                    "progress": 0.0,
                    "current_step": "Video uploaded successfully",
                },

                # Timestamps
                "created_at": firestore.SERVER_TIMESTAMP,
                "updated_at": firestore.SERVER_TIMESTAMP,

                # Metadata
                "is_public": False,  # Default to private
            }

            # Add additional metadata if provided
            if metadata:
                video_doc.update(metadata)

            # Create document
            doc_ref = self.db.collection("videos").document(video_id)
            doc_ref.set(video_doc)

            logger.info(f"Created video document: {video_id}")
            return True

        except Exception as e:
            logger.error(f"Failed to create video document {video_id}: {str(e)}")
            return False

    @with_retry(max_attempts=3)
    def update_video_status(
        self,
        video_id: str,
        status: str,
        progress: float = None,
        message: str = None,
        hands_count: int = None,
        error: str = None
    ) -> bool:
        """
        Update video processing status

        Args:
            video_id: Video identifier
            status: New status (UPLOADED, ANALYZING, COMPLETED, FAILED)
            progress: Optional progress percentage (0-100)
            message: Optional status message
            hands_count: Optional number of hands detected
            error: Optional error message

        Returns:
            True if successful, False otherwise
        """
        if not self.enabled:
            logger.warning("Firestore disabled, skipping status update")
            return False

        try:
            # Prepare update data
            update_data = {
                "processing.status": status,
                "updated_at": firestore.SERVER_TIMESTAMP,
            }

            if progress is not None:
                update_data["processing.progress"] = progress

            if message:
                update_data["processing.current_step"] = message

            if hands_count is not None:
                update_data["processing.hands_count"] = hands_count

            if error:
                update_data["processing.error_message"] = error

            # Add completion timestamp if completed or failed
            if status in ["COMPLETED", "FAILED"]:
                update_data["processing.completed_at"] = firestore.SERVER_TIMESTAMP
                update_data["analyzed_at"] = firestore.SERVER_TIMESTAMP

            # Update document
            doc_ref = self.db.collection("videos").document(video_id)
            doc_ref.update(update_data)

            logger.info(f"Updated video status: {video_id} -> {status}")
            return True

        except Exception as e:
            logger.error(f"Failed to update video status {video_id}: {str(e)}")
            return False

    @with_retry(max_attempts=3)
    def get_video(self, video_id: str) -> Optional[Dict]:
        """
        Get video document by ID

        Args:
            video_id: Video identifier

        Returns:
            Video document as dictionary or None if not found
        """
        if not self.enabled:
            logger.warning("Firestore disabled, returning None")
            return None

        try:
            doc_ref = self.db.collection("videos").document(video_id)
            doc = doc_ref.get()

            if doc.exists:
                logger.debug(f"Retrieved video document: {video_id}")
                return doc.to_dict()
            else:
                logger.warning(f"Video not found: {video_id}")
                return None

        except Exception as e:
            logger.error(f"Failed to get video {video_id}: {str(e)}")
            return None

    # ==================== HAND OPERATIONS ====================

    @with_retry(max_attempts=3)
    def save_hand(self, video_id: str, hand: Hand) -> bool:
        """
        Save a poker hand to Firestore

        Args:
            video_id: Video identifier
            hand: Hand object containing all hand data

        Returns:
            True if successful, False otherwise
        """
        if not self.enabled:
            logger.warning("Firestore disabled, skipping hand save")
            return False

        try:
            # Generate hand ID
            hand_id = f"h_{video_id}_{hand.hand_number:03d}"

            # Convert Hand object to Firestore format
            hand_doc = {
                "hand_id": hand_id,
                "video_id": video_id,
                "hand_number": hand.hand_number,

                # Timeline information
                "timeline": {
                    "start_sec": hand.start_sec,
                    "end_sec": hand.end_sec,
                    "duration_sec": hand.duration_sec or (hand.end_sec - hand.start_sec),
                    "key_moments": {}
                },

                # Board cards
                "board": {
                    "full_board": hand.board_cards,
                },

                # Players (simplified for now)
                "players": [
                    {
                        "name": player.name,
                        "seat_number": player.seat_no,
                        "hole_cards": player.hole_cards,
                        "hand_shown": bool(player.hole_cards),
                        "is_winner": player.is_winner,
                        "final_hand": player.final_hand,
                    }
                    for player in hand.players
                ],

                # Pot information
                "pot": {
                    "total": {
                        "bb": hand.pot_size_bb or 0,
                        "display": hand.pot_size_display or "0 (0 bb)"
                    }
                } if hand.pot_size_bb else None,

                # Results
                "result": {
                    "winner": hand.winner,
                    "win_method": hand.win_method.value if hand.win_method else None,
                },

                # AI Analysis
                "ai_analysis": {
                    "confidence": hand.confidence,
                    "tags": hand.tags,
                },

                # Metadata
                "created_at": firestore.SERVER_TIMESTAMP,
                "updated_at": firestore.SERVER_TIMESTAMP,

                # Search optimization
                "has_showdown": any(p.hole_cards for p in hand.players),
                "is_all_in": any(
                    action.action_type.value == "ALL-IN"
                    for p in hand.players
                    for action in p.actions
                )
            }

            # Add timestamps for key moments
            if hand.flop:
                hand_doc["timeline"]["key_moments"]["flop_sec"] = hand.flop.timestamp_sec
                hand_doc["board"]["flop"] = hand.flop.cards

            if hand.turn:
                hand_doc["timeline"]["key_moments"]["turn_sec"] = hand.turn.timestamp_sec
                hand_doc["board"]["turn"] = hand.turn.cards

            if hand.river:
                hand_doc["timeline"]["key_moments"]["river_sec"] = hand.river.timestamp_sec
                hand_doc["board"]["river"] = hand.river.cards

            # Create document
            doc_ref = self.db.collection("hands").document(hand_id)
            doc_ref.set(hand_doc)

            logger.info(f"Saved hand: {hand_id}")
            return True

        except Exception as e:
            logger.error(f"Failed to save hand for video {video_id}: {str(e)}")
            return False

    @with_retry(max_attempts=3)
    def get_hands_by_video(self, video_id: str) -> List[Dict]:
        """
        Get all hands for a specific video

        Args:
            video_id: Video identifier

        Returns:
            List of hand documents
        """
        if not self.enabled:
            logger.warning("Firestore disabled, returning empty list")
            return []

        try:
            # Query hands collection
            hands_ref = self.db.collection("hands")
            query = hands_ref.where("video_id", "==", video_id).order_by("hand_number")

            # Execute query
            docs = query.stream()

            # Convert to list of dictionaries
            hands = [doc.to_dict() for doc in docs]

            logger.info(f"Retrieved {len(hands)} hands for video {video_id}")
            return hands

        except Exception as e:
            logger.error(f"Failed to get hands for video {video_id}: {str(e)}")
            return []

    # ==================== PLAYER OPERATIONS ====================

    @with_retry(max_attempts=3)
    def save_player(
        self,
        player_name: str,
        aliases: List[str] = None,
        stats: Dict = None
    ) -> bool:
        """
        Save or update player profile

        Args:
            player_name: Canonical player name
            aliases: List of alternative names
            stats: Player statistics

        Returns:
            True if successful, False otherwise
        """
        if not self.enabled:
            logger.warning("Firestore disabled, skipping player save")
            return False

        try:
            # Generate player ID (normalized name)
            player_id = f"player_{player_name.lower().replace(' ', '_')}"

            # Check if player exists
            doc_ref = self.db.collection("players").document(player_id)
            doc = doc_ref.get()

            if doc.exists:
                # Update existing player
                update_data = {
                    "updated_at": firestore.SERVER_TIMESTAMP,
                    "last_seen_at": firestore.SERVER_TIMESTAMP,
                }

                if aliases:
                    # Merge aliases
                    existing = doc.to_dict()
                    existing_aliases = set(existing.get("aliases", []))
                    existing_aliases.update(aliases)
                    update_data["aliases"] = list(existing_aliases)

                if stats:
                    # Increment stats
                    update_data["stats.total_hands"] = firestore.Increment(
                        stats.get("hands_played", 0)
                    )

                    if "hands_won" in stats:
                        update_data["stats.hands_won"] = firestore.Increment(
                            stats["hands_won"]
                        )

                doc_ref.update(update_data)
                logger.info(f"Updated player profile: {player_id}")

            else:
                # Create new player
                player_doc = {
                    "player_id": player_id,
                    "canonical_name": player_name,
                    "aliases": aliases or [player_name],

                    "stats": {
                        "total_hands": stats.get("hands_played", 0) if stats else 0,
                        "total_videos": 1,
                        "hands_won": stats.get("hands_won", 0) if stats else 0,
                    },

                    "created_at": firestore.SERVER_TIMESTAMP,
                    "updated_at": firestore.SERVER_TIMESTAMP,
                    "last_seen_at": firestore.SERVER_TIMESTAMP,

                    "confidence_score": 0.8,  # Default confidence
                    "verified": False,
                }

                doc_ref.set(player_doc)
                logger.info(f"Created player profile: {player_id}")

            return True

        except Exception as e:
            logger.error(f"Failed to save player {player_name}: {str(e)}")
            return False

    # ==================== JOB OPERATIONS ====================

    @with_retry(max_attempts=3)
    def update_job_progress(
        self,
        job_id: str,
        video_id: str,
        status: JobStatus,
        progress: float,
        message: str,
        hands_detected: int = None,
        error: str = None
    ) -> bool:
        """
        Update job progress in Firestore

        Args:
            job_id: Job identifier
            video_id: Associated video ID
            status: Current job status
            progress: Progress percentage (0-100)
            message: Status message
            hands_detected: Optional number of hands detected
            error: Optional error message

        Returns:
            True if successful, False otherwise
        """
        if not self.enabled:
            logger.warning("Firestore disabled, skipping job update")
            return False

        try:
            # Check if job document exists
            doc_ref = self.db.collection("jobs").document(job_id)
            doc = doc_ref.get()

            if not doc.exists:
                # Create new job document
                job_doc = {
                    "job_id": job_id,
                    "video_id": video_id,

                    "status": {
                        "current": status.value,
                        "progress": progress,
                        "message": message,
                        "created_at": firestore.SERVER_TIMESTAMP,
                        "started_at": firestore.SERVER_TIMESTAMP,
                        "retry_attempts": [],
                    },

                    "priority": 5,  # Default priority
                }

                doc_ref.set(job_doc)
                logger.info(f"Created job document: {job_id}")

            else:
                # Update existing job
                update_data = {
                    "status.current": status.value,
                    "status.progress": progress,
                    "status.message": message,
                    "updated_at": firestore.SERVER_TIMESTAMP,
                }

                if hands_detected is not None:
                    update_data["results.hands_detected"] = hands_detected

                if error:
                    update_data["status.error"] = {
                        "message": error,
                        "timestamp": firestore.SERVER_TIMESTAMP,
                    }

                    # Add to retry attempts
                    doc_data = doc.to_dict()
                    retry_attempts = doc_data.get("status", {}).get("retry_attempts", [])
                    retry_attempts.append({
                        "attempt_number": len(retry_attempts) + 1,
                        "timestamp": datetime.utcnow().isoformat() + "Z",
                        "error": error
                    })
                    update_data["status.retry_attempts"] = retry_attempts

                # Mark as completed if status is COMPLETED or FAILED
                if status in [JobStatus.COMPLETED, JobStatus.FAILED]:
                    update_data["status.completed_at"] = firestore.SERVER_TIMESTAMP

                    if status == JobStatus.COMPLETED:
                        # Calculate duration
                        doc_data = doc.to_dict()
                        started_at = doc_data.get("status", {}).get("started_at")
                        if started_at:
                            duration = (datetime.utcnow() - started_at).total_seconds()
                            update_data["status.duration_sec"] = duration

                doc_ref.update(update_data)
                logger.info(f"Updated job progress: {job_id} -> {status.value} ({progress}%)")

            # Also update video processing status
            if video_id:
                self.update_video_status(
                    video_id=video_id,
                    status=status.value,
                    progress=progress,
                    message=message,
                    hands_count=hands_detected,
                    error=error
                )

            return True

        except Exception as e:
            logger.error(f"Failed to update job progress {job_id}: {str(e)}")
            return False

    # ==================== BATCH OPERATIONS ====================

    @with_retry(max_attempts=3)
    def batch_save_hands(self, video_id: str, hands: List[Hand]) -> bool:
        """
        Save multiple hands in a batch operation

        Args:
            video_id: Video identifier
            hands: List of Hand objects

        Returns:
            True if successful, False otherwise
        """
        if not self.enabled:
            logger.warning("Firestore disabled, skipping batch save")
            return False

        if not hands:
            logger.warning("No hands to save")
            return True

        try:
            batch = self.db.batch()
            batch_count = 0

            for hand in hands:
                # Generate hand ID
                hand_id = f"h_{video_id}_{hand.hand_number:03d}"

                # Convert to Firestore format (simplified)
                hand_doc = {
                    "hand_id": hand_id,
                    "video_id": video_id,
                    "hand_number": hand.hand_number,
                    "timeline": {
                        "start_sec": hand.start_sec,
                        "end_sec": hand.end_sec,
                        "duration_sec": hand.duration_sec or (hand.end_sec - hand.start_sec),
                    },
                    "board": {"full_board": hand.board_cards},
                    "players": [
                        {
                            "name": p.name,
                            "is_winner": p.is_winner,
                            "hole_cards": p.hole_cards,
                            "hand_shown": bool(p.hole_cards)
                        }
                        for p in hand.players
                    ],
                    "result": {
                        "winner": hand.winner,
                        "win_method": hand.win_method.value if hand.win_method else None,
                    },
                    "ai_analysis": {
                        "confidence": hand.confidence,
                        "tags": hand.tags,
                    },
                    "created_at": firestore.SERVER_TIMESTAMP,
                }

                # Add to batch
                doc_ref = self.db.collection("hands").document(hand_id)
                batch.set(doc_ref, hand_doc)
                batch_count += 1

                # Commit every 500 documents (Firestore limit)
                if batch_count >= 500:
                    batch.commit()
                    logger.info(f"Committed batch of {batch_count} hands")
                    batch = self.db.batch()
                    batch_count = 0

            # Commit remaining
            if batch_count > 0:
                batch.commit()
                logger.info(f"Committed final batch of {batch_count} hands")

            logger.info(f"Successfully saved {len(hands)} hands for video {video_id}")
            return True

        except Exception as e:
            logger.error(f"Failed to batch save hands: {str(e)}")
            return False

    # ==================== QUERY OPERATIONS ====================

    @with_retry(max_attempts=3)
    def search_hands_by_player(
        self,
        player_name: str,
        limit: int = 50
    ) -> List[Dict]:
        """
        Search for hands featuring a specific player

        Args:
            player_name: Player name to search for
            limit: Maximum number of results

        Returns:
            List of hand documents
        """
        if not self.enabled:
            logger.warning("Firestore disabled, returning empty list")
            return []

        try:
            # Query hands where player array contains the player name
            hands_ref = self.db.collection("hands")

            # This is a complex query that requires an index
            # For now, we'll fetch all hands and filter client-side
            # In production, create proper indexes for this query

            query = hands_ref.order_by("ai_analysis.confidence", direction=Query.DESCENDING).limit(limit)
            docs = query.stream()

            # Filter for hands containing the player
            hands = []
            for doc in docs:
                hand_data = doc.to_dict()
                players = hand_data.get("players", [])

                if any(p.get("name", "").lower() == player_name.lower() for p in players):
                    hands.append(hand_data)

            logger.info(f"Found {len(hands)} hands for player {player_name}")
            return hands

        except Exception as e:
            logger.error(f"Failed to search hands by player {player_name}: {str(e)}")
            return []

    @with_retry(max_attempts=3)
    def get_recent_videos(
        self,
        limit: int = 10,
        status_filter: str = "COMPLETED"
    ) -> List[Dict]:
        """
        Get recently processed videos

        Args:
            limit: Maximum number of results
            status_filter: Filter by processing status

        Returns:
            List of video documents
        """
        if not self.enabled:
            logger.warning("Firestore disabled, returning empty list")
            return []

        try:
            videos_ref = self.db.collection("videos")
            query = videos_ref.where("processing.status", "==", status_filter)\
                             .order_by("created_at", direction=Query.DESCENDING)\
                             .limit(limit)

            docs = query.stream()
            videos = [doc.to_dict() for doc in docs]

            logger.info(f"Retrieved {len(videos)} recent videos with status {status_filter}")
            return videos

        except Exception as e:
            logger.error(f"Failed to get recent videos: {str(e)}")
            return []

    # ==================== UTILITY METHODS ====================

    def is_enabled(self) -> bool:
        """Check if Firestore service is enabled"""
        return self.enabled

    def health_check(self) -> Dict[str, Any]:
        """
        Perform health check on Firestore connection

        Returns:
            Health check status dictionary
        """
        health = {
            "service": "firestore",
            "enabled": self.enabled,
            "status": "unknown",
            "message": "",
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }

        if not self.enabled:
            health["status"] = "disabled"
            health["message"] = "Firestore service is disabled"
            return health

        try:
            # Try to read server time
            test_ref = self.db.collection("_health").document("check")
            test_ref.set({"timestamp": firestore.SERVER_TIMESTAMP}, merge=True)

            # Try to read it back
            doc = test_ref.get()
            if doc.exists:
                health["status"] = "healthy"
                health["message"] = "Firestore connection is healthy"
            else:
                health["status"] = "degraded"
                health["message"] = "Firestore connection is degraded"

        except Exception as e:
            health["status"] = "unhealthy"
            health["message"] = f"Firestore connection failed: {str(e)}"
            logger.error(f"Firestore health check failed: {str(e)}")

        return health

    def cleanup_old_jobs(self, days_old: int = 30) -> int:
        """
        Clean up old job documents

        Args:
            days_old: Delete jobs older than this many days

        Returns:
            Number of documents deleted
        """
        if not self.enabled:
            return 0

        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days_old)

            # Query old completed/failed jobs
            jobs_ref = self.db.collection("jobs")
            query = jobs_ref.where("status.current", "in", ["COMPLETED", "FAILED"])\
                           .where("status.completed_at", "<", cutoff_date)

            # Delete in batches
            deleted_count = 0
            batch = self.db.batch()
            batch_count = 0

            for doc in query.stream():
                batch.delete(doc.reference)
                batch_count += 1
                deleted_count += 1

                if batch_count >= 500:
                    batch.commit()
                    batch = self.db.batch()
                    batch_count = 0

            if batch_count > 0:
                batch.commit()

            logger.info(f"Cleaned up {deleted_count} old job documents")
            return deleted_count

        except Exception as e:
            logger.error(f"Failed to cleanup old jobs: {str(e)}")
            return 0


# ==================== SINGLETON GETTER ====================

_firestore_service: Optional[FirestoreService] = None


def get_firestore_service() -> FirestoreService:
    """
    Get the singleton Firestore service instance

    Returns:
        FirestoreService singleton instance
    """
    global _firestore_service

    if _firestore_service is None:
        _firestore_service = FirestoreService()

    return _firestore_service