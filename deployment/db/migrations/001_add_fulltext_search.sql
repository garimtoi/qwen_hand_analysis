-- PostgreSQL Full-Text Search Migration
-- Add tsvector columns and GIN indexes for YouTube-style search

-- =====================================================
-- 1. Enable required extensions
-- =====================================================

CREATE EXTENSION IF NOT EXISTS pg_trgm;  -- Trigram similarity for fuzzy search
CREATE EXTENSION IF NOT EXISTS unaccent; -- Remove accents for better matching

-- =====================================================
-- 2. Add tsvector columns for full-text search
-- =====================================================

-- Files table: Search by filename and folder path
ALTER TABLE files
ADD COLUMN IF NOT EXISTS search_vector tsvector;

-- Hands table: Search by winner, players, board, tags
ALTER TABLE hands
ADD COLUMN IF NOT EXISTS search_vector tsvector;

-- Tournaments table: Search by name, location
ALTER TABLE tournaments
ADD COLUMN IF NOT EXISTS search_vector tsvector;

-- Players table: Search by name, display_name
ALTER TABLE players
ADD COLUMN IF NOT EXISTS search_vector tsvector;

-- =====================================================
-- 3. Create update functions for tsvector columns
-- =====================================================

-- Files search vector update function
CREATE OR REPLACE FUNCTION files_search_vector_update()
RETURNS TRIGGER AS $$
BEGIN
    NEW.search_vector :=
        setweight(to_tsvector('english', COALESCE(NEW.filename, '')), 'A') ||
        setweight(to_tsvector('english', COALESCE(NEW.nas_path, '')), 'B') ||
        setweight(to_tsvector('english', COALESCE(NEW.codec, '')), 'C') ||
        setweight(to_tsvector('english', COALESCE(NEW.resolution, '')), 'C');
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Hands search vector update function
CREATE OR REPLACE FUNCTION hands_search_vector_update()
RETURNS TRIGGER AS $$
BEGIN
    NEW.search_vector :=
        setweight(to_tsvector('english', COALESCE(NEW.winner, '')), 'A') ||
        setweight(to_tsvector('english', COALESCE(array_to_string(NEW.players, ' '), '')), 'A') ||
        setweight(to_tsvector('english', COALESCE(array_to_string(NEW.tags, ' '), '')), 'B') ||
        setweight(to_tsvector('english', COALESCE(NEW.board, '')), 'C') ||
        setweight(to_tsvector('english', COALESCE(array_to_string(NEW.cards_shown, ' '), '')), 'C');
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Tournaments search vector update function
CREATE OR REPLACE FUNCTION tournaments_search_vector_update()
RETURNS TRIGGER AS $$
BEGIN
    NEW.search_vector :=
        setweight(to_tsvector('english', COALESCE(NEW.name, '')), 'A') ||
        setweight(to_tsvector('english', COALESCE(NEW.location, '')), 'B') ||
        setweight(to_tsvector('english', COALESCE(CAST(NEW.year AS TEXT), '')), 'B');
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Players search vector update function
CREATE OR REPLACE FUNCTION players_search_vector_update()
RETURNS TRIGGER AS $$
BEGIN
    NEW.search_vector :=
        setweight(to_tsvector('english', COALESCE(NEW.name, '')), 'A') ||
        setweight(to_tsvector('english', COALESCE(NEW.display_name, '')), 'A') ||
        setweight(to_tsvector('english', COALESCE(NEW.country, '')), 'B');
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- =====================================================
-- 4. Create triggers to auto-update search vectors
-- =====================================================

DROP TRIGGER IF EXISTS files_search_vector_trigger ON files;
CREATE TRIGGER files_search_vector_trigger
    BEFORE INSERT OR UPDATE ON files
    FOR EACH ROW
    EXECUTE FUNCTION files_search_vector_update();

DROP TRIGGER IF EXISTS hands_search_vector_trigger ON hands;
CREATE TRIGGER hands_search_vector_trigger
    BEFORE INSERT OR UPDATE ON hands
    FOR EACH ROW
    EXECUTE FUNCTION hands_search_vector_update();

DROP TRIGGER IF EXISTS tournaments_search_vector_trigger ON tournaments;
CREATE TRIGGER tournaments_search_vector_trigger
    BEFORE INSERT OR UPDATE ON tournaments
    FOR EACH ROW
    EXECUTE FUNCTION tournaments_search_vector_update();

DROP TRIGGER IF EXISTS players_search_vector_trigger ON players;
CREATE TRIGGER players_search_vector_trigger
    BEFORE INSERT OR UPDATE ON players
    FOR EACH ROW
    EXECUTE FUNCTION players_search_vector_update();

-- =====================================================
-- 5. Create GIN indexes for fast full-text search
-- =====================================================

-- Primary search indexes (tsvector)
CREATE INDEX IF NOT EXISTS idx_files_search_vector
    ON files USING GIN(search_vector);

CREATE INDEX IF NOT EXISTS idx_hands_search_vector
    ON hands USING GIN(search_vector);

CREATE INDEX IF NOT EXISTS idx_tournaments_search_vector
    ON tournaments USING GIN(search_vector);

CREATE INDEX IF NOT EXISTS idx_players_search_vector
    ON players USING GIN(search_vector);

-- Trigram indexes for fuzzy search (partial matches)
CREATE INDEX IF NOT EXISTS idx_files_filename_trgm
    ON files USING GIN(filename gin_trgm_ops);

CREATE INDEX IF NOT EXISTS idx_tournaments_name_trgm
    ON tournaments USING GIN(name gin_trgm_ops);

CREATE INDEX IF NOT EXISTS idx_players_name_trgm
    ON players USING GIN(name gin_trgm_ops);

CREATE INDEX IF NOT EXISTS idx_players_display_name_trgm
    ON players USING GIN(display_name gin_trgm_ops);

-- =====================================================
-- 6. Additional search optimization indexes
-- =====================================================

-- Date range search
CREATE INDEX IF NOT EXISTS idx_hands_created_at_btree
    ON hands(created_at DESC);

CREATE INDEX IF NOT EXISTS idx_files_analyzed_at_btree
    ON files(analyzed_at DESC) WHERE analyzed_at IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_tournaments_date_range
    ON tournaments(start_date, end_date) WHERE start_date IS NOT NULL;

-- Composite indexes for common filter combinations
CREATE INDEX IF NOT EXISTS idx_hands_filters
    ON hands(is_all_in, is_showdown, pot_size_bb DESC)
    WHERE is_all_in = TRUE OR is_showdown = TRUE;

CREATE INDEX IF NOT EXISTS idx_hands_file_highlight
    ON hands(file_id, highlight_score DESC);

-- =====================================================
-- 7. Populate existing data with search vectors
-- =====================================================

-- Update all existing files
UPDATE files SET search_vector =
    setweight(to_tsvector('english', COALESCE(filename, '')), 'A') ||
    setweight(to_tsvector('english', COALESCE(nas_path, '')), 'B') ||
    setweight(to_tsvector('english', COALESCE(codec, '')), 'C') ||
    setweight(to_tsvector('english', COALESCE(resolution, '')), 'C')
WHERE search_vector IS NULL;

-- Update all existing hands
UPDATE hands SET search_vector =
    setweight(to_tsvector('english', COALESCE(winner, '')), 'A') ||
    setweight(to_tsvector('english', COALESCE(array_to_string(players, ' '), '')), 'A') ||
    setweight(to_tsvector('english', COALESCE(array_to_string(tags, ' '), '')), 'B') ||
    setweight(to_tsvector('english', COALESCE(board, '')), 'C') ||
    setweight(to_tsvector('english', COALESCE(array_to_string(cards_shown, ' '), '')), 'C')
WHERE search_vector IS NULL;

-- Update all existing tournaments
UPDATE tournaments SET search_vector =
    setweight(to_tsvector('english', COALESCE(name, '')), 'A') ||
    setweight(to_tsvector('english', COALESCE(location, '')), 'B') ||
    setweight(to_tsvector('english', COALESCE(CAST(year AS TEXT), '')), 'B')
WHERE search_vector IS NULL;

-- Update all existing players
UPDATE players SET search_vector =
    setweight(to_tsvector('english', COALESCE(name, '')), 'A') ||
    setweight(to_tsvector('english', COALESCE(display_name, '')), 'A') ||
    setweight(to_tsvector('english', COALESCE(country, '')), 'B')
WHERE search_vector IS NULL;

-- =====================================================
-- 8. Create helper functions for search
-- =====================================================

-- Function to search hands with relevance ranking
CREATE OR REPLACE FUNCTION search_hands_ranked(
    search_query TEXT,
    limit_count INT DEFAULT 50,
    offset_count INT DEFAULT 0
)
RETURNS TABLE (
    hand_id INT,
    file_id VARCHAR(200),
    winner VARCHAR(100),
    pot_size_bb FLOAT,
    players TEXT[],
    rank REAL
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        h.id,
        h.file_id,
        h.winner,
        h.pot_size_bb,
        h.players,
        ts_rank(h.search_vector, plainto_tsquery('english', search_query)) AS rank
    FROM hands h
    WHERE h.search_vector @@ plainto_tsquery('english', search_query)
    ORDER BY rank DESC, h.highlight_score DESC
    LIMIT limit_count
    OFFSET offset_count;
END;
$$ LANGUAGE plpgsql;

-- Function to get search suggestions (autocomplete)
CREATE OR REPLACE FUNCTION get_search_suggestions(
    partial_query TEXT,
    suggestion_limit INT DEFAULT 10
)
RETURNS TABLE (
    suggestion TEXT,
    category VARCHAR(20),
    relevance FLOAT
) AS $$
BEGIN
    RETURN QUERY
    -- Player suggestions
    SELECT DISTINCT
        p.name AS suggestion,
        'player'::VARCHAR(20) AS category,
        similarity(p.name, partial_query) AS relevance
    FROM players p
    WHERE p.name % partial_query  -- Trigram similarity operator
    UNION ALL
    -- Tournament suggestions
    SELECT DISTINCT
        t.name AS suggestion,
        'tournament'::VARCHAR(20) AS category,
        similarity(t.name, partial_query) AS relevance
    FROM tournaments t
    WHERE t.name % partial_query
    ORDER BY relevance DESC
    LIMIT suggestion_limit;
END;
$$ LANGUAGE plpgsql;

-- =====================================================
-- 9. Create materialized view for search analytics
-- =====================================================

CREATE MATERIALIZED VIEW IF NOT EXISTS search_stats AS
SELECT
    'hands' AS entity_type,
    COUNT(*) AS total_count,
    COUNT(CASE WHEN is_all_in THEN 1 END) AS all_in_count,
    COUNT(CASE WHEN is_showdown THEN 1 END) AS showdown_count,
    AVG(pot_size_bb) AS avg_pot_bb,
    MAX(pot_size_bb) AS max_pot_bb
FROM hands
UNION ALL
SELECT
    'files' AS entity_type,
    COUNT(*) AS total_count,
    COUNT(CASE WHEN analysis_status = 'completed' THEN 1 END) AS all_in_count,
    COUNT(CASE WHEN hands_count > 0 THEN 1 END) AS showdown_count,
    AVG(duration_sec) AS avg_pot_bb,
    MAX(duration_sec) AS max_pot_bb
FROM files
UNION ALL
SELECT
    'players' AS entity_type,
    COUNT(*) AS total_count,
    SUM(total_all_ins) AS all_in_count,
    SUM(total_wins) AS showdown_count,
    AVG(total_hands) AS avg_pot_bb,
    MAX(total_hands) AS max_pot_bb
FROM players;

CREATE UNIQUE INDEX IF NOT EXISTS idx_search_stats_entity
    ON search_stats(entity_type);

-- Refresh function for search stats
CREATE OR REPLACE FUNCTION refresh_search_stats()
RETURNS void AS $$
BEGIN
    REFRESH MATERIALIZED VIEW CONCURRENTLY search_stats;
END;
$$ LANGUAGE plpgsql;

-- =====================================================
-- 10. Grant permissions (adjust as needed)
-- =====================================================

-- GRANT SELECT ON ALL TABLES IN SCHEMA public TO your_app_user;
-- GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO your_app_user;

-- =====================================================
-- Migration Complete
-- =====================================================

-- Verify indexes
SELECT
    schemaname,
    tablename,
    indexname,
    indexdef
FROM pg_indexes
WHERE tablename IN ('files', 'hands', 'tournaments', 'players')
    AND indexname LIKE '%search%'
ORDER BY tablename, indexname;
