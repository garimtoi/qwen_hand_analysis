# Task List: GCS 영상 자동 분석 및 관리 시스템 (PRD-0002)

**프로젝트**: Poker Video Analyzer - GCS Video Management
**PRD**: tasks/prds/0002-prd-gcs-video-management.md
**예상 기간**: 3주 (21일)
**생성일**: 2025-01-19

---

## Task 0.0: 프로젝트 Setup ⏱️ 30분

- [ ] 0.0.1: Feature branch 생성 (`git checkout -b feature/PRD-0002-gcs-management`)
- [ ] 0.0.2: CLAUDE.md 업데이트 (프로젝트 컨텍스트 추가)
- [ ] 0.0.3: Python 의존성 확인 (`schedule` 라이브러리 설치)
- [ ] 0.0.4: 개발 환경 검증 (Backend + Frontend 정상 실행)

**Validation**:
```bash
git branch | grep "feature/PRD-0002-gcs-management"
python -c "import schedule; print('OK')"
curl http://localhost:8001/health
curl http://localhost:3006
```

---

## Task 1.0: Backend Core Services 구현 ⏱️ 2일

### Task 1.1: AnalysisQueue 서비스 구현 ⏱️ 4시간

**파일**: `backend/api/services/analysis_queue.py`

**구현 요구사항**:
- [ ] 1.1.1: Singleton 패턴으로 AnalysisQueue 클래스 구현
- [ ] 1.1.2: `scan_unanalyzed_videos()` 메서드 (GCS 스캔 + Firestore 비교)
- [ ] 1.1.3: `queue_batch_analysis()` 메서드 (배치 생성 + Firestore 저장)
- [ ] 1.1.4: `get_queue_status()` 메서드 (상태별 카운트)
- [ ] 1.1.5: `retry_failed_video()` 메서드 (재시도 트리거)

**Acceptance Criteria**:
- GCS 100개 영상 스캔 < 5초
- Firestore 상태 비교 정확도 100%
- 배치 생성 시 batch_id 반환

### Task 1.2: AnalysisQueue 테스트 작성 (1:1 pair) ⏱️ 2시간

**파일**: `backend/tests/test_analysis_queue.py`

**테스트 케이스**:
- [ ] 1.2.1: `test_scan_returns_unanalyzed_videos` - 미분석 영상만 반환
- [ ] 1.2.2: `test_scan_excludes_completed_videos` - 완료 영상 제외
- [ ] 1.2.3: `test_queue_batch_creates_firestore_records` - Firestore 기록 생성
- [ ] 1.2.4: `test_queue_status_counts_correct` - 상태별 카운트 정확성
- [ ] 1.2.5: `test_singleton_instance` - Singleton 패턴 검증

**Coverage 목표**: 80% 이상

### Task 1.3: RetryHandler 서비스 구현 ⏱️ 3시간

**파일**: `backend/api/services/retry_handler.py`

**구현 요구사항**:
- [ ] 1.3.1: RetryHandler 클래스 구현
- [ ] 1.3.2: `analyze_with_retry()` 메서드 (지수 백오프 2^n)
- [ ] 1.3.3: 최대 3회 재시도 로직
- [ ] 1.3.4: Firestore retry_count 업데이트
- [ ] 1.3.5: 실패 시 last_error 기록

**Acceptance Criteria**:
- 재시도 간격: 2초, 4초, 8초
- 3회 실패 후 `failed` 상태로 전환
- 에러 메시지 Firestore 저장

### Task 1.4: RetryHandler 테스트 작성 (1:1 pair) ⏱️ 2시간

**파일**: `backend/tests/test_retry_handler.py`

**테스트 케이스**:
- [ ] 1.4.1: `test_retry_success_on_second_attempt` - 2번째 성공
- [ ] 1.4.2: `test_retry_fails_after_max_attempts` - 3회 모두 실패
- [ ] 1.4.3: `test_exponential_backoff_timing` - 백오프 간격 검증
- [ ] 1.4.4: `test_firestore_retry_count_updated` - retry_count 업데이트
- [ ] 1.4.5: `test_error_message_stored` - 에러 메시지 저장

**Coverage 목표**: 85% 이상

---

## Task 2.0: API 엔드포인트 구현 ⏱️ 1.5일

### Task 2.1: Queue API 엔드포인트 구현 ⏱️ 4시간

**파일**: `backend/api/routes/queue.py`

**구현 요구사항**:
- [ ] 2.1.1: `GET /api/queue/scan` - 미분석 영상 스캔
- [ ] 2.1.2: `POST /api/queue/batch` - 배치 분석 트리거
- [ ] 2.1.3: `GET /api/queue/status` - 큐 상태 조회
- [ ] 2.1.4: `POST /api/queue/retry/{video_id}` - 실패 영상 재시도
- [ ] 2.1.5: `GET /api/queue/stats` - 통계 (대시보드용)

**Response 형식**:
```python
# /api/queue/scan
{
  "total_unanalyzed": 10,
  "gcs_uris": ["gs://bucket/video1.mp4", ...]
}

# /api/queue/status
{
  "pending": 5,
  "processing": 2,
  "completed": 45,
  "failed": 3
}
```

### Task 2.2: Queue API 테스트 작성 (1:1 pair) ⏱️ 3시간

**파일**: `backend/tests/test_queue_api.py`

**테스트 케이스**:
- [ ] 2.2.1: `test_scan_endpoint_returns_200` - 스캔 엔드포인트 정상 응답
- [ ] 2.2.2: `test_batch_endpoint_creates_job` - 배치 분석 작업 생성
- [ ] 2.2.3: `test_status_endpoint_counts` - 상태 카운트 정확성
- [ ] 2.2.4: `test_retry_endpoint_triggers_retry` - 재시도 트리거
- [ ] 2.2.5: `test_stats_endpoint_aggregates` - 통계 집계

**Integration Test 포함**: FastAPI TestClient 사용

### Task 2.3: main.py에 router 등록 ⏱️ 30분

**파일**: `backend/api/main.py`

**구현 요구사항**:
- [ ] 2.3.1: `from backend.api.routes import queue` 추가
- [ ] 2.3.2: `app.include_router(queue.router)` 등록
- [ ] 2.3.3: API 문서 확인 (http://localhost:8001/docs)

---

## Task 3.0: Frontend UI 구현 ⏱️ 2일

### Task 3.1: 배치 분석 페이지 구현 ⏱️ 6시간

**파일**: `frontend/app/queue/page.tsx`

**구현 요구사항**:
- [ ] 3.1.1: 영상 목록 테이블 (체크박스 다중 선택)
- [ ] 3.1.2: 상태별 필터 탭 (All/Pending/Processing/Completed/Failed)
- [ ] 3.1.3: "Scan Unanalyzed" 버튼 (GET /api/queue/scan 호출)
- [ ] 3.1.4: "Analyze Selected" 버튼 (POST /api/queue/batch 호출)
- [ ] 3.1.5: 실시간 진행 상황 표시 (WebSocket 통합)
- [ ] 3.1.6: 검색 기능 (토너먼트 ID, 파일명)

**UI 컴포넌트**:
- shadcn/ui: Table, Checkbox, Button, Tabs, Input
- Zustand: 영상 목록 상태 관리

### Task 3.2: 배치 분석 페이지 테스트 (1:1 pair) ⏱️ 3시간

**파일**: `frontend/tests/queue.test.tsx`

**테스트 케이스**:
- [ ] 3.2.1: `test_renders_video_list` - 영상 목록 렌더링
- [ ] 3.2.2: `test_checkbox_selection` - 체크박스 선택 동작
- [ ] 3.2.3: `test_scan_button_calls_api` - Scan 버튼 API 호출
- [ ] 3.2.4: `test_analyze_button_disabled_when_none_selected` - 선택 없을 때 버튼 비활성화
- [ ] 3.2.5: `test_filter_tabs_change` - 필터 탭 전환

**테스트 도구**: Jest + React Testing Library

### Task 3.3: 진행 상황 대시보드 구현 ⏱️ 5시간

**파일**: `frontend/app/dashboard/page.tsx`

**구현 요구사항**:
- [ ] 3.3.1: 통계 카드 4개 (총 영상, 완료, 대기, 실패)
- [ ] 3.3.2: 완료율 프로그레스 바
- [ ] 3.3.3: 최근 분석 완료 영상 목록 (최신 5개)
- [ ] 3.3.4: 실패 영상 목록 + 재시도 버튼
- [ ] 3.3.5: 실시간 업데이트 (GET /api/queue/stats 폴링 또는 WebSocket)

**UI 컴포넌트**:
- shadcn/ui: Card, Progress, Badge, Button
- Recharts (optional): 진행률 차트

### Task 3.4: 대시보드 테스트 (1:1 pair) ⏱️ 2시간

**파일**: `frontend/tests/dashboard.test.tsx`

**테스트 케이스**:
- [ ] 3.4.1: `test_renders_stat_cards` - 통계 카드 렌더링
- [ ] 3.4.2: `test_progress_bar_percentage` - 프로그레스 바 퍼센트 표시
- [ ] 3.4.3: `test_recent_videos_list` - 최근 영상 목록
- [ ] 3.4.4: `test_retry_button_calls_api` - 재시도 버튼 API 호출

### Task 3.5: Header에 메뉴 링크 추가 ⏱️ 30min

**파일**: `frontend/components/layout/Header.tsx`

**구현 요구사항**:
- [ ] 3.5.1: "Queue Management" 링크 추가 (/queue)
- [ ] 3.5.2: "Dashboard" 링크 추가 (/dashboard)

---

## Task 4.0: 자동화 스크립트 구현 ⏱️ 1일

### Task 4.1: 백그라운드 스캔 스크립트 구현 ⏱️ 3시간

**파일**: `scripts/auto_scan_and_analyze.py`

**구현 요구사항**:
- [ ] 4.1.1: `schedule` 라이브러리 사용 (30분 간격)
- [ ] 4.1.2: `AnalysisQueue.scan_unanalyzed_videos()` 호출
- [ ] 4.1.3: 미분석 영상 있으면 `queue_batch_analysis()` 호출
- [ ] 4.1.4: 로그 출력 (시작/완료/오류)
- [ ] 4.1.5: 무한 루프 + Ctrl+C 종료 지원

**실행 예시**:
```bash
python scripts/auto_scan_and_analyze.py
# 출력:
# 🚀 자동 스캔 시작 (30분 간격)
# [2025-01-19 10:00:00] 미분석 영상 스캔 시작...
# ✓ 5개 미분석 영상 발견
# ✓ 배치 분석 시작 (batch_id: batch_abc123)
```

### Task 4.2: 자동 스캔 스크립트 테스트 (1:1 pair) ⏱️ 2시간

**파일**: `backend/tests/test_auto_scan.py`

**테스트 케이스**:
- [ ] 4.2.1: `test_scan_function_calls_queue_service` - 큐 서비스 호출
- [ ] 4.2.2: `test_batch_created_when_videos_found` - 영상 있을 때 배치 생성
- [ ] 4.2.3: `test_no_batch_when_all_analyzed` - 모두 분석 완료 시 배치 미생성
- [ ] 4.2.4: `test_error_handling_on_scan_failure` - 스캔 실패 처리

### Task 4.3: Systemd 서비스 파일 작성 (optional) ⏱️ 1시간

**파일**: `scripts/auto-scan.service`

**구현 요구사항** (선택):
- [ ] 4.3.1: Systemd service 파일 작성
- [ ] 4.3.2: 자동 재시작 설정
- [ ] 4.3.3: 로그 관리 (/var/log/auto-scan.log)

---

## Task 5.0: 통합 테스트 및 검증 ⏱️ 1.5일

### Task 5.1: E2E 배치 분석 워크플로우 테스트 ⏱️ 4시간

**파일**: `e2e/batch-analysis.spec.ts`

**테스트 시나리오**:
- [ ] 5.1.1: 페이지 접속 → 영상 목록 확인
- [ ] 5.1.2: "Scan Unanalyzed" 클릭 → 미분석 영상 로드
- [ ] 5.1.3: 체크박스로 2개 영상 선택
- [ ] 5.1.4: "Analyze Selected" 클릭 → 배치 시작
- [ ] 5.1.5: WebSocket으로 진행 상황 실시간 확인
- [ ] 5.1.6: 완료 후 대시보드에서 결과 확인

**도구**: Playwright

### Task 5.2: E2E 자동 스캔 워크플로우 테스트 ⏱️ 3시간

**파일**: `e2e/auto-scan.spec.ts`

**테스트 시나리오**:
- [ ] 5.2.1: 자동 스캔 스크립트 30초 실행
- [ ] 5.2.2: GCS에 새 영상 업로드 (테스트용)
- [ ] 5.2.3: 30초 대기 (다음 스캔 실행)
- [ ] 5.2.4: Firestore에서 새 영상 `pending` 상태 확인
- [ ] 5.2.5: 배치 분석 자동 시작 확인

### Task 5.3: 성능 테스트 (100개 영상) ⏱️ 3시간

**파일**: `backend/tests/test_performance.py`

**테스트 케이스**:
- [ ] 5.3.1: `test_scan_100_videos_under_5_seconds` - 100개 스캔 < 5초
- [ ] 5.3.2: `test_batch_start_under_1_second` - 배치 시작 < 1초
- [ ] 5.3.3: `test_queue_status_under_500ms` - 상태 조회 < 500ms

### Task 5.4: 문서화 ⏱️ 2시간

**파일**: `docs/GCS_VIDEO_MANAGEMENT_GUIDE.md`

**내용**:
- [ ] 5.4.1: 시스템 아키텍처 다이어그램
- [ ] 5.4.2: API 엔드포인트 사용 예시
- [ ] 5.4.3: Frontend UI 스크린샷
- [ ] 5.4.4: 자동 스캔 스크립트 설정 가이드
- [ ] 5.4.5: 문제 해결 (Troubleshooting)

---

## 진행 상황 (Progress Tracking)

### Week 1: Backend Core (7 Tasks)
- [ ] Task 0.0: Setup
- [ ] Task 1.1-1.2: AnalysisQueue
- [ ] Task 1.3-1.4: RetryHandler
- [ ] Task 2.1-2.3: API Endpoints

**목표**: Backend 서비스 + API 완성

### Week 2: Frontend UI (6 Tasks)
- [ ] Task 3.1-3.2: Queue Page
- [ ] Task 3.3-3.4: Dashboard
- [ ] Task 3.5: Header 업데이트

**목표**: 배치 분석 UI + 대시보드 완성

### Week 3: Automation + Testing (6 Tasks)
- [ ] Task 4.1-4.3: Auto Scan Script
- [ ] Task 5.1-5.4: Integration Tests + Docs

**목표**: 자동화 + 통합 테스트 + 배포 준비

---

## 완료 조건 (Definition of Done)

각 Task 완료 시:
- [x] 코드 작성 완료
- [x] 1:1 테스트 페어링 완료 (구현 파일 + 테스트 파일)
- [x] 모든 테스트 통과 (Unit/Integration/E2E)
- [x] Code coverage 80% 이상 (Backend)
- [x] ESLint/Prettier 통과 (Frontend)
- [x] 코드 리뷰 완료 (optional: code-reviewer agent 사용)
- [x] CLAUDE.md 업데이트 (필요 시)

---

## 리스크 및 대응

### Risk 1: Gemini API 레이트 제한
**대응**:
- 동시 분석 최대 5개로 제한
- 429 에러 발생 시 대기 후 재시도

### Risk 2: Firestore 비용 증가
**대응**:
- 배치 업데이트 (10개씩)
- 변경 사항 있을 때만 쓰기

### Risk 3: Frontend 컴파일 오류
**대응**:
- 의존성 버전 고정 (package-lock.json)
- Webpack 캐시 정기적 삭제

---

**작성자**: Claude Code
**최종 업데이트**: 2025-01-19
