-- Migration: 002_add_indexes.sql
-- Description: Add performance indexes for common queries
-- Date: 2025-11-27
-- Version: 0.2.0

-- Pre-check: Verify previous migration
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM schema_migrations WHERE version = '001') THEN
        RAISE EXCEPTION 'Migration 001 must be applied first';
    END IF;
END $$;

-- Additional composite indexes for common query patterns
CREATE INDEX IF NOT EXISTS idx_hands_file_pot ON hands(file_id, pot_size_bb DESC)
    WHERE pot_size_bb IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_hands_file_highlight ON hands(file_id, highlight_score DESC)
    WHERE is_highlight = TRUE;

CREATE INDEX IF NOT EXISTS idx_hands_winner_pot ON hands(winner, pot_size_bb DESC)
    WHERE winner IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_files_tournament_day ON files(tournament_name, day_number, table_number)
    WHERE tournament_name IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_view_history_user_file ON view_history(user_id, file_id, last_watched_at DESC)
    WHERE user_id IS NOT NULL;

-- Record migration
INSERT INTO schema_migrations (version, description)
VALUES ('002', 'Add composite indexes for performance optimization')
ON CONFLICT (version) DO NOTHING;

-- 완료 메시지
DO $$
BEGIN
    RAISE NOTICE 'Migration 002_add_indexes.sql applied successfully!';
END $$;
