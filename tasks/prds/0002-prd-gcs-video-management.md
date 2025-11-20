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

## 12. 발견된 이슈 및 해결 (Issues & Resolutions)

### Issue #1: FastAPI 라우터 순서 충돌 (2025-01-20)

**문제**:
- 웹 UI에서 `/api/videos/completed` 엔드포인트 호출 시 404 에러 발생
- FastAPI가 `/api/videos/{video_id}` 엔드포인트로 잘못 매칭
- `video_id="completed"`로 인식되어 "Video not found: completed" 에러 반환

**원인**:
- FastAPI는 라우터를 **선언 순서대로** 매칭
- 파라미터 경로(`/videos/{video_id}`)가 구체적 경로(`/videos/completed`)보다 먼저 선언됨
- 결과적으로 구체적 경로에 절대 도달하지 못함

**해결 방안**:
```python
# ❌ 잘못된 순서
@router.get("/videos/{video_id}")      # 먼저 매칭
@router.get("/videos/completed")        # 절대 도달 안 됨

# ✅ 올바른 순서
@router.get("/videos/completed")        # 먼저 매칭 (구체적)
@router.get("/videos/{video_id}")       # 나중 매칭 (일반적)
```

**영향 범위**:
- `backend/api/routes/videos.py`: 라우터 선언 순서 재정렬 필요
- 관련 엔드포인트:
  - `/api/videos/completed`
  - `/api/videos/gcs/{filename:path}`
  - `/api/videos/{video_id}`

**우선순위**: High (웹 UI 기능 차단)
**상태**: ✅ 수정 완료

**근본 원인 분석**:
FastAPI는 **선언 순서대로** 라우터를 매칭하므로, 파라미터 경로(`/videos/{video_id}`)가 구체적 경로(`/videos/gcs`)보다 먼저 선언되면 모든 `/videos/*` 요청이 파라미터 경로로 매칭됩니다.

**추가 문제 발견** (2025-01-20):
- 포트 8000에 여러 서버 프로세스가 동시 실행되어 라우팅 혼란 발생
- 개발 환경에서 서버 재시작 시 이전 프로세스 미종료 문제

**적용된 해결책**:
1. **라우터 순서 재정렬** (영구 수정):
   ```python
   # 올바른 순서 (구체적 → 일반적)
   @router.get("/videos")                    # 1
   @router.get("/videos/completed")          # 2
   @router.get("/videos/gcs")                # 3 ⭐ 추가
   @router.get("/videos/gcs/{filename}")     # 4
   @router.get("/videos/{video_id}")         # 5 (마지막)
   ```

2. **포트 변경** (8000 → 7000):
   - 포트 충돌 방지
   - 이전 프로세스와 명확히 분리

3. **서버 관리 프로세스 개선**:
   - 서버 시작 전 기존 Python 프로세스 확인
   - 개발 시 `taskkill /F /IM python.exe` 사용

**예방 조치**:
- FastAPI 라우터 작성 시 **구체적 경로를 항상 파라미터 경로보다 먼저 선언**
- 개발 가이드에 라우터 순서 규칙 명시
- 코드 리뷰 시 라우터 순서 검증

---

## 13. 최적 솔루션 제안 (Best Practices)

### FastAPI 라우터 설계 원칙

#### 원칙 1: 구체성 우선 (Specificity First)
라우터는 **구체적인 것부터 일반적인 것 순서**로 선언:

```python
# ✅ 올바른 순서
@router.get("/users/me")           # 가장 구체적
@router.get("/users/admin")
@router.get("/users/{user_id}")    # 가장 일반적

# ❌ 잘못된 순서
@router.get("/users/{user_id}")    # 먼저 매칭 → /users/me도 여기로!
@router.get("/users/me")           # 절대 도달 안 됨
```

#### 원칙 2: 경로 복잡도 순서
동일 레벨이면 복잡한 경로를 먼저:

```python
# ✅ 올바른 순서
@router.get("/videos/completed/status/{uri}")  # 3단계 + 파라미터
@router.get("/videos/gcs/{filename}")          # 2단계 + 파라미터
@router.get("/videos/{video_id}")              # 1단계 + 파라미터
```

#### 원칙 3: HTTP 메서드 분리
같은 경로라도 HTTP 메서드별로 명확히 구분:

```python
@router.get("/videos/completed")     # GET
@router.post("/videos/completed")    # POST (다른 핸들러)
@router.delete("/videos/completed")  # DELETE (다른 핸들러)
```

### 개발 환경 관리 Best Practices

#### 서버 시작 전 체크리스트
```bash
# 1. 기존 프로세스 확인
netstat -ano | findstr ":7000"

# 2. 필요 시 종료
taskkill /F /IM python.exe

# 3. Python 캐시 정리 (코드 변경 후)
find backend -name "__pycache__" -type d -exec rm -rf {} +

# 4. 서버 시작
python scripts/start_api_server.py
```

#### 포트 관리 전략
- **개발**: 7000 (로컬 테스트)
- **테스트**: 7001 (자동화 테스트)
- **프로덕션**: 80/443 (HTTPS)

### 코드 리뷰 체크리스트

라우터 추가/수정 시 확인 사항:
- [ ] 구체적 경로가 파라미터 경로보다 먼저 선언되었는가?
- [ ] 같은 prefix를 가진 라우터들이 복잡도 순으로 정렬되었는가?
- [ ] 중복된 경로 패턴이 없는가?
- [ ] 테스트 코드에서 모든 엔드포인트를 커버하는가?

### 테스트 전략

#### 라우터 매칭 테스트
```python
# backend/tests/test_router_order.py
def test_specific_routes_match_correctly():
    """구체적 경로가 올바르게 매칭되는지 테스트"""
    response = client.get("/api/videos/gcs")
    assert response.status_code == 200
    assert "bucket" in response.json()

    response = client.get("/api/videos/completed")
    assert response.status_code == 200
    assert "completed_videos" in response.json()

def test_parameterized_routes_match():
    """파라미터 경로가 올바르게 매칭되는지 테스트"""
    response = client.get("/api/videos/test_id")
    assert response.status_code in [200, 404]  # video_id로 매칭
```

### 문서화 요구사항

`backend/api/routes/videos.py` 파일 상단에 주석 추가:
```python
"""
GCS 영상 관리 API 엔드포인트

⚠️ 라우터 순서 중요!
구체적 경로를 파라미터 경로보다 먼저 선언:
1. /videos
2. /videos/completed
3. /videos/gcs
4. /videos/gcs/{filename}
5. /videos/{video_id} ← 마지막!
"""
```

### 예상 효과

- ✅ 라우터 충돌 문제 100% 방지
- ✅ 개발 환경 안정성 향상
- ✅ 신규 개발자 온보딩 시간 단축 (명확한 규칙)
- ✅ 코드 리뷰 효율성 증가

---

**승인자**: _________
**승인일**: _________
