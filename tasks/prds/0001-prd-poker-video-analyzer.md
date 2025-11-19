# PRD-0001: Gemini 기반 포커 영상 분석 웹 애플리케이션

**작성일**: 2025-11-18 (최종 업데이트: 2025-11-19)
**버전**: 2.0
**상태**: Phase 1 (구현) - Firestore 통합 및 배포 준비

---

## 1. 프로젝트 개요

### 목적 (Purpose)
Qwen3-VL 비전 모델을 활용하여 녹화된 포커 게임 영상을 분석하고, 카드 인식 및 핸드 승률을 자동으로 계산하는 웹 기반 분석 도구 개발

### 해결하려는 문제
- 포커 플레이어들이 과거 게임을 복기할 때 수동으로 카드와 액션을 기록해야 하는 번거로움
- 실제 게임 상황에서의 정확한 승률 계산 어려움
- 비디오 분석을 위한 전문 소프트웨어 부재 및 높은 진입 장벽

### 타겟 사용자
- 초급/중급 포커 플레이어 (학습 및 복기 목적)
- 온라인 스트리머 (콘텐츠 제작 후 분석)
- 개인 학습자 (홈 게임 분석)

---

## 2. 핵심 기능 (Core Features)

### 2.1 영상 업로드 및 전처리
- **기능**: MP4, AVI, MOV 형식의 포커 게임 영상 업로드 (최대 500MB)
- **요구사항**:
  - 드래그 앤 드롭 업로드 UI
  - 영상 미리보기 및 기본 정보 표시 (해상도, 길이, fps)
  - 프레임 추출 및 전처리 파이프라인
- **성공 지표**: 5분 영상 업로드 → 30초 이내 전처리 완료

### 2.2 카드 인식 및 핸드 분석 (우선순위 1)
- **기능**: Qwen3-VL을 사용한 자동 카드 인식
  - 커뮤니티 카드 (플롭/턴/리버) 인식
  - 플레이어 홀 카드 인식 (공개된 경우)
  - 각 라운드별 핸드 구성 분석
- **요구사항**:
  - 프레임별 카드 위치 바운딩 박스 표시
  - OCR 기반 카드 슈트(♠♥♦♣) 및 랭크(A-K) 인식
  - 인식 신뢰도 점수 표시 (0-100%)
- **성공 지표**:
  - 카드 인식 정확도 95% 이상
  - 단일 프레임 분석 시간 < 2초

### 2.3 핸드 승률 계산
- **기능**: 인식된 카드 기반 실시간 승률 계산
  - 프리플롭/플롭/턴/리버 각 단계별 승률
  - 상대 핸드 범위 추정 (Range Estimation)
  - 아웃(Outs) 및 포트 오즈(Pot Odds) 계산
- **요구사항**:
  - Monte Carlo 시뮬레이션 (최소 10,000회 반복)
  - 승률 시각화 (프로그레스 바, 그래프)
- **성공 지표**: 승률 계산 시간 < 3초 (10K 시뮬레이션 기준)

### 2.4 분석 결과 리포트
- **기능**: 타임라인 기반 분석 결과 제공
  - 영상 타임라인과 연동된 카드 변화 시각화
  - 각 라운드별 핸드 히스토리 요약
  - PDF/JSON 형식 리포트 다운로드
- **요구사항**:
  - 인터랙티브 타임라인 UI (재생/일시정지/구간 이동)
  - 주요 액션 포인트 마커 표시 (베팅/폴드 시점)
- **성공 지표**: 사용자가 3분 이내에 핵심 인사이트 파악 가능

### 2.5 Firestore 영구 저장소 (신규 - v2.0)
- **기능**: 서버 재시작에도 데이터 유지
  - 영상 메타데이터 저장 (`videos` 컬렉션)
  - 핸드 데이터 저장 (`hands` 컬렉션)
  - 선수 프로필 저장 (`players` 컬렉션)
  - 작업 상태 저장 (`jobs` 컬렉션)
- **요구사항**:
  - Dual-write 패턴으로 안전한 마이그레이션
  - Firestore → In-memory fallback (고가용성)
  - Read-verify 단계로 데이터 일관성 검증
- **성공 지표**:
  - Firestore write latency < 500ms/hand
  - Firestore query latency < 200ms (100 hands 조회)
  - 서버 재시작 후 모든 작업 상태 복원
  - 데이터 일관성 100% (JSONL vs Firestore)

### 2.6 칩 표기법 통일 (신규 - v2.0)
- **기능**: 모든 칩 관련 필드를 명확한 형식으로 통일
  - 기존: `pot_size_bb: 150` (모호함)
  - 개선: `pot_size_display: "1500 (150 bb)"` (명확함)
- **요구사항**:
  - 모든 API 응답에 `{field}_display` 필드 추가
  - JSONL 출력 형식에 반영
  - Pydantic 스키마에 계산 속성 추가
- **예시**:
  ```json
  {
    "pot_size_chips": 1500,
    "pot_size_bb": 150,
    "pot_size_display": "1500 (150 bb)"
  }
  ```
- **성공 지표**: 모든 칩 관련 필드가 통일된 형식으로 표시

---

## 3. 기술 스택

### 프론트엔드
- **프레임워크**: Next.js 15 (App Router)
- **UI 라이브러리**: React 19, TailwindCSS
- **상태 관리**: Zustand
- **비디오 플레이어**: Video.js 또는 Plyr
- **차트**: Recharts (승률 시각화)

### 백엔드
- **프레임워크**: FastAPI (Python 3.12+)
- **AI 모델**: Google Gemini 1.5 Flash (API 기반, 2.5 출시 시 업그레이드)
- **비디오 처리**: Gemini 네이티브 비디오 이해 (프레임 추출 불필요)
- **데이터베이스**: **Google Cloud Firestore** (NoSQL, 영구 저장소)
  - `videos` 컬렉션: 영상 메타데이터
  - `hands` 컬렉션: 핸드 분석 결과
  - `players` 컬렉션: 선수 프로필 및 통계
  - `jobs` 컬렉션: 작업 상태 관리
- **승률 계산**: PyPokerEngine 또는 커스텀 Monte Carlo (향후 구현)
- **API**: RESTful API + WebSocket (실시간 진행 상황)
- **캐싱**:
  - File URI Cache (48h TTL, 재업로드 방지)
  - Context Cache (1h TTL, API 비용 75% 절감)

### 인프라
- **배포**: Docker + Docker Compose + Cloud Run
- **데이터베이스**: Google Cloud Firestore (프로덕션)
- **스토리지**: 로컬 파일 시스템 (개발) → GCS (프로덕션)
- **CI/CD**: GitHub Actions (자동 빌드/배포)
- **모니터링**: Google Cloud Logging + Monitoring
- **API 비용**: 5분 영상당 약 $0.0097 (캐싱 적용 시 37% 절감)
- **GPU**: 불필요 (Gemini API가 처리)

### 참고 자료
- [Gemini API - Video Understanding](https://ai.google.dev/gemini-api/docs/video-understanding) - 공식 비디오 이해 문서
- [neuron_poker](https://github.com/dickreuter/neuron_poker) - Monte Carlo 승률 계산
- [PokerKit](https://github.com/uoftcprg/pokerkit) - 핸드 평가 라이브러리 (IEEE 2025)

---

## 4. 사용자 플로우

```
1. 영상 업로드
   ↓
2. 전처리 및 프레임 추출 (로딩 화면)
   ↓
3. Qwen3-VL 카드 인식 (프로그레스 바)
   ↓
4. 분석 결과 대시보드 표시
   - 타임라인
   - 카드 인식 결과
   - 승률 그래프
   ↓
5. 리포트 다운로드 (선택)
```

---

## 5. 비기능 요구사항 (Non-Functional Requirements)

### 성능
- 5분 영상 분석 완료: < 10초 (Gemini API 호출 시)
- 동시 사용자: 10명 (초기 목표, API rate limit 고려)
- 응답 시간: FastAPI 엔드포인트 < 500ms (Gemini 호출 제외)
- Gemini API 호출: 5-10초 (네트워크 상태에 따라 변동)

### 보안
- 업로드된 영상 자동 삭제 (분석 완료 후 24시간)
- 로컬 우선 처리 (프라이버시 보장)
- HTTPS 강제 (배포 시)

### 확장성
- 향후 실시간 스트리밍 분석 지원 확장 가능
- 다중 플레이어 추적 기능 확장 가능

---

## 6. 제약사항 및 가정

### 제약사항
- Gemini API 키 필수 (Google AI Studio 무료 tier 사용 가능)
- 안정적인 인터넷 연결 필요 (API 호출용)
- 영상 해상도 최소 720p 이상 (카드 인식 정확도 확보)
- 카메라 각도: 탑다운 뷰(Top-down view) 또는 플레이어 POV만 지원
- 초기 버전은 텍사스 홀덤(Texas Hold'em)만 지원
- 프라이버시: 영상이 Google 서버로 전송됨 (24시간 보관 정책 권장)

### 가정
- 사용자가 업로드하는 영상은 카드가 명확히 보이는 품질
- 영상에 필터/효과가 과도하게 적용되지 않음
- 플레이어가 핸드를 공개한 구간만 분석 (홀카드 인식)

---

## 7. 데이터 모델 (신규 - v2.0)

### Firestore Collections

#### 7.1 `videos` 컬렉션 (영상 메타데이터)
```typescript
interface VideoDocument {
  video_id: string;              // PK
  original_filename: string;     // "poker_game_01.mp4"
  upload_path: string;           // "uploads/video_xyz.mp4"
  gcs_uri?: string;              // "gs://..." (Phase 6)

  tournament: {
    id: string;                  // "WSOP_2024"
    event_name: string;          // "Main Event"
    day: number;                 // 1
    table_no: number;            // 1
    year: number;                // 2024 (인덱스)
  };

  specs: {
    duration_sec: number;        // 600
    file_size_bytes: number;     // 1500000000
    format: string;              // "mp4"
    resolution: string;          // "1920x1080"
  };

  // Processing status (JobService 통합)
  status: "UPLOADED" | "ANALYZING" | "COMPLETED" | "FAILED";
  progress: number;              // 0-100
  current_step?: string;
  error_message?: string;
  hands_count?: number;

  // Cache metadata
  gemini_file_uri?: string;      // File cache
  context_cache_id?: string;     // Context cache
  cache_expires_at?: Timestamp;

  created_at: Timestamp;
  updated_at: Timestamp;
}
```

#### 7.2 `hands` 컬렉션 (핸드 분석 결과)
```typescript
interface HandDocument {
  hand_id: string;               // PK: "h_{video_id}_{hand_number}"
  video_id: string;              // FK → videos.video_id (인덱스)
  hand_number: number;           // 1, 2, 3...

  timeline: {
    start_sec: number;           // 20.5
    end_sec: number;             // 125.0
    key_moments: {
      flop_sec?: number;         // 25.0
      turn_sec?: number;         // 30.0
      river_sec?: number;        // 35.0
      showdown_sec?: number;     // 40.0
    };
  };

  board: {
    flop: string[];              // ["Ah", "Kd", "7c"]
    turn: string[];              // ["2d"]
    river: string[];             // ["2s"]
  };

  players: Array<{
    name: string;                // "Player 1"
    position?: string;           // "BTN", "SB", "BB"
    hole_cards?: string[];       // ["As", "Ks"]
    stack_chips?: number;        // 15000
    stack_bb?: number;           // 150.0
    stack_display?: string;      // "15000 (150 bb)" (계산 속성)
    actions?: Array<{
      street: "PREFLOP" | "FLOP" | "TURN" | "RIVER";
      action: "FOLD" | "CHECK" | "CALL" | "BET" | "RAISE" | "ALL-IN";
      amount_chips?: number;     // 1500
      amount_bb?: number;        // 15.0
      amount_display?: string;   // "1500 (15 bb)"
      timestamp_sec?: number;
    }>;
    is_winner: boolean;
  }>;

  pot_size_chips?: number;       // 4500
  pot_size_bb?: number;          // 45.0
  pot_size_display?: string;     // "4500 (45 bb)"
  winner: string;                // "Player 1"
  win_method: "fold" | "showdown";

  ai_analysis: {
    summary?: string;
    tags?: string[];
    confidence: number;          // 0.98
    vector_id?: string;          // Phase 3: Vector DB
  };

  created_at: Timestamp;
}
```

#### 7.3 `players` 컬렉션 (선수 프로필)
```typescript
interface PlayerDocument {
  player_id: string;             // PK (정규화: "phil_ivey")
  name: string;                  // "Phil Ivey"
  aliases: string[];             // ["Ivey", "Phil I."]

  stats: {
    total_hands: number;
    win_rate: number;
    avg_vpip?: number;
    common_positions: string[];
  };

  profile_image_uri?: string;
  created_at: Timestamp;
}
```

### Firestore 인덱스
```json
{
  "indexes": [
    {
      "collectionGroup": "hands",
      "fields": [
        {"fieldPath": "video_id", "order": "ASCENDING"},
        {"fieldPath": "timeline.start_sec", "order": "ASCENDING"}
      ]
    },
    {
      "collectionGroup": "hands",
      "fields": [
        {"fieldPath": "players.name", "order": "ASCENDING"},
        {"fieldPath": "ai_analysis.confidence", "order": "DESCENDING"}
      ]
    },
    {
      "collectionGroup": "videos",
      "fields": [
        {"fieldPath": "tournament.year", "order": "DESCENDING"},
        {"fieldPath": "created_at", "order": "DESCENDING"}
      ]
    }
  ]
}
```

---

## 8. 성공 지표 (Success Metrics)

### Phase 1-5 (완료) ✅
- [x] 영상 업로드 기능 완성
- [x] Gemini API 통합 및 비디오 분석 성공
- [x] 기본 FastAPI 백엔드 구축
- [x] WebSocket 진행 상황 스트리밍
- [x] File URI Caching (95% 시간 단축)
- [x] Context Caching (75% 비용 절감)
- [x] JSONL 데이터 출력

### Phase 5.6 (Firestore 통합) - 3주 목표
- [ ] Firestore Service 구현 (CRUD operations)
- [ ] JobService → Firestore 마이그레이션 (Dual-write)
- [ ] bb 표기법 통일 (모든 API 응답)
- [ ] Read-verify 검증 (100개 영상)
- [ ] Firestore 우선 모드 전환
- [ ] 1:1 테스트 페어링 100% 완료
- [ ] 테스트 커버리지 80%+ 달성

### Phase 6 (프로덕션 배포) - 1주 목표
- [ ] Docker 컨테이너화 완료
- [ ] docker-compose.yml 작성
- [ ] CI/CD 파이프라인 구축 (GitHub Actions)
- [ ] Cloud Run 배포 성공
- [ ] Google Cloud Logging/Monitoring 설정
- [ ] Playwright E2E 테스트 100% 통과
- [ ] 보안 검증 (OWASP Top 10)
- [ ] 배포 문서 작성

---

## 9. 다음 단계 (Next Steps)

1. **Phase 0 ✅**: PRD 업데이트 완료 (Firestore + bb 표기법)

2. **Phase 0.5**: Task List 생성
   ```bash
   # Claude Code와 대화로 생성 (추천)
   "tasks/prds/0001-prd-poker-video-analyzer.md 읽고 Task List 작성해줘"
   ```

2. **Phase 1**: 기술 검증
   - Gemini API 키 설정 및 테스트
   - 샘플 포커 영상 수집 (5개 이상)
   - Gemini 비디오 분석 능력 벤치마크

3. **Phase 2**: MVP 개발 착수
   - FastAPI 백엔드 스켈레톤
   - Next.js 프론트엔드 초기 설정
   - 영상 업로드 API 구현

---

## 9. 부록 (Appendix)

### 참고 자료
- [Gemini API - Video Understanding](https://ai.google.dev/gemini-api/docs/video-understanding)
- [Google AI Studio](https://ai.google.dev/) - API 키 발급
- [PokerKit GitHub](https://github.com/uoftcprg/pokerkit)
- [neuron_poker 프로젝트](https://github.com/dickreuter/neuron_poker)

### 용어 정리
- **VPIP**: Voluntarily Put money In Pot (자발적 팟 참여율)
- **PFR**: Pre-Flop Raise (프리플롭 레이즈율)
- **Outs**: 승리 가능한 카드 수
- **Pot Odds**: 팟 크기 대비 콜 비용 비율
- **Monte Carlo**: 무작위 시뮬레이션 기반 확률 계산

---

**문서 종료**

✅ **Phase 0 검증 준비 완료**
```bash
bash scripts/validate-phase-0.sh 0001
```
