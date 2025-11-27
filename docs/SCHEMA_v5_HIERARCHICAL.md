# Hierarchical Schema Design v5.0

## Design Philosophy

**NAS 폴더 구조를 따르는 계층적 데이터 모델**

기존 문제점:
- `hands_phh` 단일 컬렉션에 모든 데이터 집중 → 수백만 문서 시 성능 저하
- 파일 단위 관리 불가능 → "이 영상의 분석 결과만 삭제" 어려움
- 토너먼트/이벤트 계층 없음 → 분류/탐색 불편

해결 방향:
- **폴더 = Collection**, **파일 = Document** 개념 적용
- 파일 메타데이터와 분석 데이터 분리
- 계층적 경로로 데이터 격리 및 관리

---

## 1. NAS-Style Folder Structure

### Physical Storage (GCS)
```
gs://wsop-archive/
├── raw/                              # 원본 영상
│   ├── 2024/
│   │   ├── WSOP_Main_Event/
│   │   │   ├── Day1A/
│   │   │   │   ├── Table1/
│   │   │   │   │   └── session_001.mp4
│   │   │   │   └── Table2/
│   │   │   └── Day1B/
│   │   └── WSOP_PLO_Championship/
│   └── 2025/
│
├── processed/                        # 처리된 영상 (인코딩)
│   └── [same structure]
│
└── analysis/                         # 분석 결과 (JSON)
    └── [same structure]
        └── session_001/
            ├── metadata.json         # 파일 메타데이터
            ├── hands.jsonl           # 핸드별 분석 데이터
            └── summary.json          # 영상 요약
```

### Firestore Collections (Mirroring GCS)
```
Firestore:
├── catalog/                          # 1차 분류: 카탈로그
│   └── {catalog_id}/                 # e.g., "wsop", "wpt", "ept"
│
├── tournaments/                      # 2차 분류: 토너먼트
│   └── {tournament_id}/              # e.g., "wsop_2025_main"
│
├── events/                           # 3차 분류: 이벤트
│   └── {event_id}/                   # e.g., "wsop_2025_main_day7"
│
├── files/                            # 파일 메타데이터 (영상 단위)
│   └── {file_id}/                    # 1:1 with GCS file
│
└── hands/                            # 핸드 분석 데이터 (파일별 서브컬렉션)
    └── {file_id}/
        └── hands/                    # Subcollection
            └── {hand_number}/
```

---

## 2. Schema Definitions

### Level 1: Catalog (카탈로그)

**Collection**: `catalog/{catalog_id}`

```javascript
// catalog/wsop
{
  catalog_id: "wsop",

  // 기본 정보
  name: "World Series of Poker",
  short_name: "WSOP",
  organizer: "Caesars Entertainment",

  // 분류
  type: "tournament_series",      // tournament_series, cash_game, training
  game_types: ["NLHE", "PLO", "Mixed"],

  // 저장소 경로
  storage: {
    gcs_bucket: "wsop-archive",
    base_path: "raw/wsop/"
  },

  // 통계 (집계)
  stats: {
    total_tournaments: 15,
    total_files: 1250,
    total_hands: 125000,
    total_duration_hours: 8500,
    storage_size_tb: 45.2
  },

  created_at: Timestamp,
  updated_at: Timestamp
}
```

### Level 2: Tournament (토너먼트)

**Collection**: `tournaments/{tournament_id}`

```javascript
// tournaments/wsop_2025_main
{
  tournament_id: "wsop_2025_main",
  catalog_id: "wsop",                 // Parent reference

  // 토너먼트 정보
  name: "WSOP 2025 Main Event",
  year: 2025,
  event_name: "Main Event",
  event_number: 76,

  // 게임 설정
  game_type: "NLHE",
  buy_in: 10000,
  starting_stack: 60000,

  // 블라인드 구조 (전체)
  blind_structure: [
    { level: 1, sb: 100, bb: 200, ante: 0, duration_min: 60 },
    { level: 2, sb: 150, bb: 300, ante: 0, duration_min: 60 },
    { level: 3, sb: 200, bb: 400, ante: 50, duration_min: 60 },
    // ...
  ],

  // 저장소 경로
  storage: {
    gcs_path: "raw/2025/WSOP_Main_Event/",
    analysis_path: "analysis/2025/WSOP_Main_Event/"
  },

  // 통계
  stats: {
    total_events: 10,             // Day1A, Day1B, ... Final Table
    total_files: 85,
    total_hands: 8500,
    total_duration_hours: 620
  },

  // 메타
  status: "completed",            // scheduled, in_progress, completed
  created_at: Timestamp,
  updated_at: Timestamp
}
```

### Level 3: Event (이벤트/세션)

**Collection**: `events/{event_id}`

```javascript
// events/wsop_2025_main_day7_ft
{
  event_id: "wsop_2025_main_day7_ft",
  tournament_id: "wsop_2025_main",   // Parent reference
  catalog_id: "wsop",

  // 이벤트 정보
  name: "Day 7 - Final Table",
  day: 7,
  session: "final_table",
  date: "2025-07-16",

  // 테이블 정보
  tables: [
    { table_id: "ft_main", table_number: 1, is_feature: true }
  ],

  // 블라인드 (이 세션의 시작 레벨)
  starting_blind_level: 38,
  starting_blinds: { sb: 400000, bb: 800000, ante: 100000 },

  // 저장소
  storage: {
    gcs_path: "raw/2025/WSOP_Main_Event/Day7_FinalTable/",
    file_count: 3
  },

  // 통계
  stats: {
    total_files: 3,
    total_hands: 127,
    total_duration_hours: 12.5,
    players_remaining: 9
  },

  created_at: Timestamp,
  updated_at: Timestamp
}
```

### Level 4: File (파일 메타데이터)

**Collection**: `files/{file_id}`

```javascript
// files/wsop_2025_main_day7_ft_001
{
  file_id: "wsop_2025_main_day7_ft_001",

  // 계층 참조 (역추적용)
  hierarchy: {
    catalog_id: "wsop",
    tournament_id: "wsop_2025_main",
    event_id: "wsop_2025_main_day7_ft"
  },

  // ========== 파일 메타데이터 ==========
  file: {
    // 원본 파일 정보
    original_name: "WSOP 2025 Main Event Final Table Part 1.mp4",
    gcs_uri: "gs://wsop-archive/raw/2025/WSOP_Main_Event/Day7_FinalTable/part1.mp4",

    // 기술 정보
    size_bytes: 12884901888,        // 12GB
    size_gb: 12.0,
    duration_sec: 14400,            // 4 hours
    duration_formatted: "04:00:00",

    // 비디오 속성
    video: {
      codec: "h264",
      resolution: "1920x1080",
      fps: 30,
      bitrate_mbps: 8.5
    },

    // 오디오 속성
    audio: {
      codec: "aac",
      channels: 2,
      sample_rate: 48000
    },

    // 파일 해시 (중복 검사용)
    checksum: {
      md5: "abc123...",
      sha256: "def456..."
    }
  },

  // ========== 분석 상태 ==========
  analysis: {
    status: "completed",            // pending, processing, completed, failed

    // 분석 설정
    config: {
      model: "gemini-2.0-flash-exp",
      prompt_version: "v4",
      chunk_minutes: 30,
      overlap_seconds: 120
    },

    // 분석 결과 요약
    result: {
      hands_detected: 42,
      confidence_avg: 0.89,
      processing_time_sec: 1850,
      chunks_processed: 9,
      errors: []
    },

    // 타임스탬프
    started_at: Timestamp,
    completed_at: Timestamp
  },

  // ========== 컨텐츠 요약 (검색용) ==========
  content_summary: {
    // 플레이어
    players: ["Phil Ivey", "Daniel Negreanu", "Phil Hellmuth"],
    player_count: 9,

    // 하이라이트
    highlights: [
      { hand: 15, type: "all_in", description: "Phil Ivey doubles up" },
      { hand: 32, type: "elimination", description: "Phil Hellmuth eliminated" }
    ],

    // 태그
    tags: ["final_table", "high_stakes", "all_in"],

    // 블라인드 범위
    blind_range: {
      start: { level: 38, sb: 400000, bb: 800000 },
      end: { level: 42, sb: 600000, bb: 1200000 }
    }
  },

  // 메타
  created_at: Timestamp,
  updated_at: Timestamp,
  _schema_version: "v5.0"
}
```

### Level 5: Hands (핸드 분석 데이터)

**Subcollection**: `files/{file_id}/hands/{hand_number}`

```javascript
// files/wsop_2025_main_day7_ft_001/hands/015
{
  hand_number: 15,
  file_id: "wsop_2025_main_day7_ft_001",   // Parent reference

  // ========== PHH 표준 필드 ==========
  phh: {
    variant: "NT",
    antes: [100000, 100000, 100000, 100000, 100000, 100000],
    blinds_or_straddles: [400000, 800000, 0, 0, 0, 0],
    starting_stacks: [15000000, 28000000, 12000000, 45000000, 8000000, 22000000],
    finishing_stacks: [0, 56000000, 12000000, 45000000, 8000000, 22000000],

    players: ["Phil Ivey", "Daniel Negreanu", "Player3", "Player4", "Player5", "Player6"],

    actions: [
      "d dh p1 AsKs",
      "d dh p2 QhQd",
      "p3 f",
      "p4 f",
      "p5 f",
      "p6 cbr 2000000",
      "p1 cbr 6000000",
      "p2 cbr 15000000",
      "p6 f",
      "p1 cbr 15000000",    // All-in
      "p2 cc",
      "d db Qc7h2s",
      "d db 4d",
      "d db 9c"
    ]
  },

  // ========== 영상 타임스탬프 ==========
  video: {
    start_sec: 3245.5,
    end_sec: 3412.8,
    duration_sec: 167.3,

    // 키 모먼트
    moments: [
      { sec: 3280, event: "all_in", player: "Phil Ivey" },
      { sec: 3320, event: "call", player: "Daniel Negreanu" },
      { sec: 3400, event: "showdown" }
    ]
  },

  // ========== 분석 결과 ==========
  analysis: {
    // 승자 정보
    winner: {
      name: "Daniel Negreanu",
      position: "BB",
      hand_rank: "Three of a Kind",
      hand_cards: ["Qh", "Qd"],
      win_method: "SHOWDOWN"
    },

    // 팟 정보
    pot: {
      size_chips: 30600000,
      size_bb: 38.25,
      side_pots: []
    },

    // 핸드 특성
    characteristics: {
      street_reached: "RIVER",
      is_all_in: true,
      is_showdown: true,
      is_three_bet_pot: true,
      is_four_bet_pot: true,
      player_count: 6,
      players_to_flop: 2
    },

    // 포지션 분석
    positions: {
      preflop_aggressor: "Phil Ivey",
      preflop_aggressor_position: "SB",
      final_aggressor: "Phil Ivey"
    },

    // 보드 분석
    board: {
      cards: ["Qc", "7h", "2s", "4d", "9c"],
      texture: "rainbow",
      paired: false,
      straight_possible: false,
      flush_possible: false
    },

    // 컨텐츠 점수
    content: {
      highlight_score: 0.95,
      is_elimination: false,
      is_double_up: true,
      drama_level: "high",
      tags: ["all_in", "4bet_pot", "double_up", "showdown"]
    },

    // 신뢰도
    confidence: 0.92,
    validation_status: "passed"
  },

  // 메타
  created_at: Timestamp,
  _schema_version: "v5.0"
}
```

---

## 3. Query Patterns

### Pattern 1: 폴더 탐색 (NAS 스타일)

```python
# 카탈로그 목록
catalogs = db.collection('catalog').stream()

# 특정 카탈로그의 토너먼트 목록
tournaments = db.collection('tournaments') \
    .where('catalog_id', '==', 'wsop') \
    .order_by('year', 'desc') \
    .stream()

# 특정 토너먼트의 이벤트 목록
events = db.collection('events') \
    .where('tournament_id', '==', 'wsop_2025_main') \
    .order_by('day') \
    .stream()

# 특정 이벤트의 파일 목록
files = db.collection('files') \
    .where('hierarchy.event_id', '==', 'wsop_2025_main_day7_ft') \
    .stream()
```

### Pattern 2: 파일 단위 핸드 조회

```python
# 특정 파일의 모든 핸드
file_id = "wsop_2025_main_day7_ft_001"
hands = db.collection('files').document(file_id) \
    .collection('hands') \
    .order_by('hand_number') \
    .stream()

# 특정 파일의 하이라이트 핸드만
highlights = db.collection('files').document(file_id) \
    .collection('hands') \
    .where('analysis.content.highlight_score', '>', 0.8) \
    .order_by('analysis.content.highlight_score', 'desc') \
    .stream()
```

### Pattern 3: 파일 단위 삭제 (핵심 장점!)

```python
# 특정 파일과 모든 핸드 삭제
def delete_file_analysis(file_id: str):
    file_ref = db.collection('files').document(file_id)

    # 1. 서브컬렉션 핸드 삭제
    hands = file_ref.collection('hands').stream()
    for hand in hands:
        hand.reference.delete()

    # 2. 파일 문서 삭제
    file_ref.delete()

    # 3. 부모 통계 업데이트
    update_parent_stats(file_id)
```

### Pattern 4: 전체 검색 (BigQuery 연동)

```sql
-- BigQuery: 모든 Phil Ivey 핸드 (cross-file search)
SELECT
    f.hierarchy.tournament_id,
    f.file_id,
    h.hand_number,
    h.analysis.pot.size_bb,
    h.analysis.winner.name
FROM `project.wsop.hands_flat` h
JOIN `project.wsop.files` f ON h.file_id = f.file_id
WHERE 'Phil Ivey' IN UNNEST(h.phh.players)
  AND h.analysis.characteristics.is_all_in = TRUE
ORDER BY h.analysis.pot.size_bb DESC
LIMIT 100;
```

---

## 4. Data Flow Architecture

```
┌──────────────────────────────────────────────────────────────────────┐
│                         GCS (Source of Truth)                         │
│  gs://wsop-archive/raw/{year}/{tournament}/{event}/{file}.mp4        │
└──────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌──────────────────────────────────────────────────────────────────────┐
│                         Video Analyzer                                │
│  1. Parse GCS path → Extract hierarchy                               │
│  2. Extract file metadata (ffprobe)                                  │
│  3. Analyze video (Gemini) → Hands                                   │
└──────────────────────────────────────────────────────────────────────┘
                                    │
                    ┌───────────────┼───────────────┐
                    ▼               ▼               ▼
┌─────────────────────┐  ┌─────────────────┐  ┌─────────────────────┐
│   Firestore OLTP    │  │   GCS Analysis  │  │   BigQuery OLAP     │
│                     │  │                 │  │                     │
│ catalog/            │  │ analysis/       │  │ wsop.catalog        │
│ tournaments/        │  │   {path}/       │  │ wsop.tournaments    │
│ events/             │  │     metadata.json│  │ wsop.events         │
│ files/              │  │     hands.jsonl │  │ wsop.files          │
│   └── hands/        │  │     summary.json│  │ wsop.hands_flat     │
└─────────────────────┘  └─────────────────┘  └─────────────────────┘
         │                                              │
         │              Real-time queries               │
         ├──────────────────────────────────────────────┤
         │                                              │
         ▼                                              ▼
┌─────────────────────┐                    ┌─────────────────────┐
│   Admin Dashboard   │                    │   Analytics/ML      │
│   - Browse files    │                    │   - Player stats    │
│   - View hands      │                    │   - Trend analysis  │
│   - Manage analysis │                    │   - Recommendations │
└─────────────────────┘                    └─────────────────────┘
```

---

## 5. File Naming Convention

### GCS Path Structure
```
gs://{bucket}/{stage}/{year}/{tournament}/{event}/{table}/{filename}

Examples:
gs://wsop-archive/raw/2025/WSOP_Main_Event/Day7_FinalTable/Table1/session_001.mp4
gs://wsop-archive/raw/2025/WSOP_Main_Event/Day1A/Table15/session_001.mp4
gs://wsop-archive/processed/2025/WSOP_Main_Event/Day7_FinalTable/Table1/session_001_720p.mp4
```

### File ID Generation
```python
def generate_file_id(gcs_uri: str) -> str:
    """
    GCS URI에서 file_id 생성

    gs://wsop-archive/raw/2025/WSOP_Main_Event/Day7_FinalTable/Table1/session_001.mp4
    → wsop_2025_main_day7_ft_t1_001
    """
    # Parse path components
    parts = parse_gcs_path(gcs_uri)

    # Generate normalized ID
    file_id = f"{parts['catalog']}_{parts['year']}_{parts['event_short']}_" \
              f"{parts['day_short']}_{parts['table_short']}_{parts['session']}"

    return file_id.lower().replace(' ', '_')
```

### Hierarchy ID Rules
```
catalog_id:    lowercase, underscore   (wsop, wpt, ept)
tournament_id: {catalog}_{year}_{event_short}   (wsop_2025_main)
event_id:      {tournament}_{day}_{session}     (wsop_2025_main_day7_ft)
file_id:       {event}_{table}_{sequence}       (wsop_2025_main_day7_ft_t1_001)
```

---

## 6. Benefits of This Design

### 1. 데이터 격리
```
# 파일 단위 삭제 → 관련 핸드만 영향
delete_file("wsop_2025_main_day7_ft_001")
# 다른 파일의 핸드는 무관

# 토너먼트 단위 백업
export_tournament("wsop_2025_main")
# 해당 토너먼트 파일만 export
```

### 2. 쿼리 성능
```
# Before: 전체 hands_phh 스캔 (100만 문서)
hands_ref.where('_video_id', '==', video_id)  # O(n)

# After: 파일 서브컬렉션만 스캔 (50 문서)
files/file_id/hands/  # O(1) lookup + O(k) where k << n
```

### 3. 관리 용이성
```
# 폴더처럼 탐색
WSOP (catalog)
└── WSOP 2025 Main Event (tournament)
    └── Day 7 Final Table (event)
        └── Part 1 (file) - 42 hands
        └── Part 2 (file) - 38 hands
        └── Part 3 (file) - 47 hands
```

### 4. 비용 최적화
```
# Firestore: 파일당 서브컬렉션 → 읽기 비용 최소화
# BigQuery: 배치 분석용 → 대량 쿼리 저렴
# GCS: 원본/분석 결과 분리 저장 → 스토리지 클래스 최적화
```

---

## 7. NAS Source Tracking

### Source Configuration

분석 파이프라인이 Local NAS → GCS → Gemini 구조로 변경됨에 따라, 파일 출처 정보를 추적합니다.

**Environment Variables:**
```bash
# .env (SENSITIVE - DO NOT COMMIT)
NAS_HOST=GGPWSOP
NAS_SHARE=docker/GGPNAs/ARCHIVE
NAS_USERNAME=<stored_securely>
NAS_PASSWORD=<stored_securely>

GCS_TEMP_BUCKET=wsop-archive-temp
GCS_ARCHIVE_BUCKET=wsop-archive
GCS_CLEANUP_AFTER_ANALYSIS=true
```

### Source Schema in files/{file_id}

```javascript
{
  // ... existing fields ...

  source: {
    type: "nas",                    // "nas", "gcs_direct", "upload"

    // NAS origin
    original_path: "\\\\GGPWSOP\\docker\\GGPNAs\\ARCHIVE\\2025\\WSOP_Main\\Day7\\session.mp4",
    nas_host: "GGPWSOP",
    nas_share: "docker/GGPNAs/ARCHIVE",

    // GCS locations
    temp_gcs_uri: "gs://wsop-archive-temp/wsop_2025_main_day7_001.mp4",
    final_gcs_uri: "gs://wsop-archive/raw/2025/WSOP_Main/Day7/session.mp4",

    // Processing timestamps
    discovered_at: Timestamp,       // NAS 스캔 시점
    uploaded_at: Timestamp,         // GCS 업로드 완료
    analyzed_at: Timestamp,         // Gemini 분석 완료
    archived_at: Timestamp,         // 영구 저장소 이동
    cleaned_up_at: Timestamp        // 임시 파일 삭제
  }
}
```

### Analysis Pipeline Flow

```
┌─────────────────────────────────────────────────────────────────────┐
│ Local NAS (\\GGPWSOP\docker\GGPNAs\ARCHIVE\)                        │
│ - Recursive scan for video files                                    │
│ - Extract hierarchy from folder structure                           │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│ GCS Temp Bucket (gs://wsop-archive-temp/)                           │
│ - Resumable upload for large files                                  │
│ - Lifecycle rule: auto-delete after 7 days                          │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│ Gemini Analysis                                                     │
│ - LongVideoAnalyzer with chunking                                   │
│ - Save to Firestore (v5.0 schema)                                   │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│ Cleanup / Archive                                                   │
│ - Option A: Delete temp file (default)                              │
│ - Option B: Move to permanent archive bucket                        │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 8. Migration from v3.0

```python
# 기존 hands_phh → 새 구조 마이그레이션

def migrate_hand(old_hand: dict) -> None:
    # 1. video_id에서 hierarchy 추출
    video_id = old_hand['_video_id']
    hierarchy = parse_video_id_to_hierarchy(video_id)

    # 2. files 문서 생성/업데이트
    file_ref = db.collection('files').document(video_id)
    if not file_ref.get().exists:
        file_ref.set(create_file_metadata(video_id, hierarchy))

    # 3. 핸드를 서브컬렉션으로 이동
    hand_number = old_hand['hand']
    new_hand = transform_to_v5_schema(old_hand)

    file_ref.collection('hands').document(str(hand_number)).set(new_hand)

    # 4. 기존 문서 삭제
    db.collection('hands_phh').document(old_hand['hand_id']).delete()
```
