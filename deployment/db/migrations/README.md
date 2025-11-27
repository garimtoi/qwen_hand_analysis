# PostgreSQL Full-Text Search Migration

YouTube-style search engine for PokerVOD OTT platform.

## Features

### 1. Full-Text Search (tsvector + GIN indexes)
- Multi-column search with relevance ranking
- Automatic update triggers
- Weighted search (title > content > metadata)

### 2. Fuzzy Matching (pg_trgm extension)
- Trigram similarity for partial matches
- Autocomplete suggestions
- Typo tolerance

### 3. Advanced Filtering
- Date range (start_date, end_date)
- Numeric range (pot size)
- Boolean flags (is_all_in, is_showdown)
- Array containment (tags, players)

### 4. Performance Optimization
- GIN indexes for fast full-text search
- Composite indexes for common filter combinations
- Materialized view for search statistics

## Installation

### Prerequisites
- PostgreSQL 16+
- psycopg2 Python library

### Step 1: Set Environment Variables
```bash
export POSTGRES_HOST=localhost
export POSTGRES_PORT=5432
export POSTGRES_DB=pokervod
export POSTGRES_USER=postgres
export POSTGRES_PASSWORD=your_password
```

### Step 2: Run Migration
```bash
# Dry run (preview SQL)
python deployment/db/run_migration.py --dry-run

# Execute migration
python deployment/db/run_migration.py
```

### Step 3: Verify Installation
```sql
-- Check extensions
\dx

-- Check indexes
SELECT tablename, indexname
FROM pg_indexes
WHERE indexname LIKE '%search%';

-- Check search_vector columns
SELECT table_name, column_name
FROM information_schema.columns
WHERE column_name = 'search_vector';
```

## API Usage

### 1. Search Hands
```bash
# Full-text search
GET /ott/search?q=phil+ivey

# Filter by player
GET /ott/search?player=Phil+Ivey&min_pot_bb=100

# Filter by tournament and date
GET /ott/search?tournament_id=wsop-2025&start_date=2025-01-01

# Filter by tags and pot size
GET /ott/search?tags=bluff,hero_call&min_pot_bb=50&max_pot_bb=500

# Sort by pot size
GET /ott/search?q=all+in&sort_by=pot_size&limit=20

# Sort by date (most recent)
GET /ott/search?player=Negreanu&sort_by=date
```

### 2. Autocomplete Suggestions
```bash
# Get suggestions
GET /ott/search/suggest?q=phil

# Response
{
  "suggestions": [
    {"text": "Phil Ivey", "category": "player", "relevance": 0.95},
    {"text": "Phil Hellmuth", "category": "player", "relevance": 0.92}
  ]
}
```

### 3. Search Players
```bash
# Search by name
GET /ott/search/players?q=ivey

# Filter by minimum hands
GET /ott/search/players?min_hands=100

# Filter by country
GET /ott/search/players?country=USA
```

### 4. Search Tournaments
```bash
# Search by name
GET /ott/search/tournaments?q=world+series

# Filter by year
GET /ott/search/tournaments?year=2025

# Filter by catalog
GET /ott/search/tournaments?catalog_id=wsop
```

### 5. Search Statistics
```bash
GET /ott/search/stats

# Response
{
  "hands": {
    "total_count": 12500,
    "all_in_count": 3200,
    "showdown_count": 8900,
    "avg_pot_bb": 45.3,
    "max_pot_bb": 2500.0
  },
  "files": {...},
  "players": {...}
}
```

## Search Query Examples

### Basic Search
```sql
-- Find hands with player "Phil Ivey"
SELECT * FROM hands
WHERE search_vector @@ plainto_tsquery('english', 'Phil Ivey');

-- Find hands with tags "bluff" or "hero call"
SELECT * FROM hands
WHERE search_vector @@ plainto_tsquery('english', 'bluff hero call');
```

### Ranked Search
```sql
-- Search with relevance ranking
SELECT
    id,
    winner,
    pot_size_bb,
    ts_rank(search_vector, plainto_tsquery('english', 'all in')) AS rank
FROM hands
WHERE search_vector @@ plainto_tsquery('english', 'all in')
ORDER BY rank DESC, highlight_score DESC
LIMIT 50;
```

### Fuzzy Search
```sql
-- Trigram similarity (partial match)
SELECT name, similarity(name, 'ivey') AS sim
FROM players
WHERE name % 'ivey'  -- Trigram similarity operator
ORDER BY sim DESC
LIMIT 10;
```

### Combined Filters
```sql
-- Complex search: player + pot size + date range
SELECT h.*
FROM hands h
JOIN files f ON h.file_id = f.id
WHERE
    h.search_vector @@ plainto_tsquery('english', 'Phil')
    AND h.players && ARRAY['Phil Ivey']  -- Array overlap
    AND h.pot_size_bb >= 100
    AND h.created_at >= '2025-01-01'
ORDER BY ts_rank(h.search_vector, plainto_tsquery('english', 'Phil')) DESC
LIMIT 50;
```

## Performance Tuning

### Index Maintenance
```sql
-- Rebuild indexes (if performance degrades)
REINDEX INDEX CONCURRENTLY idx_hands_search_vector;
REINDEX INDEX CONCURRENTLY idx_files_search_vector;

-- Update statistics
ANALYZE hands;
ANALYZE files;
ANALYZE tournaments;
ANALYZE players;
```

### Refresh Materialized View
```sql
-- Manual refresh
REFRESH MATERIALIZED VIEW CONCURRENTLY search_stats;

-- Or use function
SELECT refresh_search_stats();

-- Set up periodic refresh (cron or pg_cron)
-- Example: Refresh every hour
SELECT cron.schedule('refresh-search-stats', '0 * * * *', 'SELECT refresh_search_stats();');
```

### Monitor Index Usage
```sql
-- Check index scan counts
SELECT
    schemaname,
    tablename,
    indexname,
    idx_scan,
    idx_tup_read,
    idx_tup_fetch
FROM pg_stat_user_indexes
WHERE indexname LIKE '%search%'
ORDER BY idx_scan DESC;

-- Check table statistics
SELECT
    schemaname,
    tablename,
    n_tup_ins,
    n_tup_upd,
    n_tup_del,
    last_vacuum,
    last_autovacuum,
    last_analyze
FROM pg_stat_user_tables
WHERE tablename IN ('hands', 'files', 'tournaments', 'players');
```

## Architecture

### Data Flow
```
User Query → FastAPI Endpoint → SearchService → PostgreSQL
                                                     ↓
                                            Full-Text Search
                                                     ↓
                                            GIN Index Scan
                                                     ↓
                                            Relevance Ranking
                                                     ↓
                                            Filter & Sort
                                                     ↓
                                            Pagination
                                                     ↓
                                            JSON Response
```

### Search Vector Update Flow
```
INSERT/UPDATE Hand → Trigger → Update Function → Compute tsvector
                                                       ↓
                                            Weighted Concatenation:
                                            - winner (weight A)
                                            - players (weight A)
                                            - tags (weight B)
                                            - board (weight C)
                                            - cards_shown (weight C)
                                                       ↓
                                            Store in search_vector column
                                                       ↓
                                            GIN index auto-updates
```

## Troubleshooting

### Migration Fails
```bash
# Check PostgreSQL version
psql -c "SELECT version();"

# Check if extensions are available
psql -c "SELECT * FROM pg_available_extensions WHERE name IN ('pg_trgm', 'unaccent');"

# Check user permissions
psql -c "SELECT has_database_privilege('postgres', 'pokervod', 'CREATE');"
```

### Search Returns No Results
```sql
-- Check if search_vector is populated
SELECT COUNT(*) FROM hands WHERE search_vector IS NULL;

-- Manually update search_vector
UPDATE hands SET search_vector =
    setweight(to_tsvector('english', COALESCE(winner, '')), 'A') ||
    setweight(to_tsvector('english', COALESCE(array_to_string(players, ' '), '')), 'A');

-- Test query
SELECT * FROM hands
WHERE search_vector @@ plainto_tsquery('english', 'test')
LIMIT 5;
```

### Slow Search Performance
```sql
-- Check if GIN indexes are being used
EXPLAIN ANALYZE
SELECT * FROM hands
WHERE search_vector @@ plainto_tsquery('english', 'Phil Ivey');

-- Expected output should show "Bitmap Index Scan on idx_hands_search_vector"
-- If using "Seq Scan", index is not being used

-- Force index usage (if needed)
SET enable_seqscan = OFF;
```

## Migration Rollback

If you need to rollback the migration:

```sql
-- Drop indexes
DROP INDEX IF EXISTS idx_hands_search_vector;
DROP INDEX IF EXISTS idx_files_search_vector;
DROP INDEX IF EXISTS idx_tournaments_search_vector;
DROP INDEX IF EXISTS idx_players_search_vector;

DROP INDEX IF EXISTS idx_files_filename_trgm;
DROP INDEX IF EXISTS idx_tournaments_name_trgm;
DROP INDEX IF EXISTS idx_players_name_trgm;

-- Drop triggers
DROP TRIGGER IF EXISTS hands_search_vector_trigger ON hands;
DROP TRIGGER IF EXISTS files_search_vector_trigger ON files;
DROP TRIGGER IF EXISTS tournaments_search_vector_trigger ON tournaments;
DROP TRIGGER IF EXISTS players_search_vector_trigger ON players;

-- Drop functions
DROP FUNCTION IF EXISTS hands_search_vector_update();
DROP FUNCTION IF EXISTS files_search_vector_update();
DROP FUNCTION IF EXISTS tournaments_search_vector_update();
DROP FUNCTION IF EXISTS players_search_vector_update();
DROP FUNCTION IF EXISTS search_hands_ranked(TEXT, INT, INT);
DROP FUNCTION IF EXISTS get_search_suggestions(TEXT, INT);
DROP FUNCTION IF EXISTS refresh_search_stats();

-- Drop materialized view
DROP MATERIALIZED VIEW IF EXISTS search_stats;

-- Drop columns
ALTER TABLE hands DROP COLUMN IF EXISTS search_vector;
ALTER TABLE files DROP COLUMN IF EXISTS search_vector;
ALTER TABLE tournaments DROP COLUMN IF EXISTS search_vector;
ALTER TABLE players DROP COLUMN IF EXISTS search_vector;

-- Drop extensions (optional - only if not used elsewhere)
-- DROP EXTENSION IF EXISTS pg_trgm;
-- DROP EXTENSION IF EXISTS unaccent;
```

## Performance Benchmarks

Expected performance on standard hardware (4 CPU, 8GB RAM):

| Operation | Dataset Size | Response Time | Throughput |
|-----------|--------------|---------------|------------|
| Full-text search | 100K hands | < 50ms | 200 req/s |
| Filtered search | 100K hands | < 100ms | 100 req/s |
| Autocomplete | 10K players | < 20ms | 500 req/s |
| Complex query | 100K hands | < 200ms | 50 req/s |

## Next Steps

1. **Frontend Integration**: Update React components to use new search endpoints
2. **Analytics**: Track search queries for insights
3. **Caching**: Add Redis cache for popular searches
4. **Advanced Features**:
   - Synonym support (e.g., "phil" → "philip")
   - Faceted search (tournament, year, player filters)
   - Search history and recommendations
   - Natural language queries (e.g., "big pots with Phil Ivey")

## References

- [PostgreSQL Full-Text Search](https://www.postgresql.org/docs/current/textsearch.html)
- [pg_trgm Extension](https://www.postgresql.org/docs/current/pgtrgm.html)
- [GIN Indexes](https://www.postgresql.org/docs/current/gin-intro.html)
- [SQLAlchemy Full-Text Search](https://docs.sqlalchemy.org/en/20/dialects/postgresql.html#full-text-search)
