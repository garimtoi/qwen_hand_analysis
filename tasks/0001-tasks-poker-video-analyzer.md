# Task List: Gemini 기반 포커 영상 분석 솔루션 (PRD-0001)

**생성일**: 2025-11-18
**PRD**: docs/prd_gemini_optimized.md
**상태**: Phase 0.5 (Task 분해 - Parent Tasks 승인 대기)
**예상 총 소요 시간**: 11주 (기존 6-8주에서 단순화로 인한 재산정)

---

## ✅ Task 0.0: 프로젝트 초기 설정 (Setup)

**목표**: 개발 환경 구축 및 브랜치 전략 수립
**예상 소요**: 2시간

- [x] Task 0.0.1: Git 저장소 초기화 및 GitHub 푸시 완료
- [x] Task 0.0.2: Gemini API 키 설정 (.env, .env.example)
- [x] Task 0.0.3: 샘플 영상 분석 검증 완료 (100% 정확도)
- [x] Task 0.0.4: 비용 분석 완료 ($0.051/10분)
- [x] Task 0.0.5: 최적화된 PRD 작성 완료
- [ ] Task 0.0.6: 기능 브랜치 생성 (`feature/PRD-0001-gemini-analyzer`)
- [ ] Task 0.0.7: 프로젝트 디렉토리 구조 확정
  ```
  qwen_hand_analysis/
  ├── backend/              # FastAPI 백엔드
  │   ├── api/              # REST API 엔드포인트
  │   ├── services/         # Gemini 통합 서비스
  │   ├── parsers/          # JSON 응답 파서
  │   └── models/           # Pydantic 스키마
  ├── frontend/             # Next.js 프론트엔드 (Phase 3+)
  ├── scripts/              # 배치 처리 스크립트
  ├── tests/                # 테스트 파일 (1:1 pairing)
  ├── docs/                 # 문서
  └── data/                 # 샘플 데이터
  ```
- [ ] Task 0.0.8: README.md 업데이트 (Gemini 기반 아키텍처)
- [ ] Task 0.0.9: CLAUDE.md 업데이트 (프로젝트 컨텍스트 추가)

---

## 📋 Parent Tasks (승인 대기 중)

### Task 1.0: Phase 2 - 응답 파서 개발 (2주)
**목표**: Gemini 자연어 응답에서 구조화된 JSON 추출
**예상 소요**: 10-14일
**우선순위**: 🔴 Critical

**주요 Sub-Tasks**:
- JSON 추출 정규표현식 로직
- Pydantic 스키마 정의 (hands, actions, players, chips, videos)
- JSONL 변환 파이프라인
- 신뢰도 기반 검증 로직
- 에러 핸들링 (파싱 실패 시 재시도)
- 1:1 테스트 페어링 (pytest)

**성공 지표**:
- ✅ JSON 추출 정확도 95%+
- ✅ 스키마 검증 통과율 100%
- ✅ 파싱 시간 < 1초
- ✅ 테스트 커버리지 80%+

**파일 생성 예정**:
- `backend/parsers/gemini_parser.py` → `tests/parsers/test_gemini_parser.py`
- `backend/models/schemas.py` → `tests/models/test_schemas.py`
- `backend/parsers/jsonl_converter.py` → `tests/parsers/test_jsonl_converter.py`

---

### Task 2.0: Phase 3 - FastAPI 백엔드 개발 (2주)
**목표**: 영상 업로드 및 Gemini 분석 REST API 구축
**예상 소요**: 10-14일
**우선순위**: 🔴 Critical

**주요 Sub-Tasks**:
- FastAPI 프로젝트 스켈레톤 생성
- `/api/upload` 엔드포인트 (영상 업로드)
- Gemini File API 통합 서비스
- ACTIVE 상태 대기 로직 (폴링)
- Gemini 분석 API 호출
- 응답 파싱 및 JSONL 생성
- WebSocket 진행 상황 스트리밍
- GCS 업로드 통합 (선택)
- 1:1 테스트 페어링 (pytest)

**성공 지표**:
- ✅ 500MB 영상 업로드 성공
- ✅ Gemini API 호출 성공률 99%+
- ✅ API 응답 시간 < 500ms (Gemini 호출 제외)
- ✅ WebSocket 실시간 업데이트

**파일 생성 예정**:
- `backend/api/upload.py` → `tests/api/test_upload.py`
- `backend/services/gemini_service.py` → `tests/services/test_gemini_service.py`
- `backend/services/file_api.py` → `tests/services/test_file_api.py`

---

### Task 3.0: Phase 4 - 배치 처리 시스템 (2주)
**목표**: 멀티 영상 동시 처리 및 비용 최적화
**예상 소요**: 10-14일
**우선순위**: 🟡 High

**주요 Sub-Tasks**:
- 배치 업로드 스크립트 개선
- 멀티 영상 동시 처리 (asyncio)
- Gemini Batch API 통합 (50% 할인)
- 에러 핸들링 & 재시도 로직
- 진행 상황 추적 (데이터베이스 또는 파일)
- 비용 모니터링 대시보드
- 1:1 테스트 페어링

**성공 지표**:
- ✅ 10개 영상 동시 처리
- ✅ 배치 API 할인 적용 (50%)
- ✅ 실패율 < 1%
- ✅ 비용 추적 자동화

**파일 생성 예정**:
- `scripts/batch_processor.py` → `tests/scripts/test_batch_processor.py`
- `backend/services/batch_api.py` → `tests/services/test_batch_api.py`
- `backend/services/cost_tracker.py` → `tests/services/test_cost_tracker.py`

---

### Task 4.0: Phase 5 - 프롬프트 최적화 및 정확도 개선 (2주)
**목표**: Few-shot 예제 및 신뢰도 검증으로 정확도 향상
**예상 소요**: 10-14일
**우선순위**: 🔴 Critical

**주요 Sub-Tasks**:
- 마스터 프롬프트 템플릿 고도화
- Few-shot 예제 추가 (2-3개 핸드)
- Iterative Refinement 프롬프트 구현
- 신뢰도 임계값 설정 (카드 95%, 타임스탬프 90%, 액션 75%)
- 100개 영상 벤치마크 테스트
- RFID 데이터 대조 검증 (가능 시)
- Manual Review UI 설계 (선택)
- 1:1 테스트 페어링

**성공 지표**:
- ✅ 카드 인식 정확도 98%+
- ✅ 타임스탬프 오차 < 2초
- ✅ 액션 감지 F1 Score 80%+
- ✅ 신뢰도 점수 자동 계산

**파일 생성 예정**:
- `backend/prompts/master_prompt.py` → `tests/prompts/test_master_prompt.py`
- `backend/services/confidence_scorer.py` → `tests/services/test_confidence_scorer.py`
- `scripts/benchmark.py` → `tests/scripts/test_benchmark.py`

---

### Task 5.0: Phase 6 - 프로덕션 배포 준비 (1주)
**목표**: Docker 컨테이너화 및 문서 완성
**예상 소요**: 5-7일
**우선순위**: 🟢 Medium

**주요 Sub-Tasks**:
- Dockerfile 작성 (FastAPI)
- docker-compose.yml 작성
- 환경 변수 설정 (.env.example)
- GCS 연동 설정 가이드
- API 문서 자동 생성 (Swagger/OpenAPI)
- 사용자 가이드 작성 (설치/실행/사용법)
- 배포 테스트 (로컬 Docker 환경)
- CI/CD 파이프라인 (선택)

**성공 지표**:
- ✅ Docker로 원클릭 실행 가능
- ✅ README.md 완전한 가이드
- ✅ API 문서 자동 생성
- ✅ 배포 체크리스트 100% 완료

**파일 생성 예정**:
- `Dockerfile`
- `docker-compose.yml`
- `.env.example` (업데이트)
- `docs/USER_GUIDE.md`
- `docs/API_DOCS.md`

---

### Task 6.0: (선택) 프론트엔드 UI 개발 (2주)
**목표**: 영상 업로드 및 결과 시각화 웹 인터페이스
**예상 소요**: 10-14일
**우선순위**: 🟡 High (선택)

**주요 Sub-Tasks**:
- Next.js 15 프로젝트 초기화
- 영상 업로드 페이지 (드래그 앤 드롭 UI)
- 분석 진행 상황 표시 (프로그레스 바)
- 결과 대시보드 (타임라인 + 카드 인식)
- JSONL 데이터 시각화
- 에러 알림 UI
- 1:1 테스트 페어링 (Jest/React Testing Library)

**성공 지표**:
- ✅ 직관적한 업로드 UX
- ✅ 실시간 진행 상황 업데이트
- ✅ 모바일 반응형 지원
- ✅ 결과 다운로드 (JSONL)

**파일 생성 예정**:
- `frontend/pages/upload.tsx` → `frontend/tests/pages/upload.test.tsx`
- `frontend/components/ProgressBar.tsx` → `frontend/tests/components/ProgressBar.test.tsx`
- `frontend/components/ResultDashboard.tsx` → `frontend/tests/components/ResultDashboard.test.tsx`

---

## 📊 Progress Summary

| Task | Status | Progress | Priority | 예상 소요 |
|------|--------|----------|----------|----------|
| 0.0 Setup | 🟡 In Progress | 55% (5/9) | Critical | 2h |
| 1.0 응답 파서 (Phase 2) | ⏸️ Pending | 0% | Critical | 2주 |
| 2.0 FastAPI 백엔드 (Phase 3) | ⏸️ Pending | 0% | Critical | 2주 |
| 3.0 배치 처리 (Phase 4) | ⏸️ Pending | 0% | High | 2주 |
| 4.0 프롬프트 최적화 (Phase 5) | ⏸️ Pending | 0% | Critical | 2주 |
| 5.0 배포 준비 (Phase 6) | ⏸️ Pending | 0% | Medium | 1주 |
| 6.0 프론트엔드 (선택) | ⏸️ Pending | 0% | High | 2주 |

**전체 진행률**: 6.8% (5/73 tasks 완료)

---

## 🎯 Phase별 마일스톤

### Phase 1 (MVP) - ✅ 완료 (2주)
- ✅ Gemini 2.5 Flash 검증
- ✅ 샘플 영상 분석 (100% 정확도)
- ✅ 비용 분석 ($0.051/10분)
- ✅ PRD 작성 완료

### Phase 2 (알파) - 2주 목표
- Task 1.0: 응답 파서 개발
- **목표**: JSON 추출 정확도 95%+, JSONL 변환 완료

### Phase 3 (베타) - 4주 목표
- Task 2.0: FastAPI 백엔드 개발
- **목표**: 엔드 투 엔드 파이프라인 완성

### Phase 4 (감마) - 6주 목표
- Task 3.0: 배치 처리 시스템
- **목표**: 멀티 영상 동시 처리, 비용 최적화

### Phase 5 (RC) - 8주 목표
- Task 4.0: 프롬프트 최적화
- **목표**: 정확도 98%+, 벤치마크 완료

### Phase 6 (프로덕션) - 9주 목표
- Task 5.0: 배포 준비
- **목표**: Docker 배포, 문서 완성

### Phase 7 (선택) - 11주 목표
- Task 6.0: 프론트엔드 UI
- **목표**: 사용자 친화적 웹 인터페이스

---

## ⚠️ 주요 리스크 및 대응 방안

| 리스크 | 영향 | 확률 | 대응 방안 |
|-------|------|------|----------|
| Gemini API rate limit 초과 | 높음 | 중간 | 배치 API 사용, 큐 시스템, exponential backoff |
| 정확도 편차 (영상 품질) | 중간 | 중간 | Few-shot 예제, 신뢰도 임계값, Manual Review |
| JSON 파싱 실패 | 중간 | 중간 | Retry 로직, Fallback 파서, 정규표현식 보강 |
| 대량 처리 비용 과다 | 낮음 | 낮음 | 배치 할인 50%, 캐싱 전략, 비용 모니터링 |
| 타임스탬프 오차 | 낮음 | 낮음 | ±2초 허용, 수동 검증 플래그 |

---

## 💰 비용 예측 (11주 개발 + 1년 운영)

### 개발 비용 (테스트 영상 분석)
- 샘플 영상 100개 (각 10분): $5.10 (배치: $2.60)
- 벤치마크 영상 1000개: $51 (배치: $26)
- **총 개발 비용**: $56.10 (배치: $28.60)

### 운영 비용 (월간 예상)
- 월 1,000개 영상 (각 1시간): $310 (배치: $160)
- 월 10,000개 영상 (각 5분): $232 (배치: $116)

### ROI 계산 (vs 기존 ATI 방식)
- 개발 기간: 11주 (vs 24주) → **54% 단축**
- 운영 비용: $160/월 (vs $2,000/월) → **92% 절감**
- 인프라 비용: $0 (vs GPU 서버 $1,000/월) → **100% 절감**

---

## 📝 다음 단계

**현재 상태**: Phase 1 (MVP) 완료 ✅, Parent Tasks 생성 완료 ✅

**사용자 확인 필요**:
1. Parent Tasks 구조가 적절한가요?
2. 예상 소요 시간 (11주) 및 우선순위가 합리적인가요?
3. 프론트엔드 UI (Task 6.0)를 포함할까요? (선택)
4. 추가/제거할 Task가 있나요?

**승인 후 진행**:
- 사용자가 **"Go"** 또는 **"승인"**이라고 하면 → Sub-Tasks 상세 생성
- Sub-Tasks에는 각 파일별 1:1 테스트 페어링 포함
- Task 0.0.6~0.0.9 먼저 완료 후 Phase 2 시작

---

## 📚 참고 문서

- **PRD**: `docs/prd_gemini_optimized.md`
- **기존 PRD**: `docs/prd.md` (ATI 요구사항)
- **비용 분석**: `test_results/cost_analysis.md`
- **테스트 결과**: `test_results/gemini_analysis_result_001.md`
- **샘플 스크립트**: `scripts/test_gemini_poker.py`, `scripts/wait_and_analyze.py`

---

**문서 종료**

✅ **Phase 0.5 Part 1 완료** (Parent Tasks 생성)

```bash
# 다음 명령으로 검증
bash scripts/validate-phase-0.5.sh 0001
```

**변경 이력**:
- **2025-11-18 (v2.0)**: Gemini 2.5 Flash 기반 아키텍처로 전면 재작성
  - Qwen3-VL → Gemini 2.5 Flash
  - 6단계 파이프라인 → 단일 API 호출
  - GPU 요구사항 제거
  - 비용 효율성 92% 개선
  - 처리 시간 75% 단축
- **2025-11-18 (v1.0)**: 초기 버전 (Qwen3-VL 기반)
