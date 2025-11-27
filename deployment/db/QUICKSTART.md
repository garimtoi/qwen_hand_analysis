# Quick Start Guide - PostgreSQL Full-Text Search

5분 안에 YouTube 스타일 검색 엔진을 실행하는 방법

## Prerequisites

- PostgreSQL 16+ 실행 중
- Python 3.10+
- psycopg2, SQLAlchemy 설치됨

---

## Step 1: 환경 변수 설정 (1분)

```bash
# .env 파일 생성 또는 수정
cat >> .env << 'EOF'
# PostgreSQL Configuration
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=pokervod
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
EOF

# 환경 변수 로드
source .env  # Linux/Mac
# 또는 PowerShell에서:
# Get-Content .env | ForEach-Object { $_ -replace '=', '=' } | Set-Variable
```

---

## Step 2: 마이그레이션 실행 (2분)

```bash
# 마이그레이션 미리보기 (dry-run)
python deployment/db/run_migration.py --dry-run

# 실제 마이그레이션 실행
python deployment/db/run_migration.py

# 예상 출력:
# Running migration: 001_add_fulltext_search.sql
# ============================================================
# Connecting to localhost:5432/pokervod...
# Executing migration SQL...
#
# Verifying indexes...
# Found 8 search-related indexes:
#   - hands.idx_hands_search_vector
#   - files.idx_files_search_vector
#   ...
#
# ✅ Migration completed successfully!
```

---

## Step 3: 테스트 실행 (1분)

```bash
# 검색 기능 테스트
python deployment/db/test_search.py

# 예상 출력:
# ============================================================
# POSTGRESQL FULL-TEXT SEARCH TEST SUITE
# ============================================================
#
# TEST 1: Basic Full-Text Search
# Query: 'phil ivey'
# Total results: 0
# ✅ Test 1 passed
# ...
# 🎉 All tests passed!
```

**참고**: 데이터가 없으면 결과가 0개입니다. 정상입니다!

---

## Step 4: API 서버 시작 (1분)

```bash
# FastAPI 서버 시작
python scripts/start_api_server.py

# 서버 실행 확인:
# INFO:     Uvicorn running on http://0.0.0.0:7000
```

---

## Step 5: 검색 API 테스트 (즉시)

### 브라우저에서 테스트

http://localhost:7000/docs 열기

- `GET /ott/search` 엔드포인트 찾기
- "Try it out" 클릭
- 파라미터 입력:
  - `q`: "phil ivey"
  - `limit`: 10
- "Execute" 클릭

### curl로 테스트

```bash
# 기본 검색
curl "http://localhost:7000/ott/search?q=phil+ivey&limit=10" | jq

# 필터링된 검색
curl "http://localhost:7000/ott/search?player=Phil+Ivey&min_pot_bb=100&sort_by=pot_size" | jq

# 자동완성
curl "http://localhost:7000/ott/search/suggest?q=phil" | jq

# 플레이어 검색
curl "http://localhost:7000/ott/search/players?q=ivey" | jq

# 토너먼트 검색
curl "http://localhost:7000/ott/search/tournaments?q=wsop" | jq

# 검색 통계
curl "http://localhost:7000/ott/search/stats" | jq
```

### httpie로 테스트 (더 읽기 쉬움)

```bash
# httpie 설치
pip install httpie

# 검색
http GET "http://localhost:7000/ott/search" q=="phil ivey" limit==10

# 필터
http GET "http://localhost:7000/ott/search" \
    player=="Phil Ivey" \
    min_pot_bb==100 \
    sort_by==pot_size

# 자동완성
http GET "http://localhost:7000/ott/search/suggest" q==phil
```

---

## Sample Data 삽입 (선택사항)

실제 데이터가 없다면 샘플 데이터를 삽입하세요:

```python
# sample_data.py
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from backend.models.ott_models import Hand, Player, Tournament, Catalog, Event, File
from datetime import datetime

DATABASE_URL = "postgresql+asyncpg://postgres:postgres@localhost:5432/pokervod"

async def insert_sample_data():
    engine = create_async_engine(DATABASE_URL)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        # Catalog
        catalog = Catalog(
            id="wsop",
            name="World Series of Poker",
            description="WSOP tournament series"
        )
        session.add(catalog)

        # Tournament
        tournament = Tournament(
            id="wsop-2025",
            catalog_id="wsop",
            name="WSOP 2025 Main Event",
            year=2025,
            location="Las Vegas"
        )
        session.add(tournament)

        # Event
        event = Event(
            id="wsop-2025-day1",
            tournament_id="wsop-2025",
            name="Day 1",
            day=1
        )
        session.add(event)

        # File
        file = File(
            id="wsop-2025-day1-table1",
            event_id="wsop-2025-day1",
            nas_path="/nas/wsop2025/day1_table1.mp4",
            filename="day1_table1.mp4",
            duration_sec=3600,
            analysis_status="completed"
        )
        session.add(file)

        # Players
        players_data = [
            ("Phil Ivey", "Phil Ivey", "USA", 150, 65, 45, 78.5),
            ("Daniel Negreanu", "Daniel Negreanu", "Canada", 200, 85, 60, 65.2),
            ("Phil Hellmuth", "Phil Hellmuth", "USA", 180, 70, 50, 82.1),
        ]

        for name, display, country, hands, wins, all_ins, avg_pot in players_data:
            player = Player(
                name=name,
                display_name=display,
                country=country,
                total_hands=hands,
                total_wins=wins,
                total_all_ins=all_ins,
                avg_pot_bb=avg_pot
            )
            session.add(player)

        # Hands
        hands_data = [
            {
                "file_id": "wsop-2025-day1-table1",
                "hand_number": 1,
                "start_sec": 120.5,
                "end_sec": 245.8,
                "winner": "Phil Ivey",
                "pot_size_bb": 156.5,
                "is_all_in": True,
                "is_showdown": True,
                "players": ["Phil Ivey", "Daniel Negreanu"],
                "tags": ["all_in", "showdown", "big_pot"],
                "highlight_score": 0.95,
            },
            {
                "file_id": "wsop-2025-day1-table1",
                "hand_number": 2,
                "start_sec": 300.0,
                "end_sec": 425.3,
                "winner": "Daniel Negreanu",
                "pot_size_bb": 89.0,
                "is_all_in": False,
                "is_showdown": True,
                "players": ["Daniel Negreanu", "Phil Hellmuth"],
                "tags": ["bluff", "hero_call"],
                "highlight_score": 0.88,
            },
        ]

        for hand_data in hands_data:
            hand = Hand(**hand_data)
            session.add(hand)

        await session.commit()
        print("✅ Sample data inserted successfully!")

    await engine.dispose()

if __name__ == "__main__":
    asyncio.run(insert_sample_data())
```

```bash
# 실행
python sample_data.py
```

---

## 검증

### 1. 데이터 확인

```sql
-- psql 접속
psql -U postgres -d pokervod

-- 데이터 확인
SELECT COUNT(*) FROM hands;
SELECT COUNT(*) FROM players;
SELECT COUNT(*) FROM tournaments;

-- 검색 벡터 확인
SELECT COUNT(*) FROM hands WHERE search_vector IS NOT NULL;
```

### 2. 인덱스 확인

```sql
-- 인덱스 목록
\di

-- 검색 관련 인덱스만
SELECT tablename, indexname
FROM pg_indexes
WHERE indexname LIKE '%search%';
```

### 3. 검색 테스트

```sql
-- 전문 검색 테스트
SELECT
    id,
    winner,
    pot_size_bb,
    ts_rank(search_vector, plainto_tsquery('english', 'Phil')) AS rank
FROM hands
WHERE search_vector @@ plainto_tsquery('english', 'Phil')
ORDER BY rank DESC
LIMIT 10;
```

---

## 문제 해결

### "Extension pg_trgm does not exist"

```sql
-- psql에서 실행
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE EXTENSION IF NOT EXISTS unaccent;
```

### "Permission denied"

```sql
-- PostgreSQL 슈퍼유저 권한 필요
ALTER USER postgres WITH SUPERUSER;

-- 또는 관리자로 실행
sudo -u postgres psql
```

### "Connection refused"

```bash
# PostgreSQL 실행 확인
sudo systemctl status postgresql

# 또는 Docker
docker ps | grep postgres

# 포트 확인
netstat -an | grep 5432
```

### "Module not found: backend"

```bash
# PYTHONPATH 설정
export PYTHONPATH="${PYTHONPATH}:/path/to/qwen_hand_analysis"

# Windows PowerShell
$env:PYTHONPATH = "D:\AI\claude01\qwen_hand_analysis"
```

---

## 다음 단계

1. **프론트엔드 통합**: React 컴포넌트에서 검색 API 호출
2. **데이터 수집**: 비디오 분석으로 실제 핸드 데이터 생성
3. **성능 튜닝**: EXPLAIN ANALYZE로 쿼리 최적화
4. **모니터링**: 검색 로그 수집 및 분석

---

## 참고 문서

- **상세 가이드**: `deployment/db/migrations/README.md`
- **기술 문서**: `docs/SEARCH_ENGINE.md`
- **API 문서**: http://localhost:7000/docs
- **PostgreSQL 문서**: https://www.postgresql.org/docs/current/textsearch.html

---

## 지원

문제가 발생하면:
1. 로그 확인: API 서버 콘솔 출력
2. PostgreSQL 로그: `/var/log/postgresql/postgresql-16-main.log`
3. 테스트 재실행: `python deployment/db/test_search.py`

**Happy Searching!** 🔍
