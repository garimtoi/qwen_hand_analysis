# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

**Repository**: Poker Video Analyzer (Gemini-powered)
**Version**: 0.8.0 (Long Video Analysis Support)
**Server Port**: `5001` (Backend) / `5000` (Frontend)

---

## Critical Architecture Decisions (Read First!)

**MUST-KNOW before ANY code changes:**

1. **Thread-Safe Singletons**: ALL services use double-checked locking. NEVER instantiate directly:
   ```python
   # ❌ BAD
   service = GeminiService()
   # ✅ GOOD
   from backend.api.services.gemini_service import get_gemini_service
   service = get_gemini_service()
   ```

2. **Local-First Architecture**: 로컬 파일 기반 저장이 기본입니다. Firestore는 선택적 확장입니다.
   - **Primary**: JSONL 파일 (`output/{video_id}/`)
   - **Optional**: Firestore (클라우드 동기화 필요 시)

3. **PHH v3.0 Schema**: 로컬/클라우드 모두 동일한 PHH 표준 스키마 사용.

4. **Dual Caching**: File URI cache (48h) + Context cache (75% cost reduction). Both layers required.

5. **Validation Pipeline**: PostProcessor auto-fixes 90% of errors. Never skip validation.

6. **WebSocket Auto-Broadcast**: `JobService.update_progress()` broadcasts automatically. No separate broadcast logic needed.

7. **Tests are Local-Only**: 테스트는 로컬 파일과 mock만 사용. 외부 서비스 의존성 없음.

---

## Common Commands

```bash
# Start server
python scripts/start_api_server.py  # → http://localhost:5001

# Run all tests
pytest backend/tests/ -v

# Run single test
pytest backend/tests/ -k "test_name" -v

# Run with coverage
pytest backend/tests/ --cov=backend/api/services --cov-report=term-missing

# Run concurrency tests (after modifying singletons)
pytest backend/tests/test_concurrency.py -v

# Check Firestore setup
python scripts/check_firestore_setup.py

# Analyze GCS video → Firestore
python scripts/analyze_gcs_to_firestore.py gs://bucket/video.mp4 --tournament-id WSOP2025 --day 1 --table 1

# Analyze long video (10+ hours) - requires FFmpeg
python scripts/analyze_long_video.py gs://bucket/10hour_video.mp4 --tournament-id WSOP2025 --day 1 --table 1

# PostgreSQL migrations (OTT Platform)
python deployment/db/run_migration.py  # Run full-text search migration
python deployment/db/test_search.py    # Test search functionality
```

### Environment Variables
```bash
# Required
GEMINI_API_KEY=your_key          # Gemini API 키 (필수)

# Optional (Firestore/GCS 사용 시)
GCP_PROJECT_ID=your_project      # GCP 프로젝트 (선택)
GOOGLE_APPLICATION_CREDENTIALS=path/to/service-account.json  # 서비스 계정 (선택)

# SMB/NAS Connection (NAS 스캔 사용 시)
SMB_USERNAME=your_username       # SMB 사용자명
SMB_PASSWORD=your_password       # SMB 비밀번호
SMB_DOMAIN=your_domain           # SMB 도메인 (선택)
SMB_TIMEOUT=30                   # 연결 타임아웃 (초)
SMB_MAX_RETRIES=3                # 최대 재시도 횟수

# PostgreSQL (OTT Platform)
POSTGRES_HOST=localhost          # PostgreSQL 호스트
POSTGRES_PORT=5432               # PostgreSQL 포트
POSTGRES_DB=pokervod             # 데이터베이스 이름
POSTGRES_USER=postgres           # 사용자명
POSTGRES_PASSWORD=postgres       # 비밀번호
```

### Windows PYTHONPATH Fix
```powershell
# If "ModuleNotFoundError: No module named 'backend'" occurs:
$env:PYTHONPATH = (Get-Location).Path
```

### Frontend Commands
```bash
cd frontend

# Development server
npm run dev            # → http://localhost:5000

# Build & Production
npm run build          # Next.js production build
npm run start          # Start production server

# Quality checks
npm run lint           # ESLint check
npm run type-check     # TypeScript type checking

# E2E Tests (Playwright)
npm run test:e2e       # Run all E2E tests
npm run test:e2e:ui    # Playwright UI mode
npm run test:e2e:headed  # Run with browser visible
npm run test:e2e:report  # Show test report
```

---

## Key Files

| File | Purpose |
|------|---------|
| `backend/api/main.py` | FastAPI entry point |
| `backend/api/services/gemini_service.py` | Gemini API wrapper with dual caching |
| `backend/api/services/job_service.py` | Job state + WebSocket broadcasting |
| `backend/api/services/long_video_analyzer.py` | 10+ hour video analysis (chunking) |
| `backend/api/services/search_service.py` | PostgreSQL full-text search engine |
| `backend/storage/firestore_writer.py` | PHH v3.0 Firestore storage |
| `backend/validation/post_processor.py` | Auto-fix validation errors |
| `backend/prompts/master_prompt.py` | V1/V2/V3 prompts (V3 recommended) |
| `backend/api/routes/ott.py` | OTT Platform API routes (search, catalog, etc) |
| `backend/api/services/nas_scanner.py` | NAS 스캔 + SMB 연결 관리 |

---

## Architecture

### Thread-Safe Singleton Pattern

All services use double-checked locking:

```python
import threading

_service_instance = None
_service_lock = threading.Lock()

def get_service() -> ServiceClass:
    global _service_instance
    if _service_instance is None:  # First check (fast path)
        with _service_lock:
            if _service_instance is None:  # Second check (inside lock)
                _service_instance = ServiceClass()
    return _service_instance
```

**Core Services**:
- `GeminiService`: Gemini API + dual caching (file URI + context)
- `JobService`: In-memory state + WebSocket broadcast
- `FileCacheService`: 48h TTL file URI cache
- `ContextCacheService`: 75% cost reduction via Gemini context cache
- `LocalStorage`: JSONL 파일 기반 저장 (Primary)
- `FirestoreService`: Firestore CRUD (Optional - 클라우드 동기화)
- `LongVideoAnalyzer`: 10+ hour video chunking + deduplication
- `NASScanner`: NAS 디렉터리 스캔 + SMB 인증/재연결

### Data Flow (Local-First Architecture)

```
1. VIDEO INPUT: 로컬 파일 또는 GCS URI
2. CACHE CHECK: FileCacheService (48h TTL)
3. GEMINI: Upload → Context cache → V2/V3 prompt → JSON parse
4. VALIDATION: CardFormat → Timestamp → Completeness → Consistency → PostProcessor
5. STORAGE:
   - PRIMARY: JSONL 파일 → output/{video_id}/ (로컬)
   - OPTIONAL: Firestore → videos/{id} + hands_phh/{id} (클라우드)
6. BROADCAST: WebSocket progress updates to connected clients
```

### PHH v3.0 Schema

**Storage Locations**:
- **Local (Primary)**: `output/{video_id}/` - JSONL 파일들
- **Cloud (Optional)**: Firestore `videos/{video_id}` + `hands_phh/{hand_id}`

**PHH Action Notation**:
- `"d dh p1 Ac2d"` = Deal hole cards to player 1
- `"p1 cbr 150"` = Player 1 bet/raise to 150
- `"p2 f"` = Player 2 folds

---

## Testing

### Test Files

| Test File | Coverage |
|-----------|----------|
| `test_firestore_service.py` | Firestore CRUD + batch ops |
| `test_job_service.py` | Job lifecycle + dual-write |
| `test_concurrency.py` | Thread-safety under load |
| `test_analysis_queue.py` | Queue management |
| `test_retry_handler.py` | Exponential backoff |

### Critical Testing Rules

1. **Reset singletons in conftest.py**:
   ```python
   @pytest.fixture(autouse=True)
   def reset_singletons():
       import backend.api.services.job_service as job_svc
       job_svc._job_service_instance = None
       yield
   ```

2. **Tests are Local-Only**: 외부 서비스(Firestore, GCS) 의존성 없이 테스트:
   ```python
   # Mock 사용 또는 로컬 파일만 테스트
   def test_function():
       # 로컬 JSONL 저장/읽기 테스트
       pass
   ```

3. **Mock External Services** (필요 시):
   ```python
   @patch('backend.api.services.job_service.get_firestore_service')
   def test_with_mock(mock_fs):
       # Firestore 관련 로직 테스트
   ```

---

## Troubleshooting

### Common Errors

**"GEMINI_API_KEY not set"**:
```bash
python -c "from dotenv import load_dotenv; import os; load_dotenv(); print(os.getenv('GEMINI_API_KEY'))"
```

**Firestore collection name mismatch**:
```python
# ❌ Old v2.0
db.collection('hands')

# ✅ PHH v3.0
db.collection('hands_phh')
```

**WebSocket connection fails**:
```bash
curl http://localhost:5001/health  # Verify server is running
```

**Upload takes too long (cache not working)**:
```bash
cat file_cache.json  # Check cache exists
rm file_cache.json   # Force re-upload
```

---

## Git Workflow

**Commit Format**: `type: description (vX.Y.Z) [PRD-NNNN]`

Types: `feat` | `fix` | `docs` | `refactor` | `perf` | `test` | `chore`

Example: `feat: Add video upload endpoint (v0.2.0) [PRD-0001]`

---

## Documentation

**Core Documents** (only these):
- `docs/README.md` - User overview (Korean)
- `docs/DOCS.md` - Technical guide (English)
- `CLAUDE.md` - Developer guide (this file)

**Rule**: Always update existing docs. Never create new markdown files in `docs/`.

---

## CI/CD Workflow v2.0

### GitHub Actions Matrix

3개 영역 병렬 테스트 (클라우드 실행):

```yaml
# .github/workflows/parallel-quality-gates.yml
strategy:
  matrix:
    area: [frontend, backend, infra]
  fail-fast: false
  max-parallel: 3
```

### PR-Agent AI 코드 리뷰 (Groq 무료 티어)

```bash
# 설정 방법
1. https://console.groq.com 에서 API 키 발급 (무료)
2. GitHub Secrets에 GROQ_API_KEY 추가
   gh secret set GROQ_API_KEY

# 지원 명령어 (PR 코멘트에서)
/review        - 코드 리뷰 실행
/describe      - PR 설명 자동 생성
/improve       - 코드 개선 제안
/ask <질문>    - PR 관련 질문
```

**모델**: Llama 3.3 70B (Groq 무료 티어, 초고속 추론)

### Slash Commands

| 명령어 | 설명 |
|--------|------|
| `/setup-github` | GitHub Secrets, Actions 권한 설정 가이드 |
| `/workflow-v2` | v2.0 병렬 에이전트 워크플로우 실행 |

### 관련 파일

| 파일 | 용도 |
|------|------|
| `.github/workflows/parallel-quality-gates.yml` | GitHub Actions Matrix |
| `.github/workflows/pr-agent.yml` | PR-Agent AI 리뷰 |
| `.pr_agent.toml` | PR-Agent 설정 (Groq 모델) |
| `.claude/AUTO_WORKFLOW.md` | 자동화 워크플로우 문서 |

---

## Quick Links

- API Docs: http://localhost:5001/docs
- PRDs: `tasks/prds/`
- Task Lists: `tasks/`

## OTT Platform (PokerVOD)

### 디자인 레퍼런스
- **WSOP TV Prototype**: https://garimto81.github.io/wsoptv/
- **디자인 가이드**: `docs/DOCS.md` (OTT Platform Design Guide 섹션)

### 핵심 디자인 컨셉
| 요소 | 스타일 |
|------|--------|
| 배경색 | `#141414` (Netflix Dark) |
| 브랜드 강조 | `#e50914` (WSOP Red) |
| 승률 표시 | `#22c55e` (Green) |
| All-In 태그 | `#dc2626` (Red) |

### OTT 카테고리 구조
| 카테고리 | 아이콘 | 설명 |
|----------|--------|------|
| Legendary Heads-Up | 🏆 | 전설적 1:1 대결 |
| High Stakes Cash Games | 💰 | 고액 캐시 게임 |
| WSOP Highlights | ⭐ | 연도별 하이라이트 |
| The Vault | 🗄️ | 50년 포커 역사 아카이브 |
| All-In Action | 💥 | 올인 핸드 모음 |
| Epic Showdowns | 🃏 | 쇼다운 명장면 |

### 포커 특화 UI 컴포넌트
- **Skip to Action**: Pre-flop → Flop → Turn → River 버튼
- **Hand Timeline**: 타임라인 마커 (하이라이트/올인 표시)
- **Odds Overlay**: 실시간 승률 표시
- **Hole Cards Display**: 홀 카드 시각화
