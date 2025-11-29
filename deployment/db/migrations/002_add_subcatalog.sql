-- Migration: 002_add_subcatalog
-- Description: Add SubCatalog model for hierarchical folder-based categorization
-- Date: 2024-11-30
-- Issue: #39

-- ============================================================
-- POSTGRESQL MIGRATION
-- ============================================================

-- Step 1: Create subcatalogs table
CREATE TABLE IF NOT EXISTS subcatalogs (
    id VARCHAR(100) PRIMARY KEY,
    catalog_id VARCHAR(50) NOT NULL REFERENCES catalogs(id) ON DELETE CASCADE,
    name VARCHAR(200) NOT NULL,
    description TEXT,
    display_order INTEGER DEFAULT 0,
    tournament_count INTEGER DEFAULT 0,
    file_count INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    search_vector TSVECTOR
);

-- Step 2: Create indexes for subcatalogs
CREATE INDEX IF NOT EXISTS idx_subcatalogs_catalog ON subcatalogs(catalog_id);
CREATE INDEX IF NOT EXISTS idx_subcatalogs_order ON subcatalogs(display_order);
CREATE INDEX IF NOT EXISTS idx_subcatalogs_search ON subcatalogs USING gin(search_vector);

-- Step 3: Add subcatalog_id to tournaments (nullable for backward compatibility)
ALTER TABLE tournaments ADD COLUMN IF NOT EXISTS subcatalog_id VARCHAR(100);
ALTER TABLE tournaments ADD CONSTRAINT fk_tournament_subcatalog
    FOREIGN KEY (subcatalog_id) REFERENCES subcatalogs(id) ON DELETE SET NULL;

CREATE INDEX IF NOT EXISTS idx_tournaments_subcatalog ON tournaments(subcatalog_id);

-- Step 4: Create function to update subcatalog search_vector
CREATE OR REPLACE FUNCTION update_subcatalog_search_vector()
RETURNS TRIGGER AS $$
BEGIN
    NEW.search_vector := to_tsvector('english',
        COALESCE(NEW.name, '') || ' ' ||
        COALESCE(NEW.description, '')
    );
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Step 5: Create trigger for search_vector
DROP TRIGGER IF EXISTS subcatalog_search_vector_trigger ON subcatalogs;
CREATE TRIGGER subcatalog_search_vector_trigger
BEFORE INSERT OR UPDATE ON subcatalogs
FOR EACH ROW EXECUTE FUNCTION update_subcatalog_search_vector();

-- Step 6: Create function to update tournament_count on subcatalogs
CREATE OR REPLACE FUNCTION update_subcatalog_tournament_count()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'DELETE' THEN
        IF OLD.subcatalog_id IS NOT NULL THEN
            UPDATE subcatalogs SET tournament_count = tournament_count - 1
            WHERE id = OLD.subcatalog_id;
        END IF;
        RETURN OLD;
    ELSIF TG_OP = 'INSERT' THEN
        IF NEW.subcatalog_id IS NOT NULL THEN
            UPDATE subcatalogs SET tournament_count = tournament_count + 1
            WHERE id = NEW.subcatalog_id;
        END IF;
        RETURN NEW;
    ELSIF TG_OP = 'UPDATE' THEN
        IF OLD.subcatalog_id IS DISTINCT FROM NEW.subcatalog_id THEN
            IF OLD.subcatalog_id IS NOT NULL THEN
                UPDATE subcatalogs SET tournament_count = tournament_count - 1
                WHERE id = OLD.subcatalog_id;
            END IF;
            IF NEW.subcatalog_id IS NOT NULL THEN
                UPDATE subcatalogs SET tournament_count = tournament_count + 1
                WHERE id = NEW.subcatalog_id;
            END IF;
        END IF;
        RETURN NEW;
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

-- Step 7: Create trigger for tournament_count
DROP TRIGGER IF EXISTS tournament_subcatalog_count_trigger ON tournaments;
CREATE TRIGGER tournament_subcatalog_count_trigger
AFTER INSERT OR DELETE OR UPDATE ON tournaments
FOR EACH ROW EXECUTE FUNCTION update_subcatalog_tournament_count();

-- ============================================================
-- INITIAL DATA: Create default subcatalogs based on folder structure
-- ============================================================

-- WSOP SubCatalogs
INSERT INTO subcatalogs (id, catalog_id, name, description, display_order) VALUES
    ('wsop-archive', 'wsop', 'WSOP Archive (PRE-2016)', 'Historical WSOP footage from 1973-2015', 1),
    ('wsop-brazil', 'wsop', 'WSOP Brazil', 'World Series of Poker Brazil', 2),
    ('wsop-circuit', 'wsop', 'WSOP Circuit', 'WSOP Circuit Events', 3),
    ('wsop-super-circuit', 'wsop', 'WSOP Super Circuit', 'WSOP Super Circuit Events', 4),
    ('wsop-main', 'wsop', 'WSOP Main Events', 'Main WSOP Events (2016+)', 0)
ON CONFLICT (id) DO NOTHING;

-- HCL SubCatalogs
INSERT INTO subcatalogs (id, catalog_id, name, description, display_order) VALUES
    ('hcl-2025', 'hcl', 'HCL 2025', 'Hustler Casino Live 2025 Season', 0),
    ('hcl-clips', 'hcl', 'HCL Poker Clips', 'Highlight clips from HCL', 1)
ON CONFLICT (id) DO NOTHING;

-- PAD SubCatalogs
INSERT INTO subcatalogs (id, catalog_id, name, description, display_order) VALUES
    ('pad-s12', 'pad', 'PAD Season 12', 'Poker After Dark Season 12', 0),
    ('pad-s13', 'pad', 'PAD Season 13', 'Poker After Dark Season 13', 1)
ON CONFLICT (id) DO NOTHING;

-- MPP SubCatalogs
INSERT INTO subcatalogs (id, catalog_id, name, description, display_order) VALUES
    ('mpp-1m', 'mpp', '$1M GTD', '$1M Guaranteed Mystery Bounty', 0),
    ('mpp-2m', 'mpp', '$2M GTD', '$2M Guaranteed Luxon Pay Grand Final', 1),
    ('mpp-5m', 'mpp', '$5M GTD', '$5M Guaranteed MPP Main Event', 2)
ON CONFLICT (id) DO NOTHING;

-- GGMillions (single subcatalog for now)
INSERT INTO subcatalogs (id, catalog_id, name, description, display_order) VALUES
    ('ggmillions-main', 'ggpoker', 'GGMillions', 'GGPoker Super High Roller events', 0)
ON CONFLICT (id) DO NOTHING;

-- ============================================================
-- ROLLBACK (if needed, run this to undo migration)
-- ============================================================
-- DROP TRIGGER IF EXISTS tournament_subcatalog_count_trigger ON tournaments;
-- DROP FUNCTION IF EXISTS update_subcatalog_tournament_count();
-- DROP TRIGGER IF EXISTS subcatalog_search_vector_trigger ON subcatalogs;
-- DROP FUNCTION IF EXISTS update_subcatalog_search_vector();
-- ALTER TABLE tournaments DROP CONSTRAINT IF EXISTS fk_tournament_subcatalog;
-- ALTER TABLE tournaments DROP COLUMN IF EXISTS subcatalog_id;
-- DROP TABLE IF EXISTS subcatalogs;
