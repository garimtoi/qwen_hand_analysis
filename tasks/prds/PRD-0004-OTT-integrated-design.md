# PRD-0004: OTT 통합 설계 문서

**버전**: 1.0.0
**작성일**: 2025-11-27
**상태**: 승인 대기
**관련 이슈**: #12-#25

---

## 1. Executive Summary

### 1.1 프로젝트 개요
4개 병렬 에이전트(Plan, Backend, Frontend, Deployment)가 설계한 결과를 통합한 **PokerVOD OTT 플랫폼** 최종 아키텍처 문서입니다.

### 1.2 에이전트 설계 결과 요약

| 에이전트 | 담당 영역 | 핵심 산출물 |
|----------|-----------|-------------|
| **Plan** | 아키텍처 분석 | 기존 코드베이스 분석, 구현 단계 정의 |
| **Backend Architect** | API/DB 설계 | OpenAPI 스펙, PostgreSQL 스키마, 서비스 계층 |
| **Frontend Developer** | UI/UX 설계 | Next.js 컴포넌트, 와이어프레임, 상태 관리 |
| **Deployment Engineer** | 인프라 설계 | Docker Compose, nginx-vod-module, CI/CD |

### 1.3 NAS 메타데이터 분석 결과

| 분류 | 파일 수 | 주요 콘텐츠 |
|------|--------|------------|
| **High Confidence** | 66건 | WSOP 2024/2025, Europe, Cyprus 토너먼트 |
| **Medium Confidence** | ~500건 | Main Event day-by-day, PLO Championship |
| **총 용량** | 1PB+ | GGPWSOP NAS 아카이브 |

---

## 2. Architecture Overview

### 2.1 시스템 아키텍처

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                         PokerVOD OTT 통합 아키텍처                                │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                 │
│  ┌─────────────────────────────────────────────────────────────────────────┐   │
│  │                      External Access Layer                               │   │
│  │  ┌───────────────────┐    ┌───────────────────────────────────────┐    │   │
│  │  │ Cloudflare Tunnel │◄───│ HTTPS (auto), DDoS Protection        │    │   │
│  │  └─────────┬─────────┘    └───────────────────────────────────────┘    │   │
│  └────────────┼─────────────────────────────────────────────────────────────┘   │
│               │                                                                  │
│  ┌────────────▼─────────────────────────────────────────────────────────────┐   │
│  │                         Nginx Layer (HLS Streaming)                       │   │
│  │  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────────────┐   │   │
│  │  │ nginx-vod-module│  │ SSD Cache 50GB  │  │ Rate Limiting           │   │   │
│  │  │ (MP4→HLS)       │  │ (7일 TTL, LRU)  │  │ (10 req/s API, 50 HLS)  │   │   │
│  │  └─────────────────┘  └─────────────────┘  └─────────────────────────┘   │   │
│  └────────────┬─────────────────────────────────────────────────────────────┘   │
│               │                                                                  │
│  ┌────────────▼─────────────────────────────────────────────────────────────┐   │
│  │                         Application Layer                                 │   │
│  │                                                                           │   │
│  │  ┌─────────────────────────┐    ┌─────────────────────────────────────┐  │   │
│  │  │      Frontend           │    │        Backend API                   │  │   │
│  │  │  ┌─────────────────┐    │    │  ┌─────────────────────────────┐    │  │   │
│  │  │  │ Next.js 15      │    │    │  │ FastAPI (Gunicorn x4)       │    │  │   │
│  │  │  │ React 19        │    │    │  │ WebSocket (실시간)           │    │  │   │
│  │  │  │ TailwindCSS     │    │    │  │ Gemini Integration          │    │  │   │
│  │  │  │ Video.js + HLS  │    │    │  │ PHH v3.0 Validator          │    │  │   │
│  │  │  │ Zustand + Query │    │    │  └─────────────────────────────┘    │  │   │
│  │  │  └─────────────────┘    │    │                                      │  │   │
│  │  └─────────────────────────┘    └──────────────────┬──────────────────┘  │   │
│  └────────────────────────────────────────────────────┼──────────────────────┘   │
│                                                       │                          │
│  ┌────────────────────────────────────────────────────▼──────────────────────┐   │
│  │                         Data Layer                                         │   │
│  │                                                                            │   │
│  │  ┌─────────────────────────┐    ┌─────────────────────────────────────┐   │   │
│  │  │     PostgreSQL 16       │    │        Redis 7                       │   │   │
│  │  │  ┌─────────────────┐    │    │  ┌─────────────────────────────┐    │   │   │
│  │  │  │ catalogs        │    │    │  │ File URI Cache (48h)        │    │   │   │
│  │  │  │ tournaments     │    │    │  │ Session Store               │    │   │   │
│  │  │  │ events          │    │    │  │ Job Queue                   │    │   │   │
│  │  │  │ files           │    │    │  └─────────────────────────────┘    │   │   │
│  │  │  │ hands           │    │    │                                      │   │   │
│  │  │  │ players         │    │    └─────────────────────────────────────┘   │   │
│  │  │  │ hand_timecodes  │    │                                              │   │
│  │  │  └─────────────────┘    │    ┌─────────────────────────────────────┐   │   │
│  │  └─────────────────────────┘    │        Firestore (PHH v3.0)         │   │   │
│  │                                  │  ┌─────────────────────────────┐    │   │   │
│  │                                  │  │ videos/{video_id}           │    │   │   │
│  │                                  │  │ hands_phh/{hand_id}         │    │   │   │
│  │                                  │  └─────────────────────────────┘    │   │   │
│  │                                  └─────────────────────────────────────┘   │   │
│  └────────────────────────────────────────────────────────────────────────────┘   │
│                                                       │                          │
│  ┌────────────────────────────────────────────────────▼──────────────────────┐   │
│  │                         Storage Layer                                      │   │
│  │                                                                            │   │
│  │  ┌─────────────────────────────────────────────────────────────────────┐  │   │
│  │  │                    NAS (GGPWSOP)                                     │  │   │
│  │  │  ┌─────────────────┐  ┌─────────────────────────────────────────┐   │  │   │
│  │  │  │ SMB3 / NFS v4.2 │  │ 1PB+ 영상 아카이브                       │   │  │   │
│  │  │  │ (읽기 전용)      │  │ \\GGPWSOP\docker\GGPNAs\ARCHIVE\        │   │  │   │
│  │  │  └─────────────────┘  └─────────────────────────────────────────┘   │  │   │
│  │  └─────────────────────────────────────────────────────────────────────┘  │   │
│  └────────────────────────────────────────────────────────────────────────────┘   │
│                                                                                 │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### 2.2 데이터베이스 전략 (Dual DB)

| 저장소 | 데이터 유형 | 선택 이유 |
|--------|-------------|-----------|
| **PostgreSQL** | 파일 메타데이터, 검색 인덱스, 타임코드 | 복잡한 쿼리, JOIN, 전문 검색 |
| **Firestore** | PHH v3.0 핸드 데이터 | 기존 분석 파이프라인 호환 |

---

## 3. Backend Architecture

### 3.1 API Endpoints (OpenAPI)

```yaml
openapi: 3.0.3
info:
  title: PokerVOD OTT API
  version: 1.0.0

paths:
  # Catalog & Navigation
  /ott/catalogs:
    get:
      summary: 카탈로그 목록
      responses:
        200:
          content:
            application/json:
              schema:
                type: array
                items:
                  $ref: '#/components/schemas/Catalog'

  /ott/catalogs/{id}/tournaments:
    get:
      summary: 토너먼트 목록
      parameters:
        - name: id
          in: path
          required: true
          schema:
            type: string

  /ott/tournaments/{id}/events:
    get:
      summary: 이벤트 목록

  /ott/events/{id}/files:
    get:
      summary: 파일 목록

  # Files & Streaming
  /ott/files/{id}:
    get:
      summary: 파일 메타데이터

  /ott/files/{id}/stream:
    get:
      summary: HLS 스트리밍 URL
      responses:
        200:
          content:
            application/json:
              schema:
                properties:
                  hls_url:
                    type: string
                    example: "/hls/2025/WSOP/video.mp4/master.m3u8"

  /ott/files/{id}/hands:
    get:
      summary: 파일의 핸드 타임코드 목록

  # Search
  /ott/search:
    get:
      summary: 통합 검색
      parameters:
        - name: q
          in: query
          schema:
            type: string
        - name: player
          in: query
          schema:
            type: string
        - name: min_pot_bb
          in: query
          schema:
            type: integer
        - name: is_all_in
          in: query
          schema:
            type: boolean
        - name: tournament_id
          in: query
          schema:
            type: string

  # Hands
  /ott/hands/{id}:
    get:
      summary: 핸드 상세 (PHH v3.0)

  # Highlights
  /ott/highlights:
    get:
      summary: 하이라이트 핸드 목록
      parameters:
        - name: limit
          in: query
          schema:
            type: integer
            default: 20
        - name: min_score
          in: query
          schema:
            type: number
            default: 0.8

  # Players
  /ott/players:
    get:
      summary: 플레이어 목록

  /ott/players/{name}/hands:
    get:
      summary: 플레이어의 모든 핸드

  /ott/players/{name}/stats:
    get:
      summary: 플레이어 통계

  # Analysis
  /ott/files/{id}/analyze:
    post:
      summary: 파일 분석 트리거

components:
  schemas:
    Catalog:
      type: object
      properties:
        id:
          type: string
        name:
          type: string
        tournament_count:
          type: integer
        created_at:
          type: string
          format: date-time

    File:
      type: object
      properties:
        id:
          type: string
        nas_path:
          type: string
        filename:
          type: string
        size_bytes:
          type: integer
        duration_sec:
          type: number
        resolution:
          type: string
        hands_count:
          type: integer
        analysis_status:
          type: string
          enum: [pending, analyzing, completed, failed]

    HandTimecode:
      type: object
      properties:
        hand_id:
          type: string
        file_id:
          type: string
        hand_number:
          type: integer
        start_sec:
          type: number
        end_sec:
          type: number
        winner:
          type: string
        pot_size_bb:
          type: number
        is_all_in:
          type: boolean
        is_showdown:
          type: boolean
        players:
          type: array
          items:
            type: string
        highlight_score:
          type: number
        tags:
          type: array
          items:
            type: string
```

### 3.2 PostgreSQL Schema

```sql
-- PostgreSQL 16 (로컬 OTT 전용)
-- NAS 메타데이터 + 검색 인덱스 + 핸드 타임코드

-- =====================================================
-- 1. 카탈로그 계층 구조
-- =====================================================

CREATE TABLE catalogs (
    id VARCHAR(50) PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE tournaments (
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

CREATE TABLE events (
    id VARCHAR(150) PRIMARY KEY,
    tournament_id VARCHAR(100) REFERENCES tournaments(id) ON DELETE CASCADE,
    name VARCHAR(200) NOT NULL,
    day INT,
    session VARCHAR(50),
    file_count INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT NOW()
);

-- =====================================================
-- 2. 파일 메타데이터 (NAS 연동)
-- =====================================================

CREATE TABLE files (
    id VARCHAR(200) PRIMARY KEY,
    event_id VARCHAR(150) REFERENCES events(id) ON DELETE CASCADE,

    -- NAS 정보
    nas_path TEXT NOT NULL UNIQUE,
    filename VARCHAR(500) NOT NULL,

    -- 미디어 정보
    size_bytes BIGINT,
    duration_sec FLOAT,
    resolution VARCHAR(20),
    codec VARCHAR(50),
    fps FLOAT,
    bitrate_kbps INT,

    -- 분석 상태
    analysis_status VARCHAR(20) DEFAULT 'pending'
        CHECK (analysis_status IN ('pending', 'analyzing', 'completed', 'failed')),
    analysis_error TEXT,
    analyzed_at TIMESTAMP,

    -- 통계
    hands_count INT DEFAULT 0,
    view_count INT DEFAULT 0,
    last_viewed_at TIMESTAMP,

    -- 메타
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- =====================================================
-- 3. 핸드 타임코드 (검색 최적화)
-- =====================================================

CREATE TABLE hands (
    id SERIAL PRIMARY KEY,
    file_id VARCHAR(200) REFERENCES files(id) ON DELETE CASCADE,

    -- PHH 참조
    phh_hand_id VARCHAR(200),  -- Firestore hands_phh/{id} 참조
    hand_number INT,

    -- 타임코드
    start_sec FLOAT NOT NULL,
    end_sec FLOAT NOT NULL,

    -- 검색 필드 (비정규화)
    winner VARCHAR(100),
    pot_size_bb FLOAT,
    is_all_in BOOLEAN DEFAULT FALSE,
    is_showdown BOOLEAN DEFAULT FALSE,
    players TEXT[],               -- ARRAY for GIN index
    cards_shown TEXT[],           -- ["AsKs", "QhQd"]
    board TEXT,                   -- "Qc7h2s4d9c"

    -- 하이라이트
    highlight_score FLOAT DEFAULT 0.0,
    tags TEXT[],                  -- ["bluff", "river_raise", "hero_call"]

    -- 메타
    created_at TIMESTAMP DEFAULT NOW()
);

-- =====================================================
-- 4. 플레이어 (통계용)
-- =====================================================

CREATE TABLE players (
    name VARCHAR(100) PRIMARY KEY,
    display_name VARCHAR(200),
    country VARCHAR(50),

    -- 통계
    total_hands INT DEFAULT 0,
    total_wins INT DEFAULT 0,
    total_all_ins INT DEFAULT 0,
    avg_pot_bb FLOAT DEFAULT 0,

    -- 메타
    first_seen_at TIMESTAMP DEFAULT NOW(),
    last_seen_at TIMESTAMP DEFAULT NOW()
);

-- =====================================================
-- 5. 인덱스
-- =====================================================

-- 파일 검색
CREATE INDEX idx_files_event ON files(event_id);
CREATE INDEX idx_files_status ON files(analysis_status);
CREATE INDEX idx_files_hands ON files(hands_count DESC);

-- 핸드 검색
CREATE INDEX idx_hands_file ON hands(file_id);
CREATE INDEX idx_hands_winner ON hands(winner);
CREATE INDEX idx_hands_players ON hands USING GIN(players);
CREATE INDEX idx_hands_highlight ON hands(highlight_score DESC);
CREATE INDEX idx_hands_pot ON hands(pot_size_bb DESC);
CREATE INDEX idx_hands_tags ON hands USING GIN(tags);
CREATE INDEX idx_hands_timecode ON hands(file_id, start_sec);

-- 전문 검색 (선택)
CREATE INDEX idx_files_filename_trgm ON files USING GIN(filename gin_trgm_ops);

-- =====================================================
-- 6. 트리거 (자동 업데이트)
-- =====================================================

CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER files_updated_at
    BEFORE UPDATE ON files
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at();

-- 핸드 카운트 자동 업데이트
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

CREATE TRIGGER hands_count_trigger
    AFTER INSERT OR DELETE ON hands
    FOR EACH ROW
    EXECUTE FUNCTION update_file_hands_count();
```

### 3.3 Service Layer

```python
# backend/api/services/ott_file_service.py

from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

class OTTFileService:
    """NAS 파일 메타데이터 + PostgreSQL CRUD"""

    async def scan_nas_directory(
        self,
        session: AsyncSession,
        base_path: str = "\\\\GGPWSOP\\docker\\GGPNAs\\ARCHIVE"
    ) -> int:
        """NAS 디렉토리 스캔 후 신규 파일 등록"""
        pass

    async def get_file_by_path(
        self,
        session: AsyncSession,
        nas_path: str
    ) -> Optional[File]:
        """NAS 경로로 파일 조회"""
        pass

    async def search_files(
        self,
        session: AsyncSession,
        tournament_id: Optional[str] = None,
        event_id: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[File]:
        """파일 검색"""
        pass


# backend/api/services/hand_timecode_service.py

class HandTimecodeService:
    """핸드 타임코드 + 하이라이트 점수 계산"""

    async def save_hands_from_analysis(
        self,
        session: AsyncSession,
        file_id: str,
        hands: List[dict]
    ) -> int:
        """분석 결과 → PostgreSQL hands 테이블 저장"""
        pass

    async def search_hands(
        self,
        session: AsyncSession,
        player: Optional[str] = None,
        min_pot_bb: Optional[float] = None,
        is_all_in: Optional[bool] = None,
        is_showdown: Optional[bool] = None,
        tags: Optional[List[str]] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Hand]:
        """핸드 검색"""
        pass

    async def get_highlights(
        self,
        session: AsyncSession,
        min_score: float = 0.8,
        limit: int = 20
    ) -> List[Hand]:
        """하이라이트 핸드 조회"""
        pass

    def calculate_highlight_score(self, hand: dict) -> float:
        """하이라이트 점수 계산 알고리즘"""
        score = 0.0

        # 올인 보너스
        if hand.get('is_all_in'):
            score += 0.3

        # 쇼다운 보너스
        if hand.get('is_showdown'):
            score += 0.2

        # 큰 팟 보너스
        pot_bb = hand.get('pot_size_bb', 0)
        if pot_bb >= 200:
            score += 0.3
        elif pot_bb >= 100:
            score += 0.2
        elif pot_bb >= 50:
            score += 0.1

        # 유명 플레이어 보너스
        famous_players = {'Phil Ivey', 'Daniel Negreanu', 'Phil Hellmuth'}
        players = set(hand.get('players', []))
        if players & famous_players:
            score += 0.2

        return min(score, 1.0)


# backend/api/services/stream_service.py

class StreamService:
    """HLS 스트리밍 URL 생성"""

    def __init__(self, hls_base_url: str = "/hls"):
        self.hls_base_url = hls_base_url

    def get_hls_url(self, nas_path: str) -> str:
        """NAS 경로 → HLS URL 변환"""
        # \\GGPWSOP\docker\GGPNAs\ARCHIVE\2025\WSOP\video.mp4
        # → /hls/2025/WSOP/video.mp4/master.m3u8
        relative_path = nas_path.replace(
            "\\\\GGPWSOP\\docker\\GGPNAs\\ARCHIVE\\", ""
        ).replace("\\", "/")
        return f"{self.hls_base_url}/{relative_path}/master.m3u8"

    def get_segment_url(self, nas_path: str, segment_index: int) -> str:
        """세그먼트 URL"""
        relative_path = nas_path.replace(
            "\\\\GGPWSOP\\docker\\GGPNAs\\ARCHIVE\\", ""
        ).replace("\\", "/")
        return f"{self.hls_base_url}/{relative_path}/seg-{segment_index}.ts"
```

---

## 4. Frontend Architecture

### 4.1 Tech Stack

| 기술 | 버전 | 역할 |
|------|------|------|
| **Next.js** | 15.x | SSR, App Router, API Routes |
| **React** | 19.x | UI Components |
| **TailwindCSS** | 3.x | Styling |
| **Video.js** | 8.x | HLS Player |
| **Zustand** | 5.x | Global State |
| **TanStack Query** | 5.x | Server State |

### 4.2 Page Structure

```
frontend/
├── app/
│   ├── layout.tsx                 # 루트 레이아웃
│   ├── page.tsx                   # 홈 (카탈로그 목록)
│   ├── catalogs/
│   │   └── [id]/page.tsx          # 토너먼트 목록
│   ├── tournaments/
│   │   └── [id]/page.tsx          # 이벤트 목록
│   ├── events/
│   │   └── [id]/page.tsx          # 파일 목록
│   ├── watch/
│   │   └── [fileId]/page.tsx      # 영상 재생 + 핸드 타임라인
│   ├── search/
│   │   └── page.tsx               # 통합 검색
│   ├── players/
│   │   ├── page.tsx               # 플레이어 목록
│   │   └── [name]/page.tsx        # 플레이어 프로필
│   └── highlights/
│       └── page.tsx               # 하이라이트 모음
│
├── components/
│   ├── layout/
│   │   ├── Header.tsx             # 네비게이션
│   │   ├── Sidebar.tsx            # 카탈로그 트리
│   │   └── Footer.tsx
│   │
│   ├── home/
│   │   ├── HeroBanner.tsx         # 메인 배너
│   │   ├── VideoCarousel.tsx      # 수평 스크롤 카드
│   │   └── RecentHighlights.tsx   # 최근 하이라이트
│   │
│   ├── player/
│   │   ├── VideoPlayer.tsx        # Video.js HLS 플레이어
│   │   ├── HandTimeline.tsx       # 핸드 마커 타임라인
│   │   ├── HandList.tsx           # 핸드 목록
│   │   └── HandDetailModal.tsx    # 핸드 상세 (PHH)
│   │
│   ├── search/
│   │   ├── SearchBar.tsx          # 검색 입력
│   │   ├── FilterBar.tsx          # 필터 (플레이어, 팟, 태그)
│   │   └── SearchResults.tsx      # 결과 그리드
│   │
│   └── common/
│       ├── VideoCard.tsx          # 썸네일 카드
│       ├── HandCard.tsx           # 핸드 카드
│       ├── PlayerBadge.tsx        # 플레이어 뱃지
│       └── LoadingSpinner.tsx
│
├── stores/
│   ├── playerStore.ts             # 재생 상태
│   ├── searchStore.ts             # 검색 필터
│   └── uiStore.ts                 # UI 상태
│
├── hooks/
│   ├── useVideo.ts                # Video.js 훅
│   ├── useHands.ts                # 핸드 데이터 훅
│   └── useSearch.ts               # 검색 훅
│
└── lib/
    ├── api.ts                     # API 클라이언트
    └── utils.ts                   # 유틸리티
```

### 4.3 Key Components

#### VideoPlayer + HandTimeline

```tsx
// components/player/VideoPlayer.tsx
'use client';

import { useRef, useEffect, useState } from 'react';
import videojs from 'video.js';
import 'video.js/dist/video-js.css';

interface VideoPlayerProps {
  hlsUrl: string;
  hands: HandTimecode[];
  onTimeUpdate?: (currentTime: number) => void;
}

export function VideoPlayer({ hlsUrl, hands, onTimeUpdate }: VideoPlayerProps) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const playerRef = useRef<any>(null);
  const [currentHand, setCurrentHand] = useState<HandTimecode | null>(null);

  useEffect(() => {
    if (!videoRef.current) return;

    playerRef.current = videojs(videoRef.current, {
      sources: [{ src: hlsUrl, type: 'application/x-mpegURL' }],
      controls: true,
      responsive: true,
      fluid: true,
      playbackRates: [0.5, 1, 1.25, 1.5, 2],
    });

    playerRef.current.on('timeupdate', () => {
      const time = playerRef.current.currentTime();
      onTimeUpdate?.(time);

      // 현재 핸드 찾기
      const hand = hands.find(h => time >= h.start_sec && time <= h.end_sec);
      setCurrentHand(hand || null);
    });

    return () => playerRef.current?.dispose();
  }, [hlsUrl]);

  const jumpToHand = (hand: HandTimecode) => {
    playerRef.current?.currentTime(hand.start_sec);
  };

  return (
    <div className="relative">
      <video ref={videoRef} className="video-js vjs-big-play-centered" />

      {/* 핸드 타임라인 */}
      <HandTimeline
        hands={hands}
        duration={playerRef.current?.duration() || 0}
        currentTime={playerRef.current?.currentTime() || 0}
        currentHand={currentHand}
        onHandClick={jumpToHand}
      />
    </div>
  );
}
```

#### HandTimeline

```tsx
// components/player/HandTimeline.tsx
interface HandTimelineProps {
  hands: HandTimecode[];
  duration: number;
  currentTime: number;
  currentHand: HandTimecode | null;
  onHandClick: (hand: HandTimecode) => void;
}

export function HandTimeline({
  hands,
  duration,
  currentTime,
  currentHand,
  onHandClick
}: HandTimelineProps) {
  return (
    <div className="relative h-8 bg-gray-800 rounded mt-2">
      {/* 진행 바 */}
      <div
        className="absolute h-full bg-blue-600 rounded-l"
        style={{ width: `${(currentTime / duration) * 100}%` }}
      />

      {/* 핸드 마커 */}
      {hands.map((hand) => (
        <button
          key={hand.id}
          className={`absolute top-0 h-full w-1 ${
            hand.highlight_score > 0.7
              ? 'bg-yellow-400'
              : 'bg-green-400'
          } ${currentHand?.id === hand.id ? 'ring-2 ring-white' : ''}`}
          style={{ left: `${(hand.start_sec / duration) * 100}%` }}
          onClick={() => onHandClick(hand)}
          title={`Hand #${hand.hand_number} - ${hand.winner || 'N/A'}`}
        />
      ))}
    </div>
  );
}
```

### 4.4 Wireframes

#### Home Page (Netflix Style)

```
┌─────────────────────────────────────────────────────────────────────────┐
│  PokerVOD                                           🔍 검색    [Profile] │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  ┌───────────────────────────────────────────────────────────────────┐ │
│  │                                                                   │ │
│  │                    [HERO BANNER - 최신 하이라이트]                  │ │
│  │                    WSOP 2025 Main Event Final Table               │ │
│  │                    Phil Ivey Incredible Bluff Catch               │ │
│  │                                                                   │ │
│  │                    [▶ 재생]  [+ 내 리스트]                          │ │
│  │                                                                   │ │
│  └───────────────────────────────────────────────────────────────────┘ │
│                                                                         │
│  📁 WSOP 2025                                               [전체 보기 >] │
│  ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐               │
│  │      │ │      │ │      │ │      │ │      │ │      │               │
│  │ Day1 │ │ Day2 │ │ Day3 │ │ Day4 │ │ Day5 │ │ FT   │               │
│  │      │ │      │ │      │ │      │ │      │ │      │               │
│  └──────┘ └──────┘ └──────┘ └──────┘ └──────┘ └──────┘               │
│                                                                         │
│  🔥 최근 하이라이트                                         [전체 보기 >] │
│  ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐                        │
│  │      │ │      │ │      │ │      │ │      │                        │
│  │ Hand │ │ Hand │ │ Hand │ │ Hand │ │ Hand │                        │
│  │ #42  │ │ #89  │ │ #15  │ │ #127 │ │ #203 │                        │
│  └──────┘ └──────┘ └──────┘ └──────┘ └──────┘                        │
│                                                                         │
│  📁 WSOP Europe 2025                                        [전체 보기 >] │
│  ...                                                                    │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

#### Watch Page (YouTube Style)

```
┌─────────────────────────────────────────────────────────────────────────┐
│  ◀ WSOP 2025 > Main Event > Day 7 > Part 1                             │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │                                                                 │   │
│  │                      [VIDEO PLAYER]                             │   │
│  │                       1080p / 30fps                             │   │
│  │                                                                 │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                                                         │
│  ▶ 01:23:45 ━━━━━●━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 04:00:00              │
│            │  │    │         │      │                                  │
│            H1 H2   H15      H28    H42  (핸드 마커 - 클릭 시 점프)      │
│                                                                         │
│  ┌─────────────────────────────────┬───────────────────────────────┐   │
│  │ 📋 핸드 목록 (42개)              │ 📊 현재 핸드 상세               │   │
│  ├─────────────────────────────────┼───────────────────────────────┤   │
│  │                                 │                               │   │
│  │ #15 ⭐ 01:23:45                 │ Hand #15                      │   │
│  │ Phil Ivey wins 125BB | All-in  │ Players: Phil Ivey, Tom Dwan  │   │
│  │ ─────────────────────────────  │ Board: Qc 7h 2s 4d 9c        │   │
│  │ #16    01:26:30                │ Pot: 125 BB                   │   │
│  │ Daniel folds | Preflop         │ Winner: Phil Ivey             │   │
│  │ ─────────────────────────────  │                               │   │
│  │ #17    01:28:15                │ Actions:                      │   │
│  │ Showdown | 45BB pot            │ - Ivey: AsKs                  │   │
│  │                                 │ - Dwan: QhQd                  │   │
│  │                                 │ - Ivey cbr 150, Dwan cbr 450  │   │
│  │                                 │ - Ivey ai, Dwan cc           │   │
│  │                                 │                               │   │
│  └─────────────────────────────────┴───────────────────────────────┘   │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

#### Search Page

```
┌─────────────────────────────────────────────────────────────────────────┐
│  🔍 핸드 검색                                                           │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │ 🔍 Phil Ivey all in                                       [검색] │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                                                         │
│  필터:                                                                  │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐ ┌──────────────┐  │
│  │ 플레이어 ▼   │ │ 팟 크기 ▼   │ │ 상황 ▼       │ │ 기간 ▼       │  │
│  │ Phil Ivey    │ │ 100 BB 이상  │ │ ☑ All-in    │ │ WSOP 2025   │  │
│  └──────────────┘ └──────────────┘ │ ☑ Showdown  │ └──────────────┘  │
│                                     │ ☐ Bluff     │                   │
│                                     └──────────────┘                   │
│                                                                         │
│  검색 결과: 23개 핸드                                                   │
│  ────────────────────────────────────────────────────────────────────  │
│                                                                         │
│  ┌────────────────────────────────────────────────────────────────┐    │
│  │ [썸네일]  WSOP 2025 Day 7 Hand #15                              │    │
│  │           Phil Ivey wins 125BB (All-in, Showdown)              │    │
│  │           AsKs vs QhQd → Board: Qc7h2s4d9c                     │    │
│  │           ⭐ Highlight Score: 0.95                              │    │
│  │           [▶ 재생] [📋 상세]                                    │    │
│  ├────────────────────────────────────────────────────────────────┤    │
│  │ [썸네일]  WSOP 2025 Day 5 Hand #89                              │    │
│  │           Phil Ivey wins 180BB (All-in)                        │    │
│  │           ...                                                  │    │
│  └────────────────────────────────────────────────────────────────┘    │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 5. Infrastructure

### 5.1 Docker Compose Services

| 서비스 | 이미지 | 포트 | 역할 |
|--------|--------|------|------|
| **nginx** | kaltura/nginx-vod-module | 80, 443 | HLS 스트리밍, 리버스 프록시 |
| **backend** | Custom (FastAPI) | 7000 | REST API, WebSocket |
| **frontend** | Custom (Next.js) | 3000 | 웹 UI |
| **db** | postgres:16-alpine | 5432 | 메타데이터 저장 |
| **redis** | redis:7-alpine | 6379 | 캐싱, 세션 |
| **cloudflared** | cloudflare/cloudflared | - | 외부 접속 터널 |

### 5.2 CI/CD Pipeline

```yaml
# .github/workflows/deploy-ott.yml

name: Deploy OTT Platform

on:
  push:
    branches: [main]
    paths:
      - 'backend/**'
      - 'frontend/**'
      - 'deployment/**'

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Run Backend Tests
        run: pytest backend/tests/ -v --cov=backend
      - name: Run Frontend Tests
        run: npm test --prefix frontend

  build:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - name: Build and Push Images
        run: |
          docker build -t ghcr.io/${{ github.repository }}/backend:${{ github.sha }} -f deployment/backend/Dockerfile .
          docker build -t ghcr.io/${{ github.repository }}/frontend:${{ github.sha }} frontend/
          docker push ghcr.io/${{ github.repository }}/backend:${{ github.sha }}
          docker push ghcr.io/${{ github.repository }}/frontend:${{ github.sha }}

  deploy:
    needs: build
    runs-on: ubuntu-latest
    steps:
      - name: Deploy to Production
        run: |
          ssh ${{ secrets.DEPLOY_HOST }} "
            cd /opt/pokervod &&
            docker-compose -f docker-compose.ott.yml pull &&
            docker-compose -f docker-compose.ott.yml up -d
          "
```

---

## 6. Implementation Phases

### Phase 1: POC (Issues #14-#17)

| 이슈 | 제목 | 담당 |
|------|------|------|
| #14 | NAS 스캔 + PostgreSQL 저장 | Backend |
| #15 | HLS 스트리밍 (nginx-vod-module) | Infra |
| #16 | 기본 영상 브라우징 UI | Frontend |
| #17 | Firestore → PostgreSQL 마이그레이션 | Backend |

**목표**: NAS 영상 직접 스트리밍 + 기본 UI

### Phase 2: Core Features (Issues #18-#21)

| 이슈 | 제목 | 담당 |
|------|------|------|
| #18 | 핸드 타임라인 표시 | Frontend |
| #19 | 핸드 검색 API + UI | Full Stack |
| #20 | 하이라이트 점수 계산 | Backend |
| #21 | 플레이어 필터링 | Frontend |

**목표**: 핸드 단위 탐색 + 검색

### Phase 3: Enhancement (Issues #22-#25)

| 이슈 | 제목 | 담당 |
|------|------|------|
| #22 | 플레이어 프로필/통계 | Full Stack |
| #23 | 클립 추출 기능 | Backend |
| #24 | 즐겨찾기/북마크 | Frontend |
| #25 | 공유 링크 (딥링크) | Full Stack |

**목표**: 사용자 경험 향상

---

## 7. Risk Mitigation

| 리스크 | 영향도 | 완화 전략 |
|--------|--------|-----------|
| NAS 네트워크 병목 | 높음 | SSD 캐시 50GB, HLS 세그먼트 캐싱 |
| Gemini API 비용 | 중간 | 필요 시에만 분석, 배치 처리 |
| 동시 접속 제한 | 중간 | P2P Media Loader (선택) |
| 보안 | 높음 | Cloudflare WAF, Rate Limiting, HTTPS |

---

## 8. Success Metrics

| 메트릭 | 목표 | 측정 방법 |
|--------|------|-----------|
| 영상 탐색 시간 | 10분 → 30초 | 사용자 테스트 |
| 핸드 찾기 | 불가능 → 3초 | 검색 응답 시간 |
| 동시 접속자 | 10명+ | 로드 테스트 |
| 스트리밍 품질 | 1080p, 버퍼링 없음 | Video.js 통계 |
| 캐시 히트율 | 80%+ | Nginx 메트릭 |

---

## 9. Appendix

### A. 생성된 파일 목록

| 파일 | 상태 | 에이전트 |
|------|------|----------|
| `docker-compose.ott.yml` | ✅ 생성됨 | Deployment |
| `.env.ott.example` | ✅ 생성됨 | Deployment |
| `deployment/nginx/vod.conf` | ✅ 생성됨 | Deployment |
| `deployment/redis/redis.conf` | ✅ 생성됨 | Deployment |
| `deployment/backend/Dockerfile` | ✅ 생성됨 | Deployment |
| `docs/OTT_DEPLOYMENT_SUMMARY.md` | ✅ 생성됨 | Deployment |
| `scripts/deploy_ott.ps1` | ⬜ 예정 | Deployment |
| `backend/api/services/ott_*.py` | ⬜ 예정 | Backend |
| `frontend/` | ⬜ 예정 | Frontend |

### B. 참고 문서

- [PRD-0003-internal-ott-platform.md](./PRD-0003-internal-ott-platform.md) - 원본 PRD
- [OTT_DEPLOYMENT_SUMMARY.md](../../docs/OTT_DEPLOYMENT_SUMMARY.md) - 배포 요약
- [CLAUDE.md](../../CLAUDE.md) - 프로젝트 가이드

---

**작성자**: 병렬 에이전트 통합 (Plan + Backend + Frontend + Deployment)
**승인자**: -
**다음 단계**: Phase 1 POC 구현 시작
