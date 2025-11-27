# PokerVOD MVP

> Netflix + YouTube 스타일 사내 포커 영상 스트리밍 플랫폼

## 개요

PokerVOD는 NAS 기반 포커 영상 아카이브를 Netflix/YouTube 스타일의 OTT 플랫폼으로 제공하는 MVP입니다.

### 핵심 기능

- **Netflix 스타일 홈페이지**: 토너먼트별 캐러셀 Row, 히어로 배너, 호버 프리뷰
- **YouTube 스타일 검색**: 플레이어/핸드타입/팟크기 필터링 + 자동완성
- **HLS 스트리밍**: nginx-vod-module 기반 적응형 비트레이트
- **핸드 타임라인**: 영상 하단 핸드 마커로 빠른 점프
- **Video.js 플레이어**: 커스텀 컨트롤 + 핸드 정보 표시

---

## 아키텍처

```
┌─────────────────────────────────────────────────────────────────┐
│                     Docker Compose Stack                         │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │ NGINX (Reverse Proxy + HLS)                                │ │
│  │  - nginx-vod-module (MP4 → HLS)                            │ │
│  │  - SSD Cache Layer                                         │ │
│  │  - Port 80                                                 │ │
│  └──────────────────────┬────────────────────────────────────┘ │
│                         │                                       │
│         ┌───────────────┴───────────────┐                      │
│         ▼                               ▼                      │
│  ┌─────────────────┐          ┌─────────────────┐             │
│  │ FastAPI Backend │          │ React Frontend  │             │
│  │  - Port 7000    │          │  - Vite + TS    │             │
│  │  - NAS Scan     │          │  - Tailwind CSS │             │
│  │  - Hand Analysis│          │  - Video.js     │             │
│  └────────┬────────┘          └─────────────────┘             │
│           │                                                    │
│           ▼                                                    │
│  ┌─────────────────┐                                          │
│  │   PostgreSQL    │                                          │
│  │  - Videos       │                                          │
│  │  - Hands (PHH)  │                                          │
│  └─────────────────┘                                          │
│           │                                                    │
│           ▼                                                    │
│  ┌─────────────────┐                                          │
│  │   NAS (GGPWSOP) │                                          │
│  │  - SMB/NFS Mount│                                          │
│  │  - Read-only    │                                          │
│  └─────────────────┘                                          │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## 프로젝트 구조

```
pokervod/
├── docker-compose.mvp.yml         # MVP 전체 스택
├── pokervod-api/                  # FastAPI Backend
│   ├── app/
│   │   ├── main.py               # 엔트리포인트
│   │   ├── routers/              # API 라우터
│   │   │   ├── files.py          # 파일 목록 API
│   │   │   ├── hands.py          # 핸드 데이터 API
│   │   │   └── search.py         # 검색 API
│   │   ├── models/               # SQLAlchemy 모델
│   │   │   ├── video.py
│   │   │   └── hand.py
│   │   ├── services/             # 비즈니스 로직
│   │   │   ├── nas_scanner.py    # NAS 폴더 스캔
│   │   │   └── hand_analyzer.py  # 핸드 분석
│   │   └── database.py           # DB 연결
│   ├── Dockerfile
│   └── requirements.txt
│
├── pokervod-frontend/             # React Frontend
│   ├── src/
│   │   ├── pages/
│   │   │   ├── HomePage.tsx      # 홈 (캐러셀)
│   │   │   ├── SearchPage.tsx    # 검색 결과
│   │   │   └── PlayerPage.tsx    # 영상 재생
│   │   ├── components/
│   │   │   ├── home/
│   │   │   │   ├── HeroBanner.tsx
│   │   │   │   ├── CarouselRow.tsx
│   │   │   │   └── VideoCard.tsx
│   │   │   ├── search/
│   │   │   │   ├── SearchBar.tsx
│   │   │   │   ├── FilterPanel.tsx
│   │   │   │   └── SearchResult.tsx
│   │   │   ├── player/
│   │   │   │   ├── VideoPlayer.tsx
│   │   │   │   ├── HandTimeline.tsx
│   │   │   │   └── HandList.tsx
│   │   │   └── layout/
│   │   │       ├── Header.tsx
│   │   │       └── Sidebar.tsx
│   │   ├── services/
│   │   │   └── api.ts            # API 클라이언트
│   │   ├── types/
│   │   │   └── index.ts          # TypeScript 타입
│   │   └── styles/
│   │       └── theme.ts          # Dark Theme
│   ├── Dockerfile
│   └── package.json
│
├── nginx/
│   ├── nginx.conf                # NGINX 메인 설정
│   └── vod.conf                  # HLS 설정
│
└── db/
    └── init.sql                  # PostgreSQL 초기 스키마
```

---

## 빠른 시작

### 1. 전제 조건

```bash
# 필수
- Docker Desktop (Windows/Mac) 또는 Docker Engine (Linux)
- Docker Compose v2.0+
- NAS 접근 권한 (GGPWSOP)

# 선택 (개발용)
- Node.js 18+
- Python 3.11+
- PostgreSQL 15+
```

### 2. 환경 변수 설정

```bash
# .env.mvp 파일 생성
cat > .env.mvp <<EOF
# PostgreSQL
DB_PASSWORD=your_secure_password

# NAS 마운트
NAS_HOST=GGPWSOP
NAS_SHARE=docker/GGPNAs/ARCHIVE
NAS_USER=your_username
NAS_PASS=your_password

# Gemini API (핸드 분석용)
GEMINI_API_KEY=your_gemini_api_key
EOF
```

### 3. Docker Compose 실행

```bash
# 전체 스택 시작
docker-compose -f docker-compose.mvp.yml up -d

# 로그 확인
docker-compose -f docker-compose.mvp.yml logs -f

# 서비스 상태 확인
docker-compose -f docker-compose.mvp.yml ps
```

### 4. 접속

```
Frontend:  http://localhost:3000
Backend:   http://localhost:7000/docs (Swagger UI)
PostgreSQL: localhost:5432 (pokervod / your_password)
```

---

## 개발 환경 설정

### Backend (FastAPI)

```bash
cd pokervod-api

# 가상환경 생성
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 의존성 설치
pip install -r requirements.txt

# 로컬 실행 (PostgreSQL 필요)
export DATABASE_URL=postgresql://pokervod:password@localhost:5432/pokervod
export NAS_MOUNT_PATH=/mnt/archive
uvicorn main:app --reload --port 7000
```

**주요 엔드포인트**:
- `GET /api/files?path=/` - NAS 폴더 목록
- `GET /api/files/{file_id}` - 파일 상세 + 핸드 목록
- `POST /api/files/{file_id}/analyze` - 핸드 분석 트리거
- `GET /api/search?q=Phil+Ivey` - 검색
- `GET /api/hands?file_id=xxx` - 핸드 목록

### Frontend (React + Vite)

```bash
cd pokervod-frontend

# 의존성 설치
npm install

# 개발 서버 실행
npm run dev  # http://localhost:5173

# 빌드
npm run build

# 프리뷰 (프로덕션 빌드 테스트)
npm run preview
```

**주요 라이브러리**:
- `video.js` - 비디오 플레이어
- `axios` - HTTP 클라이언트
- `@tanstack/react-query` - 서버 상태 관리
- `tailwindcss` - 스타일링
- `react-router-dom` - 라우팅

---

## 서비스 구성

### 1. NGINX (Reverse Proxy + HLS)

**역할**:
- MP4 → HLS 실시간 변환 (nginx-vod-module)
- SSD 캐시 레이어 (자주 재생되는 영상)
- Backend/Frontend 프록시

**설정**: `nginx/vod.conf`

```nginx
location /hls/ {
    vod hls;
    vod_mode local;
    vod_segment_duration 6000;  # 6초
    alias /mnt/archive/;
}
```

### 2. FastAPI Backend

**역할**:
- NAS 폴더 스캔 및 메타데이터 추출
- 핸드 분석 (Gemini API 연동)
- 검색 API (PostgreSQL Full-Text Search)
- RESTful API 제공

**기술 스택**:
- FastAPI (Python 3.11)
- SQLAlchemy 2.0
- PostgreSQL 15
- Gemini API

### 3. React Frontend

**역할**:
- Netflix/YouTube 스타일 UI
- Video.js 플레이어 + 핸드 타임라인
- 검색 + 필터링
- 반응형 디자인 (Tailwind CSS)

**기술 스택**:
- React 18
- TypeScript 5
- Vite 5
- Tailwind CSS 3
- Video.js 8

### 4. PostgreSQL

**스키마**:

```sql
-- 영상 메타데이터
CREATE TABLE videos (
    id VARCHAR(200) PRIMARY KEY,
    nas_path TEXT NOT NULL UNIQUE,
    filename VARCHAR(500),
    folder_path TEXT,
    duration_sec FLOAT,
    resolution VARCHAR(20),
    hands_count INT DEFAULT 0,
    analysis_status VARCHAR(20) DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT NOW()
);

-- 핸드 데이터 (PHH v3.0)
CREATE TABLE hands (
    id VARCHAR(200) PRIMARY KEY,
    video_id VARCHAR(200) REFERENCES videos(id) ON DELETE CASCADE,
    hand_number INT NOT NULL,
    start_sec FLOAT NOT NULL,
    end_sec FLOAT NOT NULL,
    winner VARCHAR(100),
    pot_size_bb FLOAT,
    is_all_in BOOLEAN DEFAULT FALSE,
    is_highlight BOOLEAN DEFAULT FALSE,
    phh_data JSONB,  -- PHH Standard 전체 데이터
    created_at TIMESTAMP DEFAULT NOW()
);

-- 인덱스
CREATE INDEX idx_hands_video ON hands(video_id);
CREATE INDEX idx_hands_winner ON hands(winner);
CREATE INDEX idx_hands_highlight ON hands(is_highlight DESC);
```

---

## API 사용 예시

### 1. NAS 폴더 목록 조회

```bash
curl http://localhost/api/files?path=/WSOP2024
```

**응답**:
```json
{
  "path": "/WSOP2024",
  "folders": [
    {"name": "Day1A", "file_count": 12},
    {"name": "Day1B", "file_count": 15}
  ],
  "files": [
    {
      "id": "wsop2024_day1a_table1",
      "filename": "WSOP2024_Day1A_Table1.mp4",
      "duration_sec": 7200,
      "hands_count": 145,
      "thumbnail": "/thumbnails/wsop2024_day1a_table1.jpg"
    }
  ]
}
```

### 2. 파일 상세 + 핸드 목록

```bash
curl http://localhost/api/files/wsop2024_day1a_table1
```

**응답**:
```json
{
  "file": {
    "id": "wsop2024_day1a_table1",
    "filename": "WSOP2024_Day1A_Table1.mp4",
    "duration_sec": 7200,
    "stream_url": "/hls/WSOP2024/Day1A/Table1.mp4/master.m3u8"
  },
  "hands": [
    {
      "id": "hand_001",
      "hand_number": 1,
      "start_sec": 120.5,
      "end_sec": 185.2,
      "winner": "Phil Ivey",
      "pot_size_bb": 120,
      "is_all_in": false,
      "is_highlight": true
    }
  ]
}
```

### 3. 검색

```bash
curl "http://localhost/api/search?q=Phil+Ivey&hand_type=bluff&min_pot_bb=100"
```

**응답**:
```json
{
  "total": 47,
  "results": [
    {
      "video_id": "wsop2024_day3_table2",
      "hand_number": 127,
      "start_sec": 3420,
      "winner": "Phil Ivey",
      "pot_size_bb": 450,
      "description": "Phil Ivey 역대급 블러프",
      "thumbnail": "/thumbnails/hand_wsop2024_127.jpg"
    }
  ]
}
```

---

## UI/UX 디자인

### 컬러 스키마 (Dark Theme)

```css
:root {
  --bg-primary: #141414;      /* Netflix Black */
  --bg-secondary: #1f1f1f;    /* Card Background */
  --bg-hover: #2a2a2a;        /* Hover State */

  --text-primary: #ffffff;    /* Main Text */
  --text-secondary: #b3b3b3;  /* Sub Text */
  --text-muted: #808080;      /* Disabled Text */

  --accent-red: #e50914;      /* Netflix Red */
  --accent-gold: #ffd700;     /* Poker Gold */
  --accent-green: #46d369;    /* Success/Win */
  --accent-blue: #0080ff;     /* Links/Buttons */
}
```

### 주요 UI 컴포넌트

| 컴포넌트 | 스타일 참조 | 파일 경로 |
|---------|------------|----------|
| 히어로 배너 | Netflix | `components/home/HeroBanner.tsx` |
| 캐러셀 Row | Netflix | `components/home/CarouselRow.tsx` |
| 검색 바 | YouTube | `components/search/SearchBar.tsx` |
| 필터 패널 | YouTube | `components/search/FilterPanel.tsx` |
| 비디오 카드 | Netflix | `components/home/VideoCard.tsx` |
| 비디오 플레이어 | Custom | `components/player/VideoPlayer.tsx` |
| 핸드 타임라인 | Custom | `components/player/HandTimeline.tsx` |

---

## 트러블슈팅

### NAS 마운트 실패

**문제**: Docker 컨테이너에서 NAS 경로 접근 불가

**해결**:
```bash
# Windows: Docker Desktop > Settings > Resources > File Sharing
# 네트워크 드라이브 \\GGPWSOP\docker\GGPNAs\ARCHIVE 추가

# Linux: /etc/fstab 설정
//GGPWSOP/docker/GGPNAs/ARCHIVE /mnt/archive cifs \
  username=USERNAME,password=PASSWORD,ro 0 0
```

### PostgreSQL 연결 실패

**문제**: `FATAL: password authentication failed`

**해결**:
```bash
# .env.mvp 파일에서 DB_PASSWORD 확인
cat .env.mvp | grep DB_PASSWORD

# 컨테이너 재시작
docker-compose -f docker-compose.mvp.yml restart db
```

### HLS 스트리밍 오류

**문제**: 영상 재생 시 404 에러

**해결**:
```bash
# NGINX 로그 확인
docker-compose -f docker-compose.mvp.yml logs nginx

# 볼륨 마운트 확인
docker exec pokervod-nginx ls /mnt/archive

# nginx-vod-module 설정 검증
docker exec pokervod-nginx nginx -t
```

### Frontend CORS 에러

**문제**: `Access-Control-Allow-Origin` 에러

**해결**:
```nginx
# nginx/nginx.conf에 CORS 헤더 추가
add_header Access-Control-Allow-Origin *;
add_header Access-Control-Allow-Methods 'GET, OPTIONS';
```

---

## 성능 최적화

### SSD 캐시 설정

```nginx
# nginx/vod.conf
proxy_cache_path /var/cache/nginx levels=1:2
    keys_zone=video_cache:100m
    max_size=500g
    inactive=7d;

location /cached/ {
    proxy_pass http://localhost/hls/;
    proxy_cache video_cache;
    proxy_cache_valid 200 7d;
}
```

### PostgreSQL Full-Text Search

```sql
-- 검색 성능 향상
CREATE INDEX idx_videos_fulltext ON videos USING gin(to_tsvector('english', filename));
CREATE INDEX idx_hands_fulltext ON hands USING gin(to_tsvector('english', winner));
```

### React 코드 스플리팅

```tsx
// pages/index.tsx
const HomePage = lazy(() => import('./pages/HomePage'));
const SearchPage = lazy(() => import('./pages/SearchPage'));
const PlayerPage = lazy(() => import('./pages/PlayerPage'));
```

---

## 개발 일정

### Week 1: 인프라 + Backend
- [x] Issue #18: Docker Compose 인프라 구축
- [ ] Issue #19: FastAPI Backend API 구현
- [ ] Issue #23: PostgreSQL 스키마 및 마이그레이션
- [ ] Issue #24: nginx-vod-module HLS 스트리밍 설정

### Week 2: Frontend
- [ ] Issue #20: Netflix 스타일 홈페이지 UI
- [ ] Issue #21: YouTube 스타일 검색 엔진
- [ ] Issue #22: Video.js 플레이어 + 핸드 타임라인

### Week 3: 통합 및 배포
- [ ] Issue #25: 통합 테스트 및 배포
- [ ] 성능 최적화
- [ ] 문서화

---

## 참조

### 문서
- PRD: `tasks/prds/PRD-0003-MVP.md`
- POC: `tasks/prds/PRD-0003-POC.md`
- NAS 최적화: `issue_13_nas_optimization.md`

### GitHub Issues
- #13: PokerVOD 플랫폼 (Parent Issue)
- #18-25: MVP 구현 이슈 (8개)
- #14-17: POC 검증 이슈 (4개)

### 외부 참조
- [nginx-vod-module](https://github.com/kaltura/nginx-vod-module)
- [Video.js](https://videojs.com/)
- [FastAPI](https://fastapi.tiangolo.com/)
- [Tailwind CSS](https://tailwindcss.com/)
- [PostgreSQL Full-Text Search](https://www.postgresql.org/docs/current/textsearch.html)

---

## 라이선스

Internal Use Only - GGPoker
