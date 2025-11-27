"""Initial schema

Revision ID: 001
Revises:
Create Date: 2025-11-27

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB, ARRAY

# revision identifiers, used by Alembic.
revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create videos table
    op.create_table(
        'videos',
        sa.Column('id', sa.String(200), primary_key=True),
        sa.Column('nas_path', sa.Text, nullable=False, unique=True),
        sa.Column('filename', sa.String(500), nullable=False),
        sa.Column('folder_path', sa.Text, nullable=True),

        # Video metadata
        sa.Column('size_bytes', sa.BigInteger, nullable=True),
        sa.Column('duration_sec', sa.Float, nullable=True),
        sa.Column('resolution', sa.String(20), nullable=True),
        sa.Column('codec', sa.String(50), nullable=True),
        sa.Column('bitrate', sa.Integer, nullable=True),

        # Tournament metadata
        sa.Column('tournament_id', sa.String(100), nullable=True),
        sa.Column('tournament_name', sa.String(200), nullable=True),
        sa.Column('event_name', sa.String(200), nullable=True),
        sa.Column('day', sa.Integer, nullable=True),
        sa.Column('table_number', sa.Integer, nullable=True),
        sa.Column('stream_date', sa.DateTime, nullable=True),

        # Analysis status
        sa.Column('analysis_status', sa.String(20), server_default='pending', nullable=False),
        sa.Column('hands_count', sa.Integer, server_default='0', nullable=False),
        sa.Column('analysis_error', sa.Text, nullable=True),

        # Timestamps
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime, server_default=sa.func.now(), nullable=False),
    )

    # Create indexes for videos
    op.create_index('idx_videos_nas_path', 'videos', ['nas_path'])
    op.create_index('idx_videos_folder_path', 'videos', ['folder_path'])
    op.create_index('idx_videos_tournament_id', 'videos', ['tournament_id'])
    op.create_index('idx_videos_tournament_day', 'videos', ['tournament_id', 'day'])
    op.create_index('idx_videos_analysis_status', 'videos', ['analysis_status'])

    # Create hands table
    op.create_table(
        'hands',
        sa.Column('id', sa.String(200), primary_key=True),
        sa.Column('video_id', sa.String(200), sa.ForeignKey('videos.id', ondelete='CASCADE'), nullable=False),

        # Hand identification
        sa.Column('hand_number', sa.Integer, nullable=False),
        sa.Column('start_sec', sa.Float, nullable=False),
        sa.Column('end_sec', sa.Float, nullable=False),

        # Hand result
        sa.Column('winner', sa.String(100), nullable=True),
        sa.Column('pot_size_bb', sa.Float, nullable=True),

        # Hand classification
        sa.Column('is_all_in', sa.Boolean, server_default='false', nullable=False),
        sa.Column('is_showdown', sa.Boolean, server_default='false', nullable=False),
        sa.Column('is_highlight', sa.Boolean, server_default='false', nullable=False),
        sa.Column('highlight_score', sa.Float, server_default='0.0', nullable=False),

        # Advanced search fields
        sa.Column('hand_type', sa.String(50), nullable=True),
        sa.Column('players_involved', ARRAY(sa.String), nullable=True),
        sa.Column('action_summary', sa.String(200), nullable=True),
        sa.Column('board_cards', sa.String(20), nullable=True),

        # PHH data
        sa.Column('phh_data', JSONB, nullable=True),

        # Full-text search
        sa.Column('search_vector', sa.Text, nullable=True),

        # Timestamps
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now(), nullable=False),
    )

    # Create indexes for hands
    op.create_index('idx_hands_video_id', 'hands', ['video_id'])
    op.create_index('idx_hands_video_hand_num', 'hands', ['video_id', 'hand_number'])
    op.create_index('idx_hands_winner', 'hands', ['winner'])
    op.create_index('idx_hands_hand_type', 'hands', ['hand_type'])
    op.create_index('idx_hands_highlight_score', 'hands', ['highlight_score'])
    op.create_index('idx_hands_is_all_in', 'hands', ['is_all_in'])
    op.create_index('idx_hands_is_showdown', 'hands', ['is_showdown'])
    op.create_index('idx_hands_is_highlight', 'hands', ['is_highlight'])

    # Create users table (for future authentication)
    op.create_table(
        'users',
        sa.Column('id', sa.String(200), primary_key=True),
        sa.Column('email', sa.String(255), nullable=False, unique=True),
        sa.Column('username', sa.String(100), nullable=False, unique=True),
        sa.Column('hashed_password', sa.String(255), nullable=False),

        # User info
        sa.Column('full_name', sa.String(200), nullable=True),
        sa.Column('is_active', sa.Boolean, server_default='true', nullable=False),
        sa.Column('is_superuser', sa.Boolean, server_default='false', nullable=False),

        # Preferences
        sa.Column('favorite_players', sa.String(500), nullable=True),
        sa.Column('watch_history', sa.String(1000), nullable=True),

        # Timestamps
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now(), nullable=False),
        sa.Column('last_login', sa.DateTime, nullable=True),
    )

    # Create indexes for users
    op.create_index('idx_users_email', 'users', ['email'])
    op.create_index('idx_users_username', 'users', ['username'])


def downgrade() -> None:
    op.drop_table('users')
    op.drop_table('hands')
    op.drop_table('videos')
