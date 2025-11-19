# PRD-0002: GCS 영상 자동 분석 및 관리 시스템

**작성일**: 2025-01-19
**버전**: v1.0
**우선순위**: High
**예상 기간**: 3주

---

## 1. 목적 (Purpose)

GCS에 업로드된 대량의 포커 토너먼트 영상을 효율적으로 관리하고, 미분석 영상을 자동으로 탐지하여 분석하는 시스템 구축.

### 핵심 가치 제안
- **자동화**: 수동 작업 없이 미분석 영상 자동 탐지 및 분석
- **관리**: 100개 이상의 영상 상태를 한눈에 파악
- **안정성**: 분석 실패 시 자동 재시도 및 오류 추적
- **비용 최적화**: 중복 분석 방지, 우선순위 기반 스케줄링

---

## 2. 배경 (Background)

### 현재 상황
- GCS 버킷(`wsop-archive-raw`)에 5개 영상 존재
- 수동으로 하나씩 분석 트리거 필요
- 어떤 영상이 분석되었는지 추적 불가
- 분석 실패 시 재시도 메커니즘 없음

### 문제점
1. **확장성 부족**: 100개 영상이 되면 관리 불가능
2. **중복 분석**: 이미 분석한 영상을 재분석할 위험
3. **실패 처리**: 분석 중 오류 발생 시 복구 어려움
4. **우선순위 없음**: 중요한 토너먼트 영상 우선 처리 불가

---

## 3. 사용자 스토리 (User Stories)

### US-1: 미분석 영상 자동 탐지
**As a** 포커 분석가
**I want to** GCS에 새로 업로드된 영상을 자동으로 감지하고 분석하고 싶다
**So that** 수동으로 확인할 필요 없이 자동으로 데이터가 준비된다

**Acceptance Criteria**:
- [ ] 30분마다 GCS 버킷을 자동 스캔
- [ ] Firestore와 비교하여 미분석 영상 목록 생성
- [ ] 미분석 영상을 분석 큐에 자동 추가

### US-2: 배치 분석 수동 트리거
**As a** 사용자
**I want to** 여러 영상을 한 번에 선택하여 분석하고 싶다
**So that** 하나씩 클릭하지 않고 효율적으로 작업할 수 있다

**Acceptance Criteria**:
- [ ] 영상 목록에서 다중 선택 가능 (체크박스)
- [ ] "Analyze Selected" 버튼으로 배치 분석 시작
- [ ] 배치 진행 상황을 실시간으로 확인 가능

### US-3: 상태별 필터링 및 검색
**As a** 사용자
**I want to** 영상을 상태별로 필터링하고 검색하고 싶다
**So that** 특정 상태의 영상만 빠르게 찾을 수 있다

**Acceptance Criteria**:
- [ ] 상태 필터: All / Pending / Processing / Completed / Failed
- [ ] 토너먼트 ID로 검색
- [ ] 날짜 범위 필터
- [ ] 파일명으로 검색

### US-4: 분석 실패 자동 재시도
**As a** 시스템 관리자
**I want to** 분석 실패 시 자동으로 재시도하고 싶다
**So that** 일시적인 오류로 인한 데이터 손실을 방지할 수 있다

**Acceptance Criteria**:
- [ ] 최대 3회까지 자동 재시도 (지수 백오프: 2초, 4초, 8초)
- [ ] 재시도 횟수 Firestore에 기록
- [ ] 3회 실패 후 `failed` 상태로 표시
- [ ] 실패 이유 에러 메시지 저장

### US-5: 진행 상황 대시보드
**As a** 사용자
**I want to** 전체 분석 진행 상황을 한눈에 보고 싶다
**So that** 얼마나 진행되었는지 파악할 수 있다

**Acceptance Criteria**:
- [ ] 총 영상 수 / 분석 완료 수 / 대기 중 / 실패 수 표시
- [ ] 완료율 퍼센트 표시
- [ ] 최근 분석 완료된 영상 목록 (최신 5개)
- [ ] 실패한 영상 목록 및 실패 이유

---

## 4. 기능 요구사항 (Functional Requirements)

### 4.1 백엔드 서비스

#### FR-1: AnalysisQueue 서비스
**파일**: `backend/api/services/analysis_queue.py`

**메서드**:
```python
class AnalysisQueue:
    async def scan_unanalyzed_videos() -> List[str]
    async def queue_batch_analysis(gcs_uris: List[str]) -> str
    async def get_queue_status() -> Dict
    async def retry_failed_video(video_id: str) -> bool
```

**기능**:
- GCS 버킷 스캔하여 미분석 영상 찾기
- Firestore 상태와 비교 (completed 제외)
- 배치 분석 작업 생성
- 큐 상태 조회 (pending/processing/completed/failed 카운트)

#### FR-2: RetryHandler 서비스
**파일**: `backend/api/services/retry_handler.py`

**기능**:
- 최대 3회 재시도 (지수 백오프)
- 재시도 횟수 Firestore 기록
- 실패 시 에러 메시지 저장
- 성공 시 `completed` 상태 업데이트

#### FR-3: API 엔드포인트
**파일**: `backend/api/routes/queue.py`

**엔드포인트**:
```
GET  /api/queue/scan          # 미분석 영상 스캔
POST /api/queue/batch         # 배치 분석 트리거
GET  /api/queue/status        # 큐 상태 조회
POST /api/queue/retry/{video_id}  # 실패 영상 재시도
GET  /api/queue/stats         # 통계 (대시보드용)
```

### 4.2 Frontend UI

#### FR-4: 배치 분석 페이지
**파일**: `frontend/app/queue/page.tsx`

**기능**:
- 영상 목록 테이블 (체크박스 다중 선택)
- 상태별 필터 (탭 UI)
- "Scan Unanalyzed" 버튼 (미분석 영상 찾기)
- "Analyze Selected" 버튼 (배치 분석)
- 실시간 진행 상황 표시

#### FR-5: 진행 상황 대시보드
**파일**: `frontend/app/dashboard/page.tsx`

**기능**:
- 통계 카드 (총 영상, 완료, 대기, 실패)
- 완료율 프로그레스 바
- 최근 활동 타임라인
- 실패한 영상 목록 + 재시도 버튼

### 4.3 자동화 스크립트

#### FR-6: 백그라운드 스캔 스크립트
**파일**: `scripts/auto_scan_and_analyze.py`

**기능**:
- 30분마다 실행 (schedule 라이브러리)
- `AnalysisQueue.scan_unanalyzed_videos()` 호출
- 미분석 영상 있으면 배치 분석 자동 트리거
- 로그 출력 (분석 시작/완료)

---

## 5. 비기능 요구사항 (Non-Functional Requirements)

### NFR-1: 성능
- GCS 스캔 완료: < 5초 (100개 영상 기준)
- 배치 분석 시작: < 1초
- 큐 상태 조회: < 500ms

### NFR-2: 안정성
- 분석 실패율: < 5% (재시도 포함)
- 자동 재시도 성공률: > 80%
- 시스템 가동률: > 99%

### NFR-3: 확장성
- 1000개 영상까지 처리 가능
- 동시 분석: 최대 5개 (Gemini API 레이트 제한 고려)

### NFR-4: 비용
- 중복 분석 방지: 100%
- Firestore 읽기/쓰기 최소화
- Gemini API 호출 최적화 (Context Caching 활용)

---

## 6. 데이터 모델 (Data Model)

### Firestore `videos` Collection 확장

```typescript
interface Video {
  // 기존 필드
  video_id: string
  gcs_uri: string
  tournament_id?: string
  day?: number
  table_no?: number

  // 신규 필드
  status: 'pending' | 'processing' | 'completed' | 'failed'
  analysis_info: {
    started_at: Timestamp | null
    completed_at: Timestamp | null
    retry_count: number
    last_error: string | null
    hands_detected: number
  }
  metadata: {
    file_size_mb: number
    duration_sec: number
    uploaded_at: Timestamp
  }
  priority: number  // 우선순위 (높을수록 먼저 분석)
}
```

### Firestore `analysis_batches` Collection (신규)

```typescript
interface AnalysisBatch {
  batch_id: string
  created_at: Timestamp
  status: 'pending' | 'processing' | 'completed'
  video_ids: string[]
  total_videos: number
  completed_videos: number
  failed_videos: number
}
```

---

## 7. 기술 스택 (Tech Stack)

### Backend
- **Queue Service**: Python asyncio (현재 단일 서버용)
- **Retry Logic**: exponential backoff (2^n seconds)
- **Scheduling**: `schedule` library (Python)

### Frontend
- **상태 관리**: Zustand (기존)
- **실시간 업데이트**: WebSocket (기존)
- **UI 컴포넌트**: shadcn/ui (기존)

### Infrastructure
- **GCS**: 영상 저장소
- **Firestore**: 상태 관리
- **Gemini API**: 영상 분석

---

## 8. 구현 계획 (Implementation Plan)

### Week 1: Backend Core (Phase 1)
- **Day 1-2**: `AnalysisQueue` 서비스 구현
- **Day 3**: `RetryHandler` 서비스 구현
- **Day 4**: `/api/queue/*` 엔드포인트 구현
- **Day 5**: Unit tests 작성
- **Day 6-7**: Integration tests

### Week 2: Frontend UI (Phase 2)
- **Day 1-2**: 배치 분석 페이지 UI 구현
- **Day 3**: 상태 필터 및 검색 기능
- **Day 4**: 진행 상황 대시보드 구현
- **Day 5**: WebSocket 통합 (실시간 업데이트)
- **Day 6-7**: E2E tests (Playwright)

### Week 3: Automation + Polish (Phase 3)
- **Day 1-2**: 자동 스캔 스크립트 구현
- **Day 3**: 에러 처리 강화
- **Day 4**: 로깅 및 모니터링 추가
- **Day 5**: 통합 테스트
- **Day 6**: 문서화
- **Day 7**: 배포 준비

---

## 9. 성공 지표 (Success Metrics)

### 정량적 지표
- ✅ 미분석 영상 자동 탐지: 100% (30분 이내)
- ✅ 배치 분석 성공률: > 95%
- ✅ 재시도 성공률: > 80%
- ✅ 중복 분석 방지: 100%

### 정성적 지표
- ✅ 사용자가 수동 작업 없이 데이터 확인 가능
- ✅ 실패한 영상 쉽게 파악 및 재시도 가능
- ✅ 대량 영상 관리 부담 감소

---

## 10. 리스크 및 완화 방안 (Risks & Mitigation)

### Risk 1: Gemini API 레이트 제한
**영향**: 동시 분석 시 429 에러 발생
**완화**:
- 동시 분석 최대 5개로 제한
- 레이트 제한 감지 시 대기 후 재시도

### Risk 2: GCS 스캔 시간 초과
**영향**: 1000개 영상 스캔 시 5초 초과
**완화**:
- 페이지네이션 적용 (100개씩)
- 캐싱 (마지막 스캔 결과 저장)

### Risk 3: Firestore 비용 증가
**영향**: 빈번한 상태 업데이트로 쓰기 비용 증가
**완화**:
- 배치 업데이트 (10개씩 묶어서)
- 변경 사항 있을 때만 업데이트

---

## 11. 향후 확장 (Future Enhancements)

### Phase 4 (1개월 후)
- 우선순위 기반 스케줄링
- 품질 검증 자동화
- 비용 모니터링 대시보드

### Phase 5 (2개월 후)
- 분산 큐 시스템 (Cloud Tasks)
- 멀티 리전 지원
- AI 기반 우선순위 예측

---

**승인자**: _________
**승인일**: _________
