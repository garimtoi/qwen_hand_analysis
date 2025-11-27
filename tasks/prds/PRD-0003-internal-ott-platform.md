# PRD-0003: 사내 포커 영상 OTT 플랫폼

## 1. Overview

### 1.1 Product Name
**PokerVOD** - 사내 포커 영상 스트리밍 및 분석 플랫폼

### 1.2 Problem Statement
현재 WSOP 등 포커 토너먼트 영상 아카이브가 NAS에 저장되어 있으나:
- 파일 탐색/검색이 불편 (폴더 직접 탐색 필요)
- 영상 내 특정 핸드 찾기 어려움
- 플레이어별/상황별 검색 불가
- 클라우드 비용 부담 (1PB 저장/전송 비용)

### 1.3 Solution
**완전 로컬 네트워크 기반 OTT 솔루션**
- NAS 직접 스트리밍 (클라우드 업로드 불필요)
- AI 기반 핸드 분석 및 메타데이터 추출
- 넷플릭스 스타일 UI로 영상/핸드 탐색
- 동일 네트워크 내 누구나 접속 가능

### 1.4 Target Users
- 포커 콘텐츠 제작팀
- 영상 편집자
- 포커 분석가/코치
- 경영진 (하이라이트 시청)

---

## 2. Goals & Success Metrics

### 2.1 Goals
| Priority | Goal | Description |
|----------|------|-------------|
| P0 | 로컬 스트리밍 | NAS에서 직접 영상 스트리밍 |
| P0 | 핸드 검색 | 플레이어/팟크기/상황별 핸드 검색 |
| P1 | 핸드 점프 | 영상 내 특정 핸드로 즉시 이동 |
| P1 | 하이라이트 자동 추출 | AI 기반 하이라이트 점수 |
| P2 | 클립 생성 | 특정 핸드 구간 클립 추출 |
| P2 | 플레이어 통계 | 플레이어별 승률/스타일 분석 |

### 2.2 Success Metrics
- 영상 탐색 시간: 10분 → 30초 이내
- 특정 핸드 찾기: 불가능 → 검색 후 3초 내 재생
- 동시 접속자: 10명 이상
- 스트리밍 품질: 1080p @ 30fps, 버퍼링 없음

---

## 3. System Architecture

### 3.1 Infrastructure Overview

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        사내 네트워크 (10Gbps LAN)                         │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐     │
│  │   NAS Server    │    │   App Server    │    │   DB Server     │     │
│  │   (GGPWSOP)     │    │   (Docker)      │    │   (PostgreSQL)  │     │
│  │                 │    │                 │    │                 │     │
│  │ \\GGPWSOP\      │◄───│ FastAPI Backend │◄───│ Metadata DB     │     │
│  │   ARCHIVE\      │    │ + Nginx         │    │ + Hand Analysis │     │
│  │                 │    │                 │    │                 │     │
│  │ 1PB+ 영상 저장  │    │ 스트리밍 프록시 │    │ SQLite/Postgres │     │
│  └─────────────────┘    └─────────────────┘    └─────────────────┘     │
│           │                      │                      │              │
│           │         ┌────────────┴────────────┐         │              │
│           │         │                         │         │              │
│           ▼         ▼                         ▼         ▼              │
│  ┌─────────────────────────────────────────────────────────────┐       │
│  │                    Frontend (React/Next.js)                  │       │
│  │                    http://pokervod.local:3000                │       │
│  └─────────────────────────────────────────────────────────────┘       │
│                                    │                                    │
│           ┌────────────────────────┼────────────────────────┐          │
│           │                        │                        │          │
│           ▼                        ▼                        ▼          │
│      ┌─────────┐              ┌─────────┐              ┌─────────┐     │
│      │ Desktop │              │  Laptop │              │  Tablet │     │
│      │ (편집실) │              │ (회의실) │              │ (현장)  │     │
│      └─────────┘              └─────────┘              └─────────┘     │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

### 3.2 Component Details

#### 3.2.1 NAS Server (기존 인프라 활용)
```
Host: GGPWSOP
Share: \\GGPWSOP\docker\GGPNAs\ARCHIVE\
Protocol: SMB3 (Windows 파일 공유)
Capacity: 1PB+
Structure:
  └── ARCHIVE/
      ├── 2024/
      │   ├── WSOP_Main_Event/
      │   │   ├── Day1A/
      │   │   │   └── *.mp4
      │   │   └── Day1B/
      │   └── WSOP_PLO/
      └── 2025/
```

#### 3.2.2 App Server (신규 구축)
```yaml
# docker-compose.yml
services:
  backend:
    image: pokervod-api:latest
    ports:
      - "7000:7000"
    volumes:
      - //GGPWSOP/docker/GGPNAs/ARCHIVE:/mnt/archive:ro
    environment:
      - DATABASE_URL=postgresql://pokervod:***@db:5432/pokervod
      - NAS_MOUNT_PATH=/mnt/archive
      - GEMINI_API_KEY=${GEMINI_API_KEY}

  frontend:
    image: pokervod-web:latest
    ports:
      - "3000:3000"

  db:
    image: postgres:15
    volumes:
      - pgdata:/var/lib/postgresql/data

  nginx:
    image: nginx:latest
    ports:
      - "80:80"
    volumes:
      - //GGPWSOP/docker/GGPNAs/ARCHIVE:/mnt/archive:ro
```

#### 3.2.3 Database (로컬 PostgreSQL)
```sql
-- 클라우드 Firestore 대신 로컬 PostgreSQL 사용
-- 동일 네트워크 내 빠른 쿼리 응답

-- Catalogs (시리즈)
CREATE TABLE catalogs (
    id VARCHAR(50) PRIMARY KEY,
    name VARCHAR(200),
    created_at TIMESTAMP DEFAULT NOW()
);

-- Tournaments
CREATE TABLE tournaments (
    id VARCHAR(100) PRIMARY KEY,
    catalog_id VARCHAR(50) REFERENCES catalogs(id),
    name VARCHAR(200),
    year INT,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Events (Day/Session)
CREATE TABLE events (
    id VARCHAR(150) PRIMARY KEY,
    tournament_id VARCHAR(100) REFERENCES tournaments(id),
    name VARCHAR(200),
    day INT,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Files (영상 파일)
CREATE TABLE files (
    id VARCHAR(200) PRIMARY KEY,
    event_id VARCHAR(150) REFERENCES events(id),
    nas_path TEXT NOT NULL,              -- NAS 경로
    filename VARCHAR(500),
    size_bytes BIGINT,
    duration_sec FLOAT,
    resolution VARCHAR(20),
    analysis_status VARCHAR(20) DEFAULT 'pending',
    hands_count INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Hands (핸드 분석 데이터)
CREATE TABLE hands (
    id SERIAL PRIMARY KEY,
    file_id VARCHAR(200) REFERENCES files(id),
    hand_number INT,
    start_sec FLOAT,
    end_sec FLOAT,

    -- PHH Data (JSONB for flexibility)
    phh_data JSONB,

    -- Searchable fields (denormalized)
    winner VARCHAR(100),
    pot_size_bb FLOAT,
    is_all_in BOOLEAN,
    is_showdown BOOLEAN,
    players TEXT[],                      -- Array of player names
    highlight_score FLOAT,
    tags TEXT[],

    created_at TIMESTAMP DEFAULT NOW()
);

-- Indexes for search
CREATE INDEX idx_hands_file ON hands(file_id);
CREATE INDEX idx_hands_winner ON hands(winner);
CREATE INDEX idx_hands_players ON hands USING GIN(players);
CREATE INDEX idx_hands_highlight ON hands(highlight_score DESC);
CREATE INDEX idx_hands_pot ON hands(pot_size_bb DESC);
```

---

## 4. Features

### 4.1 Feature List

| ID | Feature | Priority | Description |
|----|---------|----------|-------------|
| F01 | 영상 브라우징 | P0 | 폴더 구조 탐색 (카탈로그→토너먼트→이벤트→파일) |
| F02 | 영상 스트리밍 | P0 | NAS에서 직접 HLS/DASH 스트리밍 |
| F03 | 핸드 타임라인 | P0 | 영상 하단에 핸드 마커 표시, 클릭 시 점프 |
| F04 | 핸드 검색 | P1 | 플레이어명, 팟크기, 태그로 검색 |
| F05 | 하이라이트 자동 | P1 | AI 분석 기반 하이라이트 핸드 추천 |
| F06 | 플레이어 프로필 | P2 | 플레이어별 통계 및 핸드 모음 |
| F07 | 클립 추출 | P2 | 특정 구간 MP4 추출 다운로드 |
| F08 | 즐겨찾기 | P2 | 핸드/영상 북마크 |
| F09 | 공유 링크 | P3 | 특정 핸드 타임스탬프 링크 공유 |
| F10 | 실시간 분석 | P3 | 새 영상 추가 시 자동 분석 트리거 |

### 4.2 Feature Details

#### F01: 영상 브라우징
```
[홈 화면]
┌─────────────────────────────────────────────────────────────┐
│  PokerVOD                                    🔍 검색        │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  📁 WSOP 2025                                              │
│  ├── Main Event                                            │
│  │   ├── Day 1A (12 videos, 847 hands)                    │
│  │   ├── Day 1B (15 videos, 1,023 hands)                  │
│  │   └── Final Table (3 videos, 127 hands) ⭐             │
│  └── PLO Championship                                      │
│                                                             │
│  📁 WSOP 2024                                              │
│  └── ...                                                   │
│                                                             │
│  ────────────────────────────────────────────────────────  │
│  🔥 최근 하이라이트                                         │
│  [썸네일] Phil Ivey All-in Double Up (Day 7, Hand #42)    │
│  [썸네일] Daniel Negreanu Bluff Catch (Day 5, Hand #89)   │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

#### F02: 영상 스트리밍
```
[영상 재생 화면]
┌─────────────────────────────────────────────────────────────┐
│  ◀ WSOP 2025 > Main Event > Day 7 > Part 1                 │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │                                                     │   │
│  │                  [VIDEO PLAYER]                     │   │
│  │                   1080p / 30fps                     │   │
│  │                                                     │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  ▶ 01:23:45 ━━━━━●━━━━━━━━━━━━━━━━━━━━━━━ 04:00:00        │
│              │  │    │         │      │                    │
│              H1 H2   H15      H28    H42                   │
│              (핸드 마커 - 클릭 시 점프)                      │
│                                                             │
│  ────────────────────────────────────────────────────────  │
│  📋 핸드 목록 (42개)                                        │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ #15 ⭐ 01:23:45 | Phil Ivey wins 125BB | All-in     │   │
│  │ #16    01:26:30 | Daniel folds | Preflop            │   │
│  │ #17    01:28:15 | Showdown | 45BB pot               │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

#### F04: 핸드 검색
```
[검색 화면]
┌─────────────────────────────────────────────────────────────┐
│  🔍 핸드 검색                                               │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  플레이어: [Phil Ivey        ▼]                            │
│  팟 크기:  [100 BB 이상      ▼]                            │
│  상황:    [☑ All-in] [☑ Showdown] [☐ Bluff]               │
│  기간:    [WSOP 2025 전체   ▼]                             │
│                                                             │
│  [검색]                                                     │
│                                                             │
│  ────────────────────────────────────────────────────────  │
│  검색 결과: 23개 핸드                                       │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ [썸네일] WSOP 2025 Day 7 Hand #15                   │   │
│  │          Phil Ivey wins 125BB (All-in, Showdown)    │   │
│  │          AsKs vs QhQd → Board: Qc7h2s4d9c          │   │
│  │          [▶ 재생] [📋 상세]                          │   │
│  ├─────────────────────────────────────────────────────┤   │
│  │ [썸네일] WSOP 2025 Day 5 Hand #89                   │   │
│  │          Phil Ivey wins 180BB (All-in)              │   │
│  │          ...                                        │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 5. API Design

### 5.1 REST API Endpoints

```yaml
# Catalog & Navigation
GET  /api/catalogs                    # 카탈로그 목록
GET  /api/catalogs/{id}/tournaments   # 토너먼트 목록
GET  /api/tournaments/{id}/events     # 이벤트 목록
GET  /api/events/{id}/files           # 파일 목록

# Files & Streaming
GET  /api/files/{id}                  # 파일 메타데이터
GET  /api/files/{id}/stream           # HLS 스트리밍 URL
GET  /api/files/{id}/hands            # 파일의 핸드 목록

# Hands
GET  /api/hands/{id}                  # 핸드 상세
GET  /api/hands/search                # 핸드 검색
    ?player=Phil+Ivey
    &min_pot_bb=100
    &is_all_in=true
    &tournament_id=wsop_2025_main

# Highlights
GET  /api/highlights                  # 하이라이트 핸드 목록
    ?limit=20
    &min_score=0.8

# Players
GET  /api/players                     # 플레이어 목록
GET  /api/players/{name}/hands        # 플레이어의 모든 핸드
GET  /api/players/{name}/stats        # 플레이어 통계

# Analysis
POST /api/files/{id}/analyze          # 파일 분석 트리거
GET  /api/files/{id}/analysis-status  # 분석 상태 확인
```

### 5.2 Streaming Implementation

```python
# Nginx config for NAS streaming
# /etc/nginx/conf.d/pokervod.conf

server {
    listen 80;
    server_name pokervod.local;

    # Video streaming from NAS
    location /stream/ {
        alias /mnt/archive/;

        # Enable byte-range requests for seeking
        add_header Accept-Ranges bytes;

        # CORS for video player
        add_header Access-Control-Allow-Origin *;

        # Caching
        expires 1d;
        add_header Cache-Control "public, immutable";
    }

    # API proxy
    location /api/ {
        proxy_pass http://backend:7000/;
    }

    # Frontend
    location / {
        proxy_pass http://frontend:3000/;
    }
}
```

---

## 6. Data Flow

### 6.1 Analysis Pipeline (로컬 전용)

```
┌─────────────────────────────────────────────────────────────────────┐
│ Step 1: NAS Scan (로컬)                                             │
│ - SMB 마운트된 NAS 폴더 스캔                                         │
│ - 신규/변경 파일 감지                                                │
│ - DB에 파일 메타데이터 등록                                          │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│ Step 2: Video Metadata Extraction (로컬)                            │
│ - FFprobe로 영상 정보 추출 (duration, resolution, codec)            │
│ - 썸네일 생성                                                       │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│ Step 3: Hand Analysis (Gemini API - 유일한 외부 통신)               │
│ - 영상을 Gemini File API에 업로드 (임시)                            │
│ - 핸드 분석 요청                                                    │
│ - 분석 완료 후 Gemini 파일 삭제                                     │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│ Step 4: Save to Local DB                                            │
│ - PostgreSQL에 핸드 데이터 저장                                      │
│ - 검색 인덱스 업데이트                                               │
│ - 하이라이트 점수 계산                                               │
└─────────────────────────────────────────────────────────────────────┘
```

### 6.2 Streaming Flow

```
User Browser                 Nginx                    NAS
     │                         │                       │
     │  GET /stream/2025/...   │                       │
     │ ───────────────────────>│                       │
     │                         │  Read file            │
     │                         │ ─────────────────────>│
     │                         │                       │
     │                         │  File chunks          │
     │                         │ <─────────────────────│
     │  Video stream           │                       │
     │ <───────────────────────│                       │
     │                         │                       │
     │  (Byte-range seek)      │                       │
     │ ───────────────────────>│                       │
     │                         │                       │
```

---

## 7. Tech Stack

### 7.1 Backend
| Component | Technology | Reason |
|-----------|------------|--------|
| API Server | FastAPI (Python) | 기존 코드 재사용, 비동기 지원 |
| Database | PostgreSQL 15 | JSONB 지원, 로컬 성능 |
| Streaming | Nginx | 정적 파일 서빙 최적화 |
| Analysis | Gemini API | 기존 LongVideoAnalyzer 활용 |

### 7.2 Frontend
| Component | Technology | Reason |
|-----------|------------|--------|
| Framework | Next.js 14 | SSR, 라우팅 |
| UI | Tailwind CSS | 빠른 개발 |
| Video Player | Video.js / Plyr | HLS 지원, 커스터마이징 |
| State | React Query | 서버 상태 관리 |

### 7.3 Infrastructure
| Component | Technology | Reason |
|-----------|------------|--------|
| Container | Docker Compose | 간편한 배포 |
| Reverse Proxy | Nginx | 스트리밍 + API |
| Storage | 기존 NAS (SMB) | 추가 비용 없음 |

---

## 8. Security

### 8.1 Access Control
```yaml
# 사내 네트워크 전용 - 외부 접근 차단
Network:
  - 내부 IP 대역만 허용 (192.168.x.x, 10.x.x.x)
  - 방화벽에서 외부 접근 차단
  - VPN 필요 시 VPN 통해서만 접근

Authentication:
  - Phase 1: IP 기반 접근 제어 (사내 네트워크)
  - Phase 2: LDAP/AD 연동 (선택적)
```

### 8.2 Data Protection
```yaml
NAS Access:
  - Read-only 마운트 (쓰기 권한 없음)
  - 서비스 계정으로 접근

Database:
  - 로컬 PostgreSQL (외부 노출 없음)
  - 정기 백업

API Keys:
  - Gemini API Key는 서버에만 저장
  - 클라이언트에 노출되지 않음
```

---

## 9. Deployment

### 9.1 Prerequisites
```bash
# Docker & Docker Compose 설치
# NAS SMB 마운트 가능한 서버

# 환경 변수
GEMINI_API_KEY=xxx
DATABASE_URL=postgresql://pokervod:password@localhost:5432/pokervod
NAS_MOUNT_PATH=/mnt/archive
NAS_HOST=GGPWSOP
NAS_SHARE=docker/GGPNAs/ARCHIVE
NAS_USERNAME=GGP
NAS_PASSWORD=xxx
```

### 9.2 Deployment Steps
```bash
# 1. NAS 마운트
sudo mount -t cifs //GGPWSOP/docker/GGPNAs/ARCHIVE /mnt/archive \
    -o username=GGP,password=xxx,ro

# 2. Docker Compose 실행
docker-compose up -d

# 3. 초기 DB 마이그레이션
docker-compose exec backend python -m alembic upgrade head

# 4. 초기 NAS 스캔
docker-compose exec backend python scripts/scan_nas.py

# 5. 접속 확인
curl http://pokervod.local:3000
```

---

## 10. Milestones

### Phase 1: MVP (2-3 weeks)
- [ ] NAS 스캔 및 파일 목록 DB 저장
- [ ] 기본 영상 스트리밍 (Nginx)
- [ ] 간단한 폴더 브라우징 UI
- [ ] 기존 분석 데이터 마이그레이션

### Phase 2: Core Features (2-3 weeks)
- [ ] 핸드 타임라인 표시
- [ ] 핸드 검색 기능
- [ ] 하이라이트 자동 추출
- [ ] 플레이어 필터링

### Phase 3: Enhancement (2-3 weeks)
- [ ] 플레이어 프로필/통계
- [ ] 클립 추출 기능
- [ ] 즐겨찾기/북마크
- [ ] 공유 링크

### Phase 4: Polish (1-2 weeks)
- [ ] UI/UX 개선
- [ ] 성능 최적화
- [ ] 문서화
- [ ] 사용자 피드백 반영

---

## 11. Risks & Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| NAS 네트워크 병목 | 다수 동시 스트리밍 시 버퍼링 | NGINX SSD 캐싱, HLS 스트리밍 (상세: 섹션 13) |
| Gemini API 비용 | 대량 분석 시 비용 증가 | 필요 시에만 분석, 배치 처리 |
| DB 성능 | 핸드 검색 느림 | PostgreSQL 인덱스 최적화 |
| 보안 | 외부 유출 | 방화벽, 사내망 제한 |

---

## 12. Appendix

### A. Firestore → PostgreSQL 마이그레이션

기존 Firestore 데이터를 로컬 PostgreSQL로 마이그레이션:

```python
# scripts/migrate_firestore_to_postgres.py
async def migrate():
    # 1. Firestore에서 데이터 읽기
    firestore_hands = read_firestore_hands()

    # 2. PostgreSQL에 저장
    for hand in firestore_hands:
        insert_to_postgres(hand)

    # 3. 검증
    verify_migration()
```

### B. 참고 자료
- [Video.js Documentation](https://videojs.com/guides/)
- [Nginx Media Streaming](https://nginx.org/en/docs/http/ngx_http_mp4_module.html)
- [PostgreSQL JSONB](https://www.postgresql.org/docs/current/datatype-json.html)

---

## 13. NAS 병목 현상 해결 방안

### 13.1 문제 분석

**병목 발생 시나리오:**
```
동시 접속자 10명 × 1080p 영상 (~10Mbps) = 100Mbps+
추가로 Seek 동작 시 랜덤 I/O 발생 → NAS HDD 디스크 병목
```

**주요 병목 지점:**
1. **네트워크**: NAS ↔ App Server 구간
2. **디스크 I/O**: NAS HDD의 랜덤 읽기 성능
3. **프로토콜 오버헤드**: SMB/NFS 메타데이터 처리

### 13.2 Solution 1: NGINX Proxy Cache (SSD 티어링) ⭐ 추천

App Server의 SSD에 자주 재생되는 영상을 캐싱합니다.

```
┌─────────────┐     ┌─────────────────────────────────┐     ┌─────────┐
│   Browser   │────▶│  NGINX (SSD Cache Layer)        │────▶│   NAS   │
│             │     │  /mnt/ssd/cache (500GB~1TB)     │     │  (HDD)  │
└─────────────┘     └─────────────────────────────────┘     └─────────┘
                              │
                              ▼
                    Cache HIT → SSD에서 직접 서빙
                    Cache MISS → NAS에서 읽고 캐싱
```

**NGINX 설정:**
```nginx
# 캐시 경로 설정 (SSD)
proxy_cache_path /mnt/ssd/cache levels=1:2 keys_zone=video_cache:100m
                 max_size=500g inactive=7d use_temp_path=off;

# Byte-Range 캐싱 (Seek 지원)
slice 1m;
proxy_cache_key $uri$is_args$args$slice_range;
proxy_set_header Range $slice_range;
proxy_cache_valid 200 206 7d;

# 캐시 설정
location /stream/ {
    proxy_pass http://nas_backend/;
    proxy_cache video_cache;

    # Thundering Herd 방지
    proxy_cache_lock on;
    proxy_cache_lock_timeout 5s;
    proxy_cache_background_update on;
    proxy_cache_use_stale updating;

    # 대역폭 제한 (선택적)
    limit_rate_after 10m;
    limit_rate 2m;
}
```

### 13.3 Solution 2: HLS Adaptive Streaming (nginx-vod-module)

MP4를 실시간으로 HLS 세그먼트로 변환하여 적응형 비트레이트를 지원합니다.

```yaml
services:
  nginx-vod:
    image: kaltura/nginx-vod-module
    volumes:
      - //GGPWSOP/docker/GGPNAs/ARCHIVE:/mnt/archive:ro
      - ./cache:/var/cache/nginx
    ports:
      - "80:80"
```

**장점:**
- 적응형 비트레이트: 네트워크 상황에 따라 품질 자동 조절
- Seek 최적화: 6초 단위 세그먼트로 빠른 탐색
- 캐싱 효율: 세그먼트 단위 캐싱 가능

### 13.4 Solution 3: Tiered Storage (Hot/Cold)

최근/인기 영상은 SSD에, 나머지는 NAS에 저장합니다.

| Tier | Storage | 조건 |
|------|---------|------|
| **HOT** | SSD 1TB | 최근 7일 + 조회수 Top 100 |
| **COLD** | NAS 1PB | 나머지 전체 아카이브 |

**자동 티어링 로직:**
```python
def auto_tier_video(file_id: str):
    stats = get_video_stats(file_id)

    # HOT 조건: 최근 7일 내 3회 이상 재생
    is_hot = (
        stats['last_played'] > now() - timedelta(days=7) and
        stats['play_count_7d'] >= 3
    )

    if is_hot and not is_on_ssd(file_id):
        copy_to_ssd(file_id)  # NAS → SSD 복사
    elif not is_hot and is_on_ssd(file_id):
        remove_from_ssd(file_id)  # SSD에서 삭제 (NAS 유지)
```

### 13.5 Solution 4: SMB → NFS 프로토콜 변경

Linux 기반 서버(Docker)에서는 NFS가 더 효율적입니다.

| 프로토콜 | 대용량 순차 읽기 | 소용량 랜덤 읽기 |
|---------|-----------------|-----------------|
| SMB3 | 90-100 Mbps | 느림 |
| NFS v4.2 | 90-100 Mbps | 빠름 |

**NFS 마운트 최적화:**
```bash
mount -t nfs4 GGPWSOP:/archive /mnt/archive \
    -o rsize=1048576,wsize=1048576,hard,intr,noatime
```

### 13.6 추천 아키텍처

**Phase 1 MVP: NGINX Cache + Slice**
```
┌─────────────────────────────────────────────────────────────────────┐
│                         App Server                                   │
├─────────────────────────────────────────────────────────────────────┤
│  ┌───────────────────────────────────────────────────────────────┐ │
│  │                    NGINX                                       │ │
│  │  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐        │ │
│  │  │ SSD Cache   │    │ Slice 1MB   │    │ Byte-Range  │        │ │
│  │  │ 500GB       │    │ Segments    │    │ Support     │        │ │
│  │  └─────────────┘    └─────────────┘    └─────────────┘        │ │
│  └───────────────────────────────────────────────────────────────┘ │
│                              │                                      │
│                              ▼                                      │
│                    ┌─────────────────┐                             │
│                    │ NAS (SMB/NFS)   │                             │
│                    │ Read-only Mount │                             │
│                    └─────────────────┘                             │
└─────────────────────────────────────────────────────────────────────┘
```

**Phase 2: HLS + Tiered Storage**
```
┌─────────────────────────────────────────────────────────────────────┐
│  ┌───────────────────────────────────────────────────────────────┐ │
│  │                 nginx-vod-module                               │ │
│  │  - HLS Adaptive Streaming                                      │ │
│  │  - Multi-bitrate support                                       │ │
│  │  - Segment caching                                             │ │
│  └───────────────────────────────────────────────────────────────┘ │
│                              │                                      │
│              ┌───────────────┴───────────────┐                     │
│              ▼                               ▼                     │
│     ┌─────────────────┐            ┌─────────────────┐            │
│     │   SSD (HOT)     │            │   NAS (COLD)    │            │
│     │   1TB           │            │   1PB           │            │
│     │   Popular       │            │   Archive       │            │
│     └─────────────────┘            └─────────────────┘            │
└─────────────────────────────────────────────────────────────────────┘
```

### 13.7 예상 성능 개선

| 시나리오 | 개선 전 | 개선 후 |
|---------|--------|--------|
| 첫 재생 (Cache Miss) | 3-5초 버퍼링 | 1-2초 |
| 재생 중 Seek | 2-3초 대기 | 즉시 (<0.5초) |
| 동시 접속자 (같은 영상) | 5명 | 20명+ |
| 동시 접속자 (다른 영상) | 5명 | 10명 |

### 13.8 참고 자료

- [NGINX Byte-Range Caching](https://blog.nginx.org/blog/smart-efficient-byte-range-caching-nginx)
- [NGINX Cache Placement Strategies](https://blog.nginx.org/blog/cache-placement-strategies-nginx-plus)
- [kaltura/nginx-vod-module](https://github.com/kaltura/nginx-vod-module)
- [NFS vs SMB Performance](https://blog.ja-ke.tech/2019/08/27/nas-performance-sshfs-nfs-smb.html)
- [Jellyfin Hardware Selection](https://jellyfin.org/docs/general/administration/hardware-selection/)

---

## 14. 대형 스트리밍 서비스 기술 적용

### 14.1 Netflix Open Connect 아키텍처 적용

Netflix는 전용 CDN (Open Connect)을 구축하여 95%의 트래픽을 ISP 내 엣지 서버에서 직접 서빙합니다.

**사내망 적용 방안:**
| Netflix 방식 | 사내망 적용 |
|-------------|------------|
| Open Connect Appliance (OCA) | App Server SSD Cache |
| ISP 엣지 서버 | Nginx Proxy Cache |
| 인기 콘텐츠 Pre-fill | 조회수 Top 100 SSD 선적재 |

### 14.2 YouTube ABR (Adaptive Bitrate Streaming) 적용

YouTube는 **Multi-Bitrate Ladder + Chunked Encoding**으로 네트워크 상황에 따른 품질 자동 조절을 제공합니다.

**사전 인코딩 파이프라인:**
```bash
# FFmpeg 멀티 비트레이트 HLS 생성
ffmpeg -i input.mp4 \
  -filter_complex "[0:v]split=3[v1][v2][v3]; \
    [v1]scale=640:360[v360]; \
    [v2]scale=1280:720[v720]; \
    [v3]scale=1920:1080[v1080]" \
  -map "[v360]" -c:v:0 libx264 -b:v:0 800k \
  -map "[v720]" -c:v:1 libx264 -b:v:1 2500k \
  -map "[v1080]" -c:v:2 libx264 -b:v:2 5000k \
  -map 0:a -c:a aac -b:a 128k \
  -var_stream_map "v:0,a:0 v:1,a:1 v:2,a:2" \
  -master_pl_name master.m3u8 \
  -f hls -hls_time 6 -hls_playlist_type vod \
  stream_%v.m3u8
```

### 14.3 오픈소스 미디어 서버 옵션

#### Option A: Jellyfin (빠른 MVP) ✅

```yaml
services:
  jellyfin:
    image: jellyfin/jellyfin:latest
    volumes:
      - //GGPWSOP/docker/GGPNAs/ARCHIVE:/media:ro
      - ./config:/config
      - ./cache:/cache
    devices:
      - /dev/dri:/dev/dri  # Intel QSV 하드웨어 가속
    ports:
      - "8096:8096"
```

**장점:** UI 완성도, HLS 내장, 하드웨어 트랜스코딩, NAS 직접 마운트

#### Option B: OvenMediaEngine (고성능)

```yaml
services:
  ovenmediaengine:
    image: airensoft/ovenmediaengine:latest
    ports:
      - "1935:1935"   # RTMP
      - "3333:3333"   # WebRTC
      - "8080:8080"   # LLHLS
    volumes:
      - ./config:/config
      - //GGPWSOP/docker/GGPNAs/ARCHIVE:/mnt/archive:ro
```

**장점:** 2-3초 레이턴시 (LLHLS), ABR 내장, REST API, DVR 기능

#### Option C: nginx-vod-module + Pre-encode (최적) ⭐

**1단계: 배치 인코딩 (야간 작업)**
```bash
for video in /mnt/archive/*.mp4; do
  ffmpeg -i "$video" \
    -c:v libx264 -preset slow -crf 23 \
    -c:a aac -b:a 128k \
    -movflags +faststart \
    "${video%.mp4}_encoded.mp4"
done
```

**2단계: nginx-vod-module 온디맨드 HLS**
```nginx
location /hls/ {
    vod hls;
    vod_mode local;
    vod_align_segments_to_key_frames on;
    alias /mnt/archive/;
}
```

### 14.4 솔루션 비교

| 솔루션 | 설정 복잡도 | 성능 | 기능 | 추천 단계 |
|--------|------------|------|------|----------|
| Jellyfin | 낮음 | 중간 | UI 완성 | Phase 1 MVP |
| OvenMediaEngine | 중간 | 높음 | 저지연 ABR | 고성능 필요 시 |
| nginx-vod + Pre-encode | 높음 | 최고 | 완전 제어 | Phase 2 최적화 |

### 14.5 참고 자료

- [Netflix Open Connect](https://openconnect.netflix.com/)
- [Netflix Architecture Deep Dive](https://medium.com/@hjain5164/inside-netflixs-video-streaming-delivery-architecture-e2c848e98a85)
- [YouTube ABR Streaming](https://dev.to/wittedtech-by-harshit/unveiling-the-backbone-of-youtube-live-streaming)
- [OvenMediaEngine GitHub](https://github.com/AirenSoft/OvenMediaEngine)
- [Multi-Bitrate HLS with FFmpeg](https://medium.com/@peer5/creating-a-production-ready-multi-bitrate-hls-vod-stream-dff1e2f1612c)

---

## 15. P2P 분산 스트리밍 (접속 장비 부하 분산)

### 15.1 개념

시청자의 장비가 직접 콘텐츠 배포 노드 역할을 하여 **서버 부하를 최대 90% 절감**하는 기술입니다.

```
[기존 방식]                        [P2P 방식]
     ┌───────┐                       ┌───────┐
     │ Server│                       │ Server│ ← 부하 90% 감소
     └───┬───┘                       └───┬───┘
   ┌─────┼─────┐                   ┌─────┴─────┐
   │     │     │                   │           │
   ▼     ▼     ▼                   ▼           ▼
  [A]   [B]   [C]                [A] ◄──────► [B] ← 피어 간 공유
                                   └─────┬─────┘
                                         ▼
                                        [C]
```

### 15.2 P2P Media Loader (오픈소스) ⭐ 강력 추천

**완전 무료, 오픈소스, 서버 불필요**

```javascript
// Video.js + P2P Media Loader 연동
import Hls from "hls.js";
import { HlsJsP2PEngine } from "p2p-media-loader-hlsjs";

const engine = new HlsJsP2PEngine();
const hls = new Hls({ loader: engine.createLoaderClass() });

hls.loadSource("https://pokervod.local/hls/video.m3u8");
hls.attachMedia(document.getElementById("video"));

// P2P 통계 모니터링
engine.on("peer_connect", (peer) => console.log("Peer:", peer.id));
engine.on("segment_loaded", (seg, peerId) => {
  console.log(peerId ? `P2P: ${peerId}` : "Server");
});
```

**특징:**
- WebRTC 기반 브라우저 P2P (플러그인 불필요)
- HLS/DASH 적응형 스트리밍 지원
- 서버 설치 불필요 (Public Tracker 사용)
- 1,000~2,000 동시 시청자까지 무료 운영 가능

### 15.3 Enterprise eCDN 기술 비교

| 기술 | 설명 | 대역폭 절감 | 적합 상황 |
|------|------|-----------|----------|
| **Multicast** | 하나의 스트림을 모든 장비에 동시 전송 | 99% | 대규모 라이브 |
| **P2P Mesh** | 시청자 간 세그먼트 공유 | 90% | VOD + 라이브 |
| **Edge Caching** | 네트워크 엣지에 캐시 서버 | 70% | VOD |

### 15.4 Private Tracker 설정 (선택적)

사내망 전용 P2P 네트워크:

```yaml
services:
  # WebTorrent Tracker (P2P 피어 발견용)
  tracker:
    image: nicholaschum/webtorrent-tracker
    ports:
      - "8000:8000"
    environment:
      - TRUST_PROXY=true
```

```javascript
// Private Tracker 연결
const engine = new HlsJsP2PEngine({
  core: {
    trackerAnnounce: ["wss://tracker.pokervod.local:8000"]
  }
});
```

### 15.5 예상 효과

| 시나리오 | 서버 부하 | P2P 적용 후 |
|---------|----------|------------|
| 10명이 같은 영상 시청 | 100% (10스트림) | 10~20% |
| 20명이 같은 영상 시청 | 200% (불가) | 15~25% |
| 50명이 다른 영상 시청 | 500% (불가) | 100~150% |

**핵심**: 같은 영상을 보는 사람이 많을수록 효율 극대화!

### 15.6 참고 자료

- [P2P Media Loader](https://github.com/Novage/p2p-media-loader)
- [CDNBye P2P Engine](https://github.com/cdnbye/hlsjs-p2p-engine)
- [PeerTube P2P](https://joinpeertube.org/)
- [Microsoft eCDN](https://learn.microsoft.com/en-us/ecdn/intro)

---

## 16. 최종 아키텍처 요약

### 16.1 권장 기술 스택

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         PokerVOD 최종 아키텍처                               │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────┐     ┌─────────────────────────────────────────────────┐   │
│  │             │     │              App Server (Docker)                 │   │
│  │   NAS       │     │  ┌─────────────────────────────────────────┐    │   │
│  │   (1PB)     │────▶│  │           Nginx                         │    │   │
│  │             │     │  │  ┌───────────┐  ┌───────────────────┐   │    │   │
│  │ SMB/NFS    │     │  │  │ SSD Cache │  │ nginx-vod-module  │   │    │   │
│  │             │     │  │  │  500GB    │  │ (HLS on-the-fly)  │   │    │   │
│  └─────────────┘     │  │  └───────────┘  └───────────────────┘   │    │   │
│                      │  └─────────────────────────────────────────┘    │   │
│                      │                      │                          │   │
│                      │  ┌──────────────────┴────────────────────┐     │   │
│                      │  │           FastAPI Backend              │     │   │
│                      │  │  - 핸드 분석 API                       │     │   │
│                      │  │  - 검색/필터링                         │     │   │
│                      │  │  - Gemini 연동 (분석 시에만)           │     │   │
│                      │  └───────────────────────────────────────┘     │   │
│                      │                      │                          │   │
│                      │  ┌───────────────────┴───────────────────┐     │   │
│                      │  │         PostgreSQL (로컬)              │     │   │
│                      │  │  - 영상 메타데이터                     │     │   │
│                      │  │  - 핸드 분석 결과 (PHH)                │     │   │
│                      │  │  - 검색 인덱스                         │     │   │
│                      │  └───────────────────────────────────────┘     │   │
│                      └─────────────────────────────────────────────────┘   │
│                                          │                                  │
│                                          ▼                                  │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                    Frontend (Next.js + Video.js)                     │   │
│  │  ┌─────────────────────────────────────────────────────────────┐    │   │
│  │  │  P2P Media Loader (WebRTC)                                   │    │   │
│  │  │  - 시청자 간 HLS 세그먼트 공유                               │    │   │
│  │  │  - 서버 부하 90% 감소                                        │    │   │
│  │  └─────────────────────────────────────────────────────────────┘    │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                          │                                  │
│              ┌───────────────────────────┼───────────────────────┐         │
│              ▼                           ▼                       ▼         │
│         [Desktop]                   [Laptop]                 [Tablet]      │
│              │◄──────────────────────────┼─────────────────────►│          │
│              └───────────── P2P Mesh Network ──────────────────┘          │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 16.2 기술 선택 근거

| 레이어 | 기술 | 선택 이유 |
|--------|------|----------|
| **스트리밍** | nginx-vod-module | MP4→HLS 온디맨드 변환, 캐싱 효율 |
| **캐싱** | Nginx SSD Cache | Seek 최적화, 인기 영상 선적재 |
| **P2P** | P2P Media Loader | 오픈소스, 서버 불필요, 90% 부하 감소 |
| **DB** | PostgreSQL | JSONB 지원, 로컬 성능, 검색 인덱스 |
| **Frontend** | Next.js + Video.js | SSR, HLS 지원, 커스터마이징 |

### 16.3 구현 로드맵

```
POC (1주)           MVP (2-3주)           Production (2-3주)
    │                    │                      │
    ▼                    ▼                      ▼
┌────────┐          ┌────────┐           ┌────────────┐
│Jellyfin│    →     │ Custom │     →     │ Full Stack │
│ 검증   │          │  UI    │           │ + P2P      │
└────────┘          └────────┘           └────────────┘
    │                    │                      │
    ├─ NAS 스트리밍      ├─ 핸드 타임라인       ├─ P2P Media Loader
    ├─ HLS 재생         ├─ 검색 기능           ├─ Private Tracker
    └─ 기본 UI          └─ PostgreSQL          └─ 성능 최적화
```
