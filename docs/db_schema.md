개발팀에게 즉시 전달하여 개발에 착수할 수 있도록, 기술적 엄밀함과 구현 로직이 완벽하게 정리된 **Project "The Nuts" - 데이터 아키텍처 및 스키마 PRD**를 작성해 드립니다.

이 문서는 백엔드 개발자(DB 설계 및 API 구현)와 AI 엔지니어(Gemini 파이프라인 구축)를 위한 상세 사양서입니다.

-----

# PRD: WSOP "The Nuts" - Data Schema & Backend Architecture

| 문서 정보 | 내용 |
| :--- | :--- |
| **프로젝트** | **WSOP Next-Gen MAM: "The Nuts"** |
| **문서 유형** | Technical Spec & Data Schema (Backend) |
| **작성일** | 2025-11-19 |
| **대상 독자** | Backend Lead, Data Architect, AI Engineer |
| **목표** | 포커 도메인에 특화된 NoSQL 스키마 설계 및 Hybrid Search 파이프라인 구축 |

-----

## 1\. 시스템 아키텍처 개요 (High-Level Architecture)

본 시스템은 **Event-Driven Architecture**를 기반으로 하며, 데이터의 정합성(Firestore)과 의미론적 검색(Vector Search)을 분리하여 운용한다.

1.  **Ingest Pipeline:** `GCS (Upload)` → `Cloud Functions (Trigger)` → `Vertex AI (Gemini Analysis)`.
2.  **Data Store (Dual Storage):**
      * **Firestore:** 영상 메타데이터, 정형화된 포커 핸드 데이터(JSON), 플레이어 프로필.
      * **Vertex AI Vector Search:** 핸드 요약문(Summary), 상황 묘사(Context)의 임베딩 벡터.
3.  **Serving Layer:** `Cloud Run (API Server)`가 프론트엔드의 요청을 받아 Firestore(필터)와 Vector Search(유사도) 결과를 병합(Merge)하여 반환.

-----

## 2\. 데이터베이스 스키마 상세 (Database Schema)

데이터베이스는 **Google Cloud Firestore**를 사용한다.
핵심 컬렉션은 `videos`, `hands`, `players` 3가지로 구성된다.

### 2.1. Collection: `videos` (영상 원본 관리)

  * **Document ID:** `video_id` (Unique String, e.g., `wsop_2003_main_fin`)
  * **역할:** 물리적 파일 정보 및 대회 메타데이터 관리.

<!-- end list -->

```typescript
interface VideoDocument {
  video_id: string;          // PK
  title: string;             // "2003 WSOP Main Event - Final Table"
  
  // [File Locations]
  gcs_uri_master: string;    // "gs://wsop-archive-cold/..." (Original MXF/MOV)
  gcs_uri_proxy: string;     // "gs://wsop-archive-proxy/..." (H.264 720p streamable)
  gcs_uri_hls: string;       // "gs://.../playlist.m3u8" (For web player seeking)

  // [Tournament Metadata]
  meta: {
    year: number;            // 2003 (Index: ASC/DESC)
    series: string;          // "WSOP Las Vegas", "WSOP Europe"
    event_name: string;      // "Event #1: Casino Employees"
    bracelet_event: boolean; // true
  };

  // [Technical Specs]
  specs: {
    duration_sec: number;
    fps: number;
    resolution_width: number;
    resolution_height: number;
  };

  // [Processing Status]
  status: "QUEUED" | "PROCESSING" | "ANALYZED" | "ERROR";
  error_log?: string;
  
  created_at: Timestamp;
  updated_at: Timestamp;
}
```

-----

### 2.2. Collection: `hands` (핵심 분석 데이터)

  * **Document ID:** `hand_id` (Unique String, e.g., `h_{video_id}_{timestamp}`)
  * **역할:** 영상 내에서 발생한 \*\*'한 판(One Hand)'\*\*의 논리적 데이터. 검색의 최소 단위.
  * **참고:** `videos`의 Sub-collection으로 두지 않고 **Root Collection**으로 설계하여, 전체 대회에 걸친 쿼리("역대 모든 Phil Ivey의 핸드") 성능을 최적화함.

<!-- end list -->

```typescript
interface HandDocument {
  hand_id: string;           // PK
  video_ref_id: string;      // FK -> videos.video_id
  
  // [Timeline & Segments]
  timestamp: {
    start_sec: number;       // 영상 내 시작 초 (float)
    end_sec: number;         // 영상 내 끝 초 (float)
    key_moments: {           // UI 마커 표시용
      flop_sec?: number;
      turn_sec?: number;
      river_sec?: number;
      showdown_sec?: number;
    };
  };

  // [Game Context]
  context: {
    blind_level: string;     // "10k/20k"
    ante: number;
    stage: "Prelim" | "Final Table" | "Heads-up";
    pot_total: number;       // 최종 팟 사이즈 (칩 단위)
    winning_hand_rank: string; // "Full House", "High Card", etc.
  };

  // [Players & Cards - OCR/Vision Result]
  // Array of players involved in this specific hand
  players: Array<{
    player_id: string;       // FK -> players.player_id (Normalized Name)
    display_name: string;    // 화면 자막에 나온 이름 ("Chris M.")
    position: string;        // "BTN", "SB", "BB", "UTG"...
    hole_cards: string[];    // ["Ah", "Ks"] (Standard Notation: Rank+Suit)
    is_winner: boolean;      // 승리 여부
    win_amount: number;      // 획득 칩
    hand_strength_rating: number; // 0.0 ~ 1.0 (AI가 판단한 핸드 파워)
  }>;

  // [Board Cards]
  board: {
    flop: string[];          // ["2d", "5c", "9h"]
    turn: string[];          // ["Kd"]
    river: string[];         // ["As"]
  };

  // [Vector Search Payload]
  // 이 필드의 내용은 Vertex AI Vector Store에 임베딩되어 저장됨
  ai_analysis: {
    summary: string;         // "Chris Moneymaker bluffs Sam Farha with King high..."
    tags: string[];          // ["Bluff", "All-in", "Bad Beat", "Slow Roll"]
    mood_score: number;      // 0~100 (관중 소음, 해설 톤 기반 긴장도)
    vector_id?: string;      // Reference ID to Vector DB
  };
}
```

-----

### 2.3. Collection: `players` (선수 프로필 관리)

  * **역할:** 이름 이형(Alias) 처리 및 선수별 통계 관리.

<!-- end list -->

```typescript
interface PlayerDocument {
  player_id: string;         // PK (Normalized: "daniel_negreanu")
  name: string;              // "Daniel Negreanu"
  aliases: string[];         // ["Kid Poker", "DNegs"]
  
  // [Stats in our Archive]
  total_hands_recorded: number;
  vpip_avg: number;          // 자발적 팟 참여율 (Analytics용)
  bluff_frequency: number;   // 블러핑 빈도 (AI 분석 기반)
  
  profile_image_uri: string; // UI 표시용
}
```

-----

## 3\. 개발 가이드라인 (Implementation Guide)

### 3.1. 포커 데이터 표준 표기법 (Standard Notation)

개발 및 데이터 분석의 통일성을 위해 아래 규칙을 **엄격히 준수**한다.

  * **카드 표기:** `Rank` (대문자) + `Suit` (소문자)
      * Rank: `2, 3, 4, 5, 6, 7, 8, 9, T, J, Q, K, A`
      * Suit: `s` (Spades), `h` (Hearts), `d` (Diamonds), `c` (Clubs)
      * *Example:* 스페이드 에이스 = `As` (O), `AS` (X), `A♠` (Display Only)
  * **유효성 검사:** DB 입력 전 정규식 `^([2-9TJQKA][shdc])$` 검증 필수.

### 3.2. 하이브리드 검색 로직 (Search Logic)

API 서버(`GET /api/search`)는 다음과 같은 순서로 동작해야 한다.

1.  **Step 1: 텍스트/이미지 쿼리의 벡터화**
      * 사용자 입력: *"Phil Ivey가 잭파켓(JJ)으로 지는 장면"*
      * Gemini: 텍스트를 Vector Embedding으로 변환 + 필터 조건 추출(`players: "Phil Ivey"`, `hole_cards: ["Js", "Jc"]` 등).
2.  **Step 2: Vector Search (Semantic)**
      * Vertex AI에서 임베딩 유사도가 높은 `hand_id` 리스트 추출.
3.  **Step 3: Firestore Query (Filter)**
      * `hands` 컬렉션에서 `hole_cards`가 `JJ`를 포함하는지 정확히 필터링.
4.  **Step 4: Merge & Rank**
      * 두 결과의 교집합을 리턴하며, `mood_score`가 높은 순(가장 흥미진진한 순)으로 정렬.

### 3.3. AI 파이프라인 (Gemini Prompt Engineering)

개발자는 Gemini API 호출 시 `response_mime_type="application/json"`을 설정하고, 아래와 유사한 시스템 프롬프트를 사용해야 한다.

> **System Prompt:**
> "당신은 세계 최고의 포커 분석가입니다. 주어진 영상을 프레임 단위로 분석하여, 정확한 포커 핸드 히스토리를 작성하십시오.
>
> 1.  OCR을 통해 모든 플레이어의 홀 카드(Hole Cards)를 `Rank+Suit` 포맷으로 추출하십시오.
> 2.  보드(Board)에 깔리는 커뮤니티 카드를 타임스탬프와 함께 기록하십시오.
> 3.  베팅 액션을 분석하여 누가 공격적(Aggressive)이었는지 파악하십시오.
> 4.  결과는 반드시 지정된 JSON 스키마(`HandDocument`)에 맞춰 출력하십시오."

-----

## 4\. 인덱싱 전략 (Firestore Indexes)

성능 최적화를 위해 `firestore.indexes.json`에 다음 복합 인덱스를 미리 생성해야 한다.

1.  **선수별 핸드 조회 (시간순):**
      * `players.player_id` (ASC) + `context.stage` (ASC) + `timestamp.start_sec` (DESC)
2.  **대회별 흥미진진한 장면 정렬:**
      * `video_ref_id` (ASC) + `ai_analysis.mood_score` (DESC)
3.  **특정 핸드 족보 검색:**
      * `context.winning_hand_rank` (ASC) + `ai_analysis.mood_score` (DESC)

-----

## 5\. 마일스톤 및 우선순위 (Priority)

1.  **Phase 1 (Core Data):** `videos` 업로드 및 Gemini를 통한 `hands` JSON 데이터 자동 생성 파이프라인 구축. (Vector Search 제외)
2.  **Phase 2 (Search):** 카드 표기법(`As`, `Kh`) 기반의 정확한 필터링 검색(SQL-like) 구현.
3.  **Phase 3 (AI Semantic):** `ai_analysis.summary` 필드를 벡터화하여 "분위기 검색" 기능 추가 및 프론트엔드 연동.

-----

**[담당자 요청사항]**
개발 리드께서는 위 스키마(`interface`)를 기반으로 Firestore 모델을 즉시 생성하고, GCS 트리거 함수(`main.py`) 작성을 시작해 주십시오.