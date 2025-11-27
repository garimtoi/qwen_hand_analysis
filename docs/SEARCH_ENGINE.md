# PostgreSQL Full-Text Search Engine

YouTube-style search implementation for PokerVOD OTT Platform (Task #21)

## Overview

이 문서는 PostgreSQL 전문 검색 엔진 구현에 대한 기술 가이드입니다.

### Features
- **Full-text search**: tsvector + GIN 인덱스로 빠른 검색
- **Fuzzy matching**: pg_trgm 확장을 통한 유사도 검색
- **Advanced filtering**: 날짜, 팟 크기, 플레이어, 태그, 토너먼트 등
- **Autocomplete**: 트라이그램 유사도 기반 자동완성
- **Relevance ranking**: 검색 결과 관련도 정렬

---

## Architecture

### 1. Database Layer

#### Schema Changes
```sql
-- Added to files, hands, tournaments, players tables
ALTER TABLE {table_name}
ADD COLUMN search_vector tsvector;
```

#### Indexes Created
```sql
-- Full-text search (GIN)
CREATE INDEX idx_hands_search_vector ON hands USING GIN(search_vector);
CREATE INDEX idx_files_search_vector ON files USING GIN(search_vector);
CREATE INDEX idx_tournaments_search_vector ON tournaments USING GIN(search_vector);
CREATE INDEX idx_players_search_vector ON players USING GIN(search_vector);

-- Fuzzy search (Trigram)
CREATE INDEX idx_files_filename_trgm ON files USING GIN(filename gin_trgm_ops);
CREATE INDEX idx_players_name_trgm ON players USING GIN(name gin_trgm_ops);
```

#### Auto-Update Triggers
검색 벡터는 INSERT/UPDATE 시 자동으로 업데이트됩니다:

```sql
-- Example: Hands table trigger
CREATE TRIGGER hands_search_vector_trigger
    BEFORE INSERT OR UPDATE ON hands
    FOR EACH ROW
    EXECUTE FUNCTION hands_search_vector_update();
```

### 2. Service Layer

**File**: `backend/api/services/search_service.py`

#### Key Methods
```python
class SearchService:
    async def search_hands(...)          # 핸드 검색
    async def get_suggestions(...)       # 자동완성
    async def search_players(...)        # 플레이어 검색
    async def search_tournaments(...)    # 토너먼트 검색
    async def get_search_stats(...)      # 검색 통계
```

### 3. API Layer

**File**: `backend/api/routes/ott.py`

#### New Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/ott/search` | GET | 핸드 검색 (전문 검색 + 필터) |
| `/ott/search/suggest` | GET | 자동완성 제안 |
| `/ott/search/players` | GET | 플레이어 검색 |
| `/ott/search/tournaments` | GET | 토너먼트 검색 |
| `/ott/search/stats` | GET | 검색 통계 |

---

## API Usage

### 1. Search Hands

#### Basic Search
```bash
GET /ott/search?q=phil+ivey&limit=20

# Response
{
  "hands": [...],
  "total": 156,
  "offset": 0,
  "limit": 20,
  "filters_applied": {
    "query": "phil ivey",
    "sort_by": "relevance"
  }
}
```

#### Filter by Player
```bash
GET /ott/search?player=Phil+Ivey&min_pot_bb=100&sort_by=pot_size
```

#### Filter by Tournament and Date
```bash
GET /ott/search?tournament_id=wsop-2025&start_date=2025-01-01&end_date=2025-01-31
```

#### Filter by Tags and Hand Type
```bash
GET /ott/search?tags=bluff,hero_call&is_all_in=true&min_pot_bb=50
```

#### Sort Options
- `relevance` (default): 검색 관련도 순
- `pot_size`: 팟 크기 순
- `date`: 날짜 순 (최신순)
- `highlight_score`: 하이라이트 점수 순

### 2. Autocomplete

```bash
GET /ott/search/suggest?q=phil&limit=10

# Response
{
  "suggestions": [
    {"text": "Phil Ivey", "category": "player", "relevance": 0.95},
    {"text": "Phil Hellmuth", "category": "player", "relevance": 0.92},
    {"text": "WSOP Philadelphia", "category": "tournament", "relevance": 0.75}
  ]
}
```

### 3. Search Players

```bash
GET /ott/search/players?q=ivey&min_hands=100

# Response
{
  "players": [
    {
      "name": "Phil Ivey",
      "display_name": "Phil Ivey",
      "country": "USA",
      "total_hands": 523,
      "total_wins": 187,
      "avg_pot_bb": 67.3
    }
  ],
  "total": 1,
  "offset": 0,
  "limit": 50
}
```

### 4. Search Tournaments

```bash
GET /ott/search/tournaments?q=world+series&year=2025

# Response
{
  "tournaments": [
    {
      "id": "wsop-2025",
      "name": "WSOP 2025 Main Event",
      "year": 2025,
      "location": "Las Vegas",
      "event_count": 12
    }
  ],
  "total": 1,
  "offset": 0,
  "limit": 50
}
```

---

## Implementation Details

### Search Vector Weighting

검색 벡터는 필드별로 가중치를 다르게 적용합니다:

```python
# Hands table
search_vector =
    setweight(to_tsvector('english', winner), 'A')           # 가장 높은 가중치
    || setweight(to_tsvector('english', players), 'A')       # 플레이어 이름
    || setweight(to_tsvector('english', tags), 'B')          # 태그
    || setweight(to_tsvector('english', board), 'C')         # 보드 카드
    || setweight(to_tsvector('english', cards_shown), 'C')   # 공개된 카드
```

**Weight Legend**:
- `A`: 1.0 (가장 중요)
- `B`: 0.4
- `C`: 0.2
- `D`: 0.1

### Relevance Ranking

```python
ts_rank(search_vector, plainto_tsquery('english', query))
```

관련도 점수는 다음 요소로 계산됩니다:
1. 검색어 출현 빈도
2. 필드 가중치
3. 문서 길이 정규화

### Fuzzy Matching (Trigram Similarity)

```sql
-- % 연산자: 트라이그램 유사도
SELECT name, similarity(name, 'ivey') AS sim
FROM players
WHERE name % 'ivey'  -- 유사도 임계값 초과 시
ORDER BY sim DESC;
```

**Similarity Threshold**: 0.3 (기본값)

---

## Performance

### Expected Response Times

| Operation | Dataset Size | Response Time |
|-----------|--------------|---------------|
| Full-text search | 100K hands | < 50ms |
| Filtered search | 100K hands | < 100ms |
| Autocomplete | 10K players | < 20ms |
| Complex query | 100K hands | < 200ms |

### Index Sizes

| Index | Type | Size (100K rows) |
|-------|------|------------------|
| idx_hands_search_vector | GIN | ~15 MB |
| idx_hands_players | GIN | ~8 MB |
| idx_hands_tags | GIN | ~5 MB |

### Maintenance

```sql
-- 인덱스 재구성 (성능 저하 시)
REINDEX INDEX CONCURRENTLY idx_hands_search_vector;

-- 통계 업데이트
ANALYZE hands;

-- 머티리얼라이즈드 뷰 갱신
REFRESH MATERIALIZED VIEW CONCURRENTLY search_stats;
```

---

## Installation

### Step 1: PostgreSQL Extensions

```bash
# Install extensions (if not already installed)
sudo apt-get install postgresql-contrib

# Or via Docker
docker exec -it postgres_container bash
apt-get update && apt-get install postgresql-contrib
```

### Step 2: Run Migration

```bash
# Dry run (preview only)
python deployment/db/run_migration.py --dry-run

# Execute migration
python deployment/db/run_migration.py
```

### Step 3: Verify Installation

```bash
# Test search functionality
python deployment/db/test_search.py
```

### Step 4: Start API Server

```bash
python scripts/start_api_server.py
# API Docs: http://localhost:7000/docs
```

---

## Testing

### Unit Tests

```bash
# Run all search tests
pytest backend/tests/test_search_service.py -v

# Test specific search scenario
pytest backend/tests/test_search_service.py -k "test_full_text_search" -v
```

### Integration Tests

```bash
# Test against real PostgreSQL database
python deployment/db/test_search.py

# Expected output:
# ✅ Test 1: Basic Full-Text Search
# ✅ Test 2: Filtered Search
# ✅ Test 3: Player Search
# ...
# 🎉 All tests passed!
```

### Manual Testing

```bash
# Using curl
curl "http://localhost:7000/ott/search?q=phil+ivey&limit=10" | jq

# Using httpie
http GET "http://localhost:7000/ott/search" q=="phil ivey" limit==10

# Using Postman
# Import: http://localhost:7000/openapi.json
```

---

## Troubleshooting

### Search Returns No Results

**원인**: search_vector 컬럼이 비어있음

**해결**:
```sql
-- 수동으로 search_vector 업데이트
UPDATE hands SET search_vector =
    setweight(to_tsvector('english', COALESCE(winner, '')), 'A') ||
    setweight(to_tsvector('english', COALESCE(array_to_string(players, ' '), '')), 'A');

-- 결과 확인
SELECT COUNT(*) FROM hands WHERE search_vector IS NOT NULL;
```

### Slow Search Performance

**원인**: 인덱스가 사용되지 않음

**해결**:
```sql
-- 실행 계획 확인
EXPLAIN ANALYZE
SELECT * FROM hands
WHERE search_vector @@ plainto_tsquery('english', 'Phil Ivey');

-- "Bitmap Index Scan on idx_hands_search_vector" 확인
-- "Seq Scan" 나오면 인덱스 미사용

-- 강제 인덱스 사용 (임시)
SET enable_seqscan = OFF;
```

### Migration Fails

**원인**: pg_trgm 확장이 설치되지 않음

**해결**:
```bash
# PostgreSQL 컨테이너 접속
docker exec -it postgres_container bash

# 확장 설치
apt-get update && apt-get install postgresql-contrib

# 확장 생성
psql -U postgres -d pokervod -c "CREATE EXTENSION IF NOT EXISTS pg_trgm;"
```

---

## Advanced Features

### 1. Search Analytics

```sql
-- 검색 쿼리 로깅 테이블 생성
CREATE TABLE search_logs (
    id SERIAL PRIMARY KEY,
    query TEXT,
    filters JSONB,
    result_count INT,
    response_time_ms INT,
    user_id VARCHAR(100),
    created_at TIMESTAMP DEFAULT NOW()
);

-- 인기 검색어
SELECT query, COUNT(*) as count
FROM search_logs
GROUP BY query
ORDER BY count DESC
LIMIT 20;
```

### 2. Synonym Support

```sql
-- 동의어 사전 생성
CREATE TEXT SEARCH DICTIONARY synonym_dict (
    TEMPLATE = synonym,
    SYNONYMS = poker_synonyms
);

-- 동의어 파일 (poker_synonyms.txt)
-- phil, philip
-- nlhe, no limit holdem
-- wsop, world series of poker
```

### 3. Multi-Language Support

```sql
-- 한국어 검색 지원
ALTER TABLE hands
ADD COLUMN search_vector_ko tsvector;

-- 업데이트 함수
CREATE FUNCTION hands_search_vector_ko_update()
RETURNS TRIGGER AS $$
BEGIN
    NEW.search_vector_ko := to_tsvector('korean', COALESCE(NEW.winner, ''));
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;
```

### 4. Faceted Search

```python
# API에서 패싯 카운트 반환
GET /ott/search?q=phil&facets=tournament,year,tags

# Response
{
  "hands": [...],
  "facets": {
    "tournament": [
      {"id": "wsop-2025", "count": 45},
      {"id": "wpt-2025", "count": 23}
    ],
    "year": [
      {"value": 2025, "count": 68}
    ],
    "tags": [
      {"value": "bluff", "count": 12},
      {"value": "all_in", "count": 34}
    ]
  }
}
```

---

## Future Enhancements

1. **Elasticsearch Integration**: 대용량 데이터셋 (1M+ hands)에서 더 나은 성능
2. **Vector Search**: 의미론적 검색 (Gemini embeddings)
3. **NLP Query Parser**: 자연어 쿼리 파싱 ("show me big pots with Phil Ivey")
4. **Real-time Indexing**: CDC (Change Data Capture)로 실시간 인덱싱
5. **Distributed Search**: 샤딩된 데이터베이스 검색

---

## References

- [PostgreSQL Full-Text Search](https://www.postgresql.org/docs/current/textsearch.html)
- [GIN Indexes](https://www.postgresql.org/docs/current/gin-intro.html)
- [pg_trgm Extension](https://www.postgresql.org/docs/current/pgtrgm.html)
- [SQLAlchemy AsyncIO](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html)
- [FastAPI Query Parameters](https://fastapi.tiangolo.com/tutorial/query-params/)

---

## Related Files

- **Migration**: `deployment/db/migrations/001_add_fulltext_search.sql`
- **Service**: `backend/api/services/search_service.py`
- **Routes**: `backend/api/routes/ott.py`
- **Models**: `backend/models/ott_models.py`
- **Tests**: `deployment/db/test_search.py`
- **Schema**: `deployment/db/schema.sql`
