-- PostgreSQL 16 Schema for PokerVOD OTT Platform
-- NAS Metadata + Search Indexes + Hand Timecodes

-- =====================================================
-- 1. Catalog Hierarchy Structure
-- =====================================================

CREATE TABLE IF NOT EXISTS catalogs (
    id VARCHAR(50) PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS tournaments (
    id VARCHAR(100) PRIMARY KEY,
    catalog_id VARCHAR(50) REFERENCES catalogs(id) ON DELETE CASCADE,
    name VARCHAR(200) NOT NULL,
    year INT,
    location VARCHAR(100),
    start_date DATE,
    end_date DATE,
    event_count INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS events (
    id VARCHAR(150) PRIMARY KEY,
    tournament_id VARCHAR(100) REFERENCES tournaments(id) ON DELETE CASCADE,
    name VARCHAR(200) NOT NULL,
    day INT,
    session VARCHAR(50),
    file_count INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT NOW()
);

-- =====================================================
-- 2. File Metadata (NAS Integration)
-- =====================================================

CREATE TABLE IF NOT EXISTS files (
    id VARCHAR(200) PRIMARY KEY,
    event_id VARCHAR(150) REFERENCES events(id) ON DELETE CASCADE,

    -- NAS Information
    nas_path TEXT NOT NULL UNIQUE,
    filename VARCHAR(500) NOT NULL,

    -- Media Information
    size_bytes BIGINT,
    duration_sec FLOAT,
    resolution VARCHAR(20),
    codec VARCHAR(50),
    fps FLOAT,
    bitrate_kbps INT,

    -- Analysis Status
    analysis_status VARCHAR(20) DEFAULT 'pending'
        CHECK (analysis_status IN ('pending', 'analyzing', 'completed', 'failed')),
    analysis_error TEXT,
    analyzed_at TIMESTAMP,

    -- Statistics
    hands_count INT DEFAULT 0,
    view_count INT DEFAULT 0,
    last_viewed_at TIMESTAMP,

    -- Metadata
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- =====================================================
-- 3. Hand Timecodes (Search Optimization)
-- =====================================================

CREATE TABLE IF NOT EXISTS hands (
    id SERIAL PRIMARY KEY,
    file_id VARCHAR(200) REFERENCES files(id) ON DELETE CASCADE,

    -- PHH Reference
    phh_hand_id VARCHAR(200),  -- Firestore hands_phh/{id} reference
    hand_number INT,

    -- Timecode
    start_sec FLOAT NOT NULL,
    end_sec FLOAT NOT NULL,

    -- Search Fields (Denormalized)
    winner VARCHAR(100),
    pot_size_bb FLOAT,
    is_all_in BOOLEAN DEFAULT FALSE,
    is_showdown BOOLEAN DEFAULT FALSE,
    players TEXT[],               -- ARRAY for GIN index
    cards_shown TEXT[],           -- ["AsKs", "QhQd"]
    board TEXT,                   -- "Qc7h2s4d9c"

    -- Highlight
    highlight_score FLOAT DEFAULT 0.0,
    tags TEXT[],                  -- ["bluff", "river_raise", "hero_call"]

    -- Metadata
    created_at TIMESTAMP DEFAULT NOW()
);

-- =====================================================
-- 4. Players (Statistics)
-- =====================================================

CREATE TABLE IF NOT EXISTS players (
    name VARCHAR(100) PRIMARY KEY,
    display_name VARCHAR(200),
    country VARCHAR(50),

    -- Statistics
    total_hands INT DEFAULT 0,
    total_wins INT DEFAULT 0,
    total_all_ins INT DEFAULT 0,
    avg_pot_bb FLOAT DEFAULT 0,

    -- Metadata
    first_seen_at TIMESTAMP DEFAULT NOW(),
    last_seen_at TIMESTAMP DEFAULT NOW()
);

-- =====================================================
-- 5. Indexes
-- =====================================================

-- File Search
CREATE INDEX IF NOT EXISTS idx_files_event ON files(event_id);
CREATE INDEX IF NOT EXISTS idx_files_status ON files(analysis_status);
CREATE INDEX IF NOT EXISTS idx_files_hands ON files(hands_count DESC);

-- Hand Search
CREATE INDEX IF NOT EXISTS idx_hands_file ON hands(file_id);
CREATE INDEX IF NOT EXISTS idx_hands_winner ON hands(winner);
CREATE INDEX IF NOT EXISTS idx_hands_players ON hands USING GIN(players);
CREATE INDEX IF NOT EXISTS idx_hands_highlight ON hands(highlight_score DESC);
CREATE INDEX IF NOT EXISTS idx_hands_pot ON hands(pot_size_bb DESC);
CREATE INDEX IF NOT EXISTS idx_hands_tags ON hands USING GIN(tags);
CREATE INDEX IF NOT EXISTS idx_hands_timecode ON hands(file_id, start_sec);

-- Full-text Search (Optional - requires pg_trgm extension)
-- CREATE EXTENSION IF NOT EXISTS pg_trgm;
-- CREATE INDEX IF NOT EXISTS idx_files_filename_trgm ON files USING GIN(filename gin_trgm_ops);

-- =====================================================
-- 6. Triggers (Auto Update)
-- =====================================================

-- Update timestamp trigger
CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER IF NOT EXISTS files_updated_at
    BEFORE UPDATE ON files
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at();

-- Auto update hands count
CREATE OR REPLACE FUNCTION update_file_hands_count()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        UPDATE files SET hands_count = hands_count + 1 WHERE id = NEW.file_id;
    ELSIF TG_OP = 'DELETE' THEN
        UPDATE files SET hands_count = hands_count - 1 WHERE id = OLD.file_id;
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER IF NOT EXISTS hands_count_trigger
    AFTER INSERT OR DELETE ON hands
    FOR EACH ROW
    EXECUTE FUNCTION update_file_hands_count();

-- =====================================================
-- 7. Sample Data (Optional - for development)
-- =====================================================

-- Insert sample catalog
INSERT INTO catalogs (id, name, description) VALUES
    ('wsop', 'World Series of Poker', 'WSOP tournament series')
ON CONFLICT (id) DO NOTHING;

-- Insert sample tournament
INSERT INTO tournaments (id, catalog_id, name, year, location) VALUES
    ('wsop-2025', 'wsop', 'WSOP 2025 Main Event', 2025, 'Las Vegas')
ON CONFLICT (id) DO NOTHING;

-- Insert sample event
INSERT INTO events (id, tournament_id, name, day) VALUES
    ('wsop-2025-day1', 'wsop-2025', 'Day 1', 1)
ON CONFLICT (id) DO NOTHING;
