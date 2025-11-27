# MVP-0003: PokerVOD 최소 기능 제품

## 1. 개요

### 1.1 목적
사용자가 **실제로 사용할 수 있는 최소 기능**의 포커 영상 스트리밍 플랫폼을 구축합니다.

### 1.2 기간
**2-3주** (POC 완료 후)

### 1.3 전제 조건
- POC 성공 (NAS 스트리밍 검증 완료)
- Docker 환경 구축 완료
- NAS 접근 권한 확보

---

## 2. MVP 범위

### 2.1 Core Features (필수)

| ID | 기능 | 우선순위 | 설명 |
|----|------|----------|------|
| M01 | 홈페이지 (Netflix 스타일) | P0 | 히어로 배너 + 토너먼트별 캐러셀 Row |
| M02 | HLS 스트리밍 | P0 | nginx-vod-module 기반 |
| M03 | 핸드 타임라인 | P0 | 영상 하단 핸드 마커 표시 |
| M04 | **고급 검색 엔진** | P0 | 플레이어/핸드타입/팟크기 필터링 + 자동완성 |
| M05 | 핸드 점프 | P1 | 마커 클릭 시 해당 시간 이동 |
| M06 | 검색 결과 페이지 | P1 | YouTube 스타일 필터 + 페이지네이션 |
| M07 | 썸네일 호버 프리뷰 | P1 | Netflix 스타일 확대 + 상세 정보 |
| M08 | 최근 시청/이어보기 | P2 | 시청 기록 기반 진행률 표시 |

### 2.2 Out of Scope (MVP 제외)

- P2P 스트리밍 (Production에서 적용)
- 하이라이트 자동 추출
- 클립 생성/다운로드
- 플레이어 통계
- 사용자 인증

---

## 3. UI/UX 디자인 (Netflix/YouTube 스타일)

### 3.1 디자인 컨셉

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    PokerVOD Design Philosophy                                │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  Netflix 스타일                    YouTube 스타일                            │
│  ─────────────────                 ─────────────────                        │
│  • Dark Theme (Black #141414)      • 강력한 검색 엔진                       │
│  • 수평 캐러셀 레이아웃            • 자동완성 + 필터링                       │
│  • 대형 썸네일 + 호버 프리뷰       • 추천 알고리즘                          │
│  • 장르/카테고리 Row 구분          • 시청 기록 기반 개인화                   │
│                                                                             │
│                        ▼ 통합 ▼                                            │
│                                                                             │
│              ┌─────────────────────────────────┐                           │
│              │     PokerVOD OTT + Search       │                           │
│              │  ─────────────────────────────  │                           │
│              │  • 토너먼트별 카테고리 Row       │                           │
│              │  • 강력한 핸드 검색 엔진         │                           │
│              │  • 플레이어명/핸드 타입 필터     │                           │
│              │  • 호버 시 핸드 프리뷰           │                           │
│              └─────────────────────────────────┘                           │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 3.2 페이지 구조

#### 홈페이지 (Netflix 스타일)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│ 🎰 PokerVOD                    [🔍 검색...]                    [👤 Profile] │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌───────────────────────────────────────────────────────────────────────┐ │
│  │                                                                       │ │
│  │                    🎬 히어로 배너 (자동 재생)                         │ │
│  │            "WSOP 2024 Main Event - Final Table Highlights"            │ │
│  │                                                                       │ │
│  │                    [▶ 재생]  [+ 내 목록]  [ℹ 상세]                    │ │
│  └───────────────────────────────────────────────────────────────────────┘ │
│                                                                             │
│  🔥 오늘의 하이라이트 핸드                                    [모두 보기 >]│
│  ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐                    │
│  │ 🃏   │ │ 🃏   │ │ 🃏   │ │ 🃏   │ │ 🃏   │ │ 🃏   │  ← 호버 시        │
│  │Hand 1│ │Hand 2│ │Hand 3│ │Hand 4│ │Hand 5│ │Hand 6│    확대+프리뷰    │
│  │AA vs │ │Royal │ │4-way │ │Bluff │ │Hero  │ │Set   │                    │
│  │KK    │ │Flush │ │All-in│ │Catch │ │Call  │ │Over  │                    │
│  └──────┘ └──────┘ └──────┘ └──────┘ └──────┘ └──────┘                    │
│                                                                             │
│  🏆 WSOP 2024                                                  [모두 보기 >]│
│  ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐                    │
│  │Day 1A│ │Day 1B│ │Day 2 │ │Day 3 │ │Day 4 │ │Final │                    │
│  │      │ │      │ │      │ │      │ │      │ │Table │                    │
│  └──────┘ └──────┘ └──────┘ └──────┘ └──────┘ └──────┘                    │
│                                                                             │
│  🎲 $100K High Roller                                          [모두 보기 >]│
│  ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐                    │
│  │      │ │      │ │      │ │      │ │      │ │      │                    │
│  └──────┘ └──────┘ └──────┘ └──────┘ └──────┘ └──────┘                    │
│                                                                             │
│  ⏱ 최근 시청한 영상                                            [모두 보기 >]│
│  ┌──────┐ ┌──────┐ ┌──────┐                                               │
│  │ ▶60% │ │ ▶30% │ │ ▶90% │  ← 이어보기 진행률 표시                       │
│  └──────┘ └──────┘ └──────┘                                               │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

#### 검색 페이지 (YouTube/Google 스타일)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│ 🎰 PokerVOD          [🔍 Phil Ivey bluff________________] [검색]           │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  검색 필터:                                                                 │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │ [토너먼트 ▼] [플레이어 ▼] [핸드 타입 ▼] [기간 ▼] [팟 크기 ▼]      │   │
│  │                                                                     │   │
│  │ 활성 필터: 🏷 Phil Ivey  🏷 Bluff  🏷 100BB+  [x 모두 지우기]       │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
│  검색 결과: 47건                                          [관련순 ▼]       │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │ ┌────────┐                                                          │   │
│  │ │ 🎬     │ Phil Ivey 역대급 블러프 - WSOP 2024 Day 3               │   │
│  │ │        │ 팟 크기: 450BB | 상대: Daniel Negreanu                   │   │
│  │ │ 📍3:42 │ 핸드 #127 | 2024-07-15                                   │   │
│  │ └────────┘                                                          │   │
│  │              [▶ 재생] [📋 핸드 히스토리] [+ 저장]                   │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │ ┌────────┐                                                          │   │
│  │ │ 🎬     │ Phil Ivey 트리플 배럴 블러프 - High Roller               │   │
│  │ │        │ 팟 크기: 280BB | 상대: Tom Dwan                          │   │
│  │ │ 📍1:15 │ 핸드 #45 | 2024-06-20                                    │   │
│  │ └────────┘                                                          │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
│  [1] [2] [3] [4] [5] ... [10] [다음 >]                                     │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

#### 영상 재생 페이지

```
┌─────────────────────────────────────────────────────────────────────────────┐
│ 🎰 PokerVOD                                                   [← 뒤로가기] │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌───────────────────────────────────────────────────────────────────────┐ │
│  │                                                                       │ │
│  │                        🎬 Video Player                                │ │
│  │                                                                       │ │
│  │                                                                       │ │
│  │  ┌───────────────────────────────────────────────────────────────┐   │ │
│  │  │ ◀◀  ▶  ▶▶  🔊──────  00:45:30 / 02:30:00  ⚙  ⛶            │   │ │
│  │  └───────────────────────────────────────────────────────────────┘   │ │
│  │                                                                       │ │
│  │  핸드 타임라인:                                                      │ │
│  │  [|  |   |  |    |   |  | |   |    |  |   |  |  ]  ← 클릭 시 점프    │ │
│  │   1  2   3  4    5   6  7 8   9   10 11  12 13                       │ │
│  │                     ▲ 현재 위치                                      │ │
│  └───────────────────────────────────────────────────────────────────────┘ │
│                                                                             │
│  ┌────────────────────────────────┐ ┌────────────────────────────────────┐ │
│  │ 📋 현재 핸드 정보              │ │ 📝 핸드 목록                       │ │
│  │ ─────────────────────────      │ │ ──────────────────────────         │ │
│  │ Hand #7 - 45:30                │ │ #1   00:05:20  Phil Ivey wins     │ │
│  │                                │ │ #2   00:12:45  Fold to 3-bet      │ │
│  │ Players:                       │ │ #3   00:18:30  All-in showdown    │ │
│  │ • Phil Ivey (BTN): A♠K♣       │ │ #4   00:25:10  Split pot          │ │
│  │ • Tom Dwan (BB): Q♥Q♦         │ │ #5   00:33:20  Big bluff          │ │
│  │                                │ │ #6   00:40:00  Set over set       │ │
│  │ Board: A♥ 7♣ 2♦ 9♠ 3♣        │ │ #7 ▶ 00:45:30  [현재 재생중]      │ │
│  │                                │ │ #8   00:52:15  River call         │ │
│  │ Pot: 320BB                     │ │ #9   01:00:00  ...                │ │
│  │ Winner: Phil Ivey (Top Pair)   │ │                                    │ │
│  │                                │ │ [전체 핸드 보기]                   │ │
│  │ [📥 핸드 히스토리 내보내기]    │ │                                    │ │
│  └────────────────────────────────┘ └────────────────────────────────────┘ │
│                                                                             │
│  🎬 관련 영상                                                              │
│  ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐                                      │
│  │Phil  │ │Tom   │ │WSOP  │ │High  │                                      │
│  │Best  │ │Dwan  │ │Day 4 │ │Roller│                                      │
│  └──────┘ └──────┘ └──────┘ └──────┘                                      │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 3.3 검색 엔진 기능

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                       PokerVOD Search Engine                                 │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  검색 대상:                                                                 │
│  ─────────                                                                 │
│  • 영상 제목/파일명                                                        │
│  • 토너먼트명                                                              │
│  • 플레이어 이름                                                           │
│  • 핸드 타입 (All-in, Bluff, Showdown 등)                                  │
│  • 카드 조합 (AA, KK, AKs 등)                                              │
│  • 날짜/기간                                                               │
│                                                                             │
│  검색 필터:                                                                 │
│  ─────────                                                                 │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │ 토너먼트    │ WSOP 2024, $100K High Roller, WPT 2024, ...           │   │
│  │ 플레이어   │ Phil Ivey, Daniel Negreanu, Tom Dwan, ...             │   │
│  │ 핸드 타입  │ All-in, Bluff, Hero Call, Cooler, Bad Beat, ...       │   │
│  │ 팟 크기    │ 0-50BB, 50-100BB, 100-200BB, 200BB+                    │   │
│  │ 핸드 강도  │ Premium (AA-QQ, AK), Medium, Speculative               │   │
│  │ 포지션     │ BTN, CO, MP, UTG, SB, BB                               │   │
│  │ 액션       │ 3-bet, 4-bet, Check-raise, Float, ...                  │   │
│  │ 결과       │ Won, Lost, Split                                       │   │
│  │ 날짜       │ 최근 1주, 1개월, 3개월, 1년, 전체                      │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
│  자동완성 예시:                                                            │
│  ─────────────                                                             │
│  입력: "phil i"                                                            │
│  ┌─────────────────────────────────────┐                                   │
│  │ 🔍 phil ivey                        │ ← 플레이어                        │
│  │ 🔍 phil ivey bluff                  │ ← 인기 검색어                     │
│  │ 🔍 phil ivey vs tom dwan            │ ← 매치업                          │
│  │ 🎬 Phil Ivey Best Hands 2024        │ ← 영상 제목                       │
│  │ 🃏 Phil Ivey AA vs KK               │ ← 특정 핸드                       │
│  └─────────────────────────────────────┘                                   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 3.4 컬러 스키마 (Dark Theme)

```css
/* Netflix-inspired Dark Theme */
:root {
  --bg-primary: #141414;      /* 메인 배경 */
  --bg-secondary: #1f1f1f;    /* 카드 배경 */
  --bg-hover: #2a2a2a;        /* 호버 상태 */

  --text-primary: #ffffff;    /* 주요 텍스트 */
  --text-secondary: #b3b3b3;  /* 보조 텍스트 */
  --text-muted: #808080;      /* 비활성 텍스트 */

  --accent-red: #e50914;      /* 메인 액센트 (Netflix Red) */
  --accent-gold: #ffd700;     /* 하이라이트 (Poker Gold) */
  --accent-green: #46d369;    /* 성공/수익 */
  --accent-blue: #0080ff;     /* 링크/버튼 */

  --card-border: #333333;     /* 카드 테두리 */
  --divider: #404040;         /* 구분선 */
}
```

### 3.5 주요 UI 컴포넌트

| 컴포넌트 | 스타일 참조 | 특징 |
|---------|------------|------|
| 히어로 배너 | Netflix | 자동 재생, 그라데이션 오버레이 |
| 캐러셀 Row | Netflix | 좌우 스크롤, 호버 확대 |
| 검색 바 | YouTube | 자동완성, 필터 태그 |
| 썸네일 카드 | Netflix | 호버 시 프리뷰 + 상세 정보 |
| 비디오 플레이어 | YouTube | 커스텀 컨트롤, 핸드 타임라인 |
| 핸드 목록 | Custom | 클릭 시 Seek, 하이라이트 표시 |

---

## 4. 시스템 아키텍처

### 4.1 MVP 아키텍처

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           MVP Architecture                               │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  ┌─────────────┐                                                        │
│  │    NAS      │                                                        │
│  │  (SMB/NFS)  │                                                        │
│  └──────┬──────┘                                                        │
│         │                                                               │
│         ▼                                                               │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │                    Docker Compose Stack                          │   │
│  │  ┌─────────────────────────────────────────────────────────┐    │   │
│  │  │ Nginx (Reverse Proxy + HLS)                              │    │   │
│  │  │  - Port 80                                               │    │   │
│  │  │  - nginx-vod-module (MP4 → HLS)                          │    │   │
│  │  │  - SSD Cache (/cache)                                    │    │   │
│  │  └──────────────────────┬──────────────────────────────────┘    │   │
│  │                         │                                        │   │
│  │         ┌───────────────┴───────────────┐                       │   │
│  │         ▼                               ▼                       │   │
│  │  ┌─────────────────┐          ┌─────────────────┐              │   │
│  │  │ FastAPI Backend │          │ Next.js Frontend│              │   │
│  │  │  - Port 7000    │          │  - Port 3000    │              │   │
│  │  │  - REST API     │          │  - Video.js     │              │   │
│  │  │  - NAS Scan     │          │  - Timeline UI  │              │   │
│  │  └────────┬────────┘          └─────────────────┘              │   │
│  │           │                                                     │   │
│  │           ▼                                                     │   │
│  │  ┌─────────────────┐                                           │   │
│  │  │   PostgreSQL    │                                           │   │
│  │  │  - 영상 메타    │                                           │   │
│  │  │  - 핸드 데이터  │                                           │   │
│  │  └─────────────────┘                                           │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

### 4.2 디렉토리 구조

```
pokervod/
├── docker-compose.yml
├── .env
│
├── backend/
│   ├── app/
│   │   ├── main.py           # FastAPI 엔트리포인트
│   │   ├── api/
│   │   │   ├── routes/
│   │   │   │   ├── files.py      # 파일 목록 API
│   │   │   │   ├── hands.py      # 핸드 데이터 API
│   │   │   │   └── search.py     # 검색 API
│   │   │   └── deps.py
│   │   ├── models/
│   │   │   ├── file.py
│   │   │   └── hand.py
│   │   ├── services/
│   │   │   ├── nas_scanner.py    # NAS 폴더 스캔
│   │   │   └── hand_analyzer.py  # 기존 분석 로직 재사용
│   │   └── db/
│   │       ├── session.py
│   │       └── models.py
│   ├── Dockerfile
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── page.tsx          # 홈 (폴더 브라우저)
│   │   │   └── watch/[id]/
│   │   │       └── page.tsx      # 영상 재생 페이지
│   │   ├── components/
│   │   │   ├── VideoPlayer.tsx   # Video.js 래퍼
│   │   │   ├── HandTimeline.tsx  # 핸드 타임라인
│   │   │   ├── FolderTree.tsx    # 폴더 브라우저
│   │   │   └── SearchBar.tsx
│   │   └── lib/
│   │       └── api.ts            # API 클라이언트
│   ├── Dockerfile
│   └── package.json
│
├── nginx/
│   ├── nginx.conf
│   └── vod.conf                  # nginx-vod-module 설정
│
└── db/
    └── init.sql                  # 초기 스키마
```

---

## 4. Docker Compose 설정

```yaml
# docker-compose.yml
version: '3.8'

services:
  nginx:
    image: kaltura/nginx-vod-module
    container_name: pokervod-nginx
    ports:
      - "80:80"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf:ro
      - ./nginx/vod.conf:/etc/nginx/conf.d/vod.conf:ro
      - //GGPWSOP/docker/GGPNAs/ARCHIVE:/mnt/archive:ro
      - ./cache:/var/cache/nginx
    depends_on:
      - backend
      - frontend

  backend:
    build: ./backend
    container_name: pokervod-api
    ports:
      - "7000:7000"
    volumes:
      - //GGPWSOP/docker/GGPNAs/ARCHIVE:/mnt/archive:ro
    environment:
      - DATABASE_URL=postgresql://pokervod:${DB_PASSWORD}@db:5432/pokervod
      - NAS_MOUNT_PATH=/mnt/archive
      - GEMINI_API_KEY=${GEMINI_API_KEY}
    depends_on:
      - db

  frontend:
    build: ./frontend
    container_name: pokervod-web
    ports:
      - "3000:3000"
    environment:
      - NEXT_PUBLIC_API_URL=http://localhost/api
      - NEXT_PUBLIC_STREAM_URL=http://localhost/hls

  db:
    image: postgres:15
    container_name: pokervod-db
    environment:
      - POSTGRES_USER=pokervod
      - POSTGRES_PASSWORD=${DB_PASSWORD}
      - POSTGRES_DB=pokervod
    volumes:
      - pgdata:/var/lib/postgresql/data
      - ./db/init.sql:/docker-entrypoint-initdb.d/init.sql

volumes:
  pgdata:
```

---

## 5. 핵심 컴포넌트

### 5.1 Nginx VOD 설정

```nginx
# nginx/vod.conf
server {
    listen 80;
    server_name localhost;

    # HLS 스트리밍 (nginx-vod-module)
    location /hls/ {
        vod hls;
        vod_mode local;
        vod_align_segments_to_key_frames on;
        vod_manifest_segment_durations_mode accurate;

        # 세그먼트 설정
        vod_segment_duration 6000;    # 6초
        vod_align_segments_to_key_frames on;

        alias /mnt/archive/;

        # CORS
        add_header Access-Control-Allow-Origin *;
        add_header Access-Control-Allow-Methods 'GET, OPTIONS';
    }

    # SSD 캐시
    location /cached/ {
        proxy_pass http://localhost/hls/;
        proxy_cache video_cache;
        proxy_cache_valid 200 7d;
        proxy_cache_key $uri;
    }

    # API 프록시
    location /api/ {
        proxy_pass http://backend:7000/;
    }

    # Frontend
    location / {
        proxy_pass http://frontend:3000/;
    }
}

# 캐시 설정
proxy_cache_path /var/cache/nginx levels=1:2
    keys_zone=video_cache:100m
    max_size=50g
    inactive=7d;
```

### 5.2 Backend API

```python
# backend/app/api/routes/files.py
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List

router = APIRouter()

@router.get("/files")
async def list_files(
    path: str = "/",
    db: Session = Depends(get_db)
) -> List[FileResponse]:
    """NAS 폴더 내 파일/폴더 목록"""
    return await file_service.list_directory(path)


@router.get("/files/{file_id}")
async def get_file(file_id: str, db: Session = Depends(get_db)):
    """파일 상세 정보 + 핸드 목록"""
    file = await file_service.get_file(file_id)
    hands = await hand_service.get_hands_by_file(file_id)
    return {
        "file": file,
        "hands": hands,
        "stream_url": f"/hls/{file.nas_path}/master.m3u8"
    }


@router.post("/files/{file_id}/analyze")
async def analyze_file(file_id: str, background_tasks: BackgroundTasks):
    """영상 핸드 분석 트리거"""
    background_tasks.add_task(analyze_video_hands, file_id)
    return {"status": "analyzing"}
```

### 5.3 핸드 타임라인 컴포넌트

```tsx
// frontend/src/components/HandTimeline.tsx
import { useRef, useEffect } from 'react';

interface Hand {
  id: string;
  hand_number: number;
  start_sec: number;
  end_sec: number;
  winner?: string;
  pot_size_bb?: number;
  is_highlight?: boolean;
}

interface Props {
  hands: Hand[];
  duration: number;
  currentTime: number;
  onSeek: (time: number) => void;
}

export function HandTimeline({ hands, duration, currentTime, onSeek }: Props) {
  return (
    <div className="relative h-12 bg-gray-800 rounded">
      {/* 진행 바 */}
      <div
        className="absolute h-full bg-blue-500/30"
        style={{ width: `${(currentTime / duration) * 100}%` }}
      />

      {/* 핸드 마커 */}
      {hands.map((hand) => (
        <button
          key={hand.id}
          className={`absolute top-0 h-full w-1 ${
            hand.is_highlight ? 'bg-yellow-400' : 'bg-green-400'
          } hover:w-2 transition-all cursor-pointer`}
          style={{ left: `${(hand.start_sec / duration) * 100}%` }}
          onClick={() => onSeek(hand.start_sec)}
          title={`Hand #${hand.hand_number} - ${hand.winner || 'Unknown'}`}
        />
      ))}

      {/* 현재 위치 */}
      <div
        className="absolute top-0 h-full w-0.5 bg-white"
        style={{ left: `${(currentTime / duration) * 100}%` }}
      />
    </div>
  );
}
```

### 5.4 비디오 플레이어

```tsx
// frontend/src/components/VideoPlayer.tsx
import { useRef, useEffect, useState } from 'react';
import videojs from 'video.js';
import 'video.js/dist/video-js.css';

interface Props {
  src: string;
  hands: Hand[];
  initialTime?: number;
}

export function VideoPlayer({ src, hands, initialTime = 0 }: Props) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const playerRef = useRef<any>(null);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);

  useEffect(() => {
    if (!videoRef.current) return;

    playerRef.current = videojs(videoRef.current, {
      controls: true,
      autoplay: false,
      preload: 'auto',
      fluid: true,
      sources: [{ src, type: 'application/x-mpegURL' }]
    });

    playerRef.current.on('loadedmetadata', () => {
      setDuration(playerRef.current.duration());
      if (initialTime > 0) {
        playerRef.current.currentTime(initialTime);
      }
    });

    playerRef.current.on('timeupdate', () => {
      setCurrentTime(playerRef.current.currentTime());
    });

    return () => playerRef.current?.dispose();
  }, [src]);

  const handleSeek = (time: number) => {
    playerRef.current?.currentTime(time);
  };

  return (
    <div className="w-full">
      <video ref={videoRef} className="video-js vjs-big-play-centered" />

      <HandTimeline
        hands={hands}
        duration={duration}
        currentTime={currentTime}
        onSeek={handleSeek}
      />

      {/* 핸드 목록 */}
      <div className="mt-4 max-h-64 overflow-y-auto">
        {hands.map((hand) => (
          <button
            key={hand.id}
            className="w-full p-2 text-left hover:bg-gray-700 rounded"
            onClick={() => handleSeek(hand.start_sec)}
          >
            <span className="font-mono">#{hand.hand_number}</span>
            <span className="ml-2 text-gray-400">
              {formatTime(hand.start_sec)}
            </span>
            {hand.winner && (
              <span className="ml-2 text-green-400">{hand.winner}</span>
            )}
            {hand.pot_size_bb && (
              <span className="ml-2 text-yellow-400">{hand.pot_size_bb}BB</span>
            )}
          </button>
        ))}
      </div>
    </div>
  );
}
```

---

## 6. 데이터베이스 스키마

```sql
-- db/init.sql
CREATE TABLE files (
    id VARCHAR(200) PRIMARY KEY,
    nas_path TEXT NOT NULL UNIQUE,
    filename VARCHAR(500),
    folder_path TEXT,
    size_bytes BIGINT,
    duration_sec FLOAT,
    resolution VARCHAR(20),
    analysis_status VARCHAR(20) DEFAULT 'pending',
    hands_count INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE hands (
    id VARCHAR(200) PRIMARY KEY,
    file_id VARCHAR(200) REFERENCES files(id) ON DELETE CASCADE,
    hand_number INT NOT NULL,
    start_sec FLOAT NOT NULL,
    end_sec FLOAT NOT NULL,

    -- 검색 가능 필드
    winner VARCHAR(100),
    pot_size_bb FLOAT,
    is_all_in BOOLEAN DEFAULT FALSE,
    is_showdown BOOLEAN DEFAULT FALSE,
    is_highlight BOOLEAN DEFAULT FALSE,
    highlight_score FLOAT DEFAULT 0,

    -- PHH 데이터 (전체)
    phh_data JSONB,

    created_at TIMESTAMP DEFAULT NOW()
);

-- 인덱스
CREATE INDEX idx_files_folder ON files(folder_path);
CREATE INDEX idx_hands_file ON hands(file_id);
CREATE INDEX idx_hands_winner ON hands(winner);
CREATE INDEX idx_hands_highlight ON hands(highlight_score DESC);
```

---

## 7. 개발 일정

### Week 1: 인프라 + Backend

| Day | Task | 담당 |
|-----|------|------|
| 1 | Docker Compose 환경 구축 | DevOps |
| 2 | PostgreSQL 스키마 + 마이그레이션 | Backend |
| 3 | NAS 스캔 서비스 구현 | Backend |
| 4 | 파일/핸드 API 구현 | Backend |
| 5 | nginx-vod-module 설정 + 테스트 | DevOps |

### Week 2: Frontend + 통합

| Day | Task | 담당 |
|-----|------|------|
| 1 | Next.js 프로젝트 초기화 | Frontend |
| 2 | 폴더 브라우저 UI | Frontend |
| 3 | Video.js 플레이어 연동 | Frontend |
| 4 | 핸드 타임라인 컴포넌트 | Frontend |
| 5 | 통합 테스트 + 버그 수정 | All |

### Week 3 (Optional): 최적화

| Day | Task | 담당 |
|-----|------|------|
| 1 | SSD 캐시 최적화 | DevOps |
| 2 | 검색 기능 개선 | Backend |
| 3 | UI/UX 개선 | Frontend |
| 4 | 성능 테스트 | All |
| 5 | 문서화 + 배포 | All |

---

## 8. 성공 기준

### 8.1 기능 기준

| 기능 | 기준 | 검증 방법 |
|------|------|----------|
| 영상 브라우징 | NAS 폴더 구조 탐색 가능 | 수동 테스트 |
| HLS 스트리밍 | 1080p 버퍼링 없이 재생 | 5개 영상 테스트 |
| 핸드 타임라인 | 마커 클릭 시 해당 시간 이동 | 수동 테스트 |
| 검색 | 파일명으로 검색 가능 | 수동 테스트 |

### 8.2 성능 기준

| 항목 | 기준 |
|------|------|
| 영상 재생 시작 | < 3초 |
| Seek 응답 시간 | < 2초 |
| 동시 접속자 | ≥ 5명 |
| 검색 응답 시간 | < 500ms |

---

## 9. 리스크 및 대응

| 리스크 | 영향 | 대응 방안 |
|--------|------|----------|
| NAS 네트워크 병목 | 재생 버퍼링 | SSD 캐시 확대, P2P 도입 검토 |
| 핸드 분석 시간 | 사용자 대기 | 백그라운드 분석, 진행률 표시 |
| nginx-vod 호환성 | MP4 포맷 오류 | 사전 인코딩 파이프라인 추가 |

---

## 10. 진행 상황

### Issue 생성 완료 (2024-11-27)

- [x] Issue #18: [MVP-1] Docker Compose 인프라 구축
- [x] Issue #19: [MVP-2] FastAPI Backend API 구현
- [x] Issue #20: [MVP-3] Netflix 스타일 홈페이지 UI
- [x] Issue #21: [MVP-4] YouTube 스타일 검색 엔진
- [x] Issue #22: [MVP-5] Video.js 플레이어 + 핸드 타임라인
- [x] Issue #23: [MVP-6] PostgreSQL 스키마 및 마이그레이션
- [x] Issue #24: [MVP-7] nginx-vod-module HLS 스트리밍 설정
- [x] Issue #25: [MVP-8] 통합 테스트 및 배포

### 구성 완료
- [x] `pokervod-api/` 디렉토리 구조 생성
- [x] `pokervod-frontend/` 디렉토리 구조 생성
- [x] FastAPI 기본 구조 작성
- [x] React + Vite 기본 구조 작성

### 다음 단계

MVP 개발 진행:
1. Docker Compose 인프라 구축 (Issue #18)
2. Backend API 구현 (Issue #19)
3. Frontend UI 개발 (Issue #20-22)
4. PostgreSQL 스키마 설계 (Issue #23)
5. HLS 스트리밍 설정 (Issue #24)
6. 통합 테스트 및 배포 (Issue #25)

---

## 11. 다음 단계 (Production)

MVP 완료 후:
1. **P2P Media Loader** 적용 (서버 부하 90% 감소)
2. **하이라이트 자동 추출** (AI 기반)
3. **사용자 인증** (LDAP/AD 연동)
4. **클립 생성** 기능
5. **모바일 최적화**
