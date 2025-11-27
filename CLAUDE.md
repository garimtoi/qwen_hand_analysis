# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

**Repository**: Poker Video Analyzer (Gemini-powered)
**Version**: 0.7.1 (Long Video Analysis Support)
**Server Port**: `7000`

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

2. **PHH v3.0 Schema**: Collection is `hands_phh` (NOT `hands`). Actions are PHH notation strings (NOT dicts).

3. **Dual Caching**: File URI cache (48h) + Context cache (75% cost reduction). Both layers required.

4. **Validation Pipeline**: PostProcessor auto-fixes 90% of errors. Never skip validation.

5. **WebSocket Auto-Broadcast**: `JobService.update_progress()` broadcasts automatically. No separate broadcast logic needed.

6. **Mock Firestore in Tests**: NEVER hit real Firestore. Always use `@patch` decorators.

---

## Common Commands

```bash
# Start server
python scripts/start_api_server.py  # → http://localhost:7000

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
```

### Environment Variables (Required)
```bash
GEMINI_API_KEY=your_key          # Required
GCP_PROJECT_ID=your_project      # For Firestore
GOOGLE_APPLICATION_CREDENTIALS=path/to/service-account.json
```

### Windows PYTHONPATH Fix
```powershell
# If "ModuleNotFoundError: No module named 'backend'" occurs:
$env:PYTHONPATH = (Get-Location).Path
```

---

## Key Files

| File | Purpose |
|------|---------|
| `backend/api/main.py` | FastAPI entry point |
| `backend/api/services/gemini_service.py` | Gemini API wrapper with dual caching |
| `backend/api/services/job_service.py` | Job state + WebSocket broadcasting |
| `backend/api/services/long_video_analyzer.py` | 10+ hour video analysis (chunking) |
| `backend/storage/firestore_writer.py` | PHH v3.0 Firestore storage |
| `backend/validation/post_processor.py` | Auto-fix validation errors |
| `backend/prompts/master_prompt.py` | V1/V2/V3 prompts (V3 recommended) |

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
- `JobService`: In-memory state + Firestore dual-write + WebSocket broadcast
- `FileCacheService`: 48h TTL file URI cache
- `ContextCacheService`: 75% cost reduction via Gemini context cache
- `FirestoreService`: Firestore CRUD with retry logic
- `LongVideoAnalyzer`: 10+ hour video chunking + deduplication

### Data Flow (GCS → Gemini → Firestore)

```
1. VIDEO INPUT: GCS URI or local file path
2. CACHE CHECK: FileCacheService (48h TTL)
3. GEMINI: Upload → Context cache → V2/V3 prompt → JSON parse
4. VALIDATION: CardFormat → Timestamp → Completeness → Consistency → PostProcessor
5. STORAGE: FirestoreWriter → videos/{id} + hands_phh/{id}
6. BROADCAST: WebSocket progress updates to connected clients
```

### PHH v3.0 Schema

**Firestore Collections**:
- `videos/{video_id}` - Video metadata, blind structure, stats
- `hands_phh/{hand_id}` - PHH Standard format (flat, no subcollections)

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

2. **Mock Firestore** (NEVER hit real Firestore):
   ```python
   @patch('backend.api.services.job_service.get_firestore_service')
   def test_function(mock_fs):
       # Test logic
   ```

3. **Patch where used, not where defined**:
   ```python
   # ❌ BAD
   @patch('backend.api.services.firestore_service.firestore.Client')

   # ✅ GOOD (if lazy-loaded in another module)
   @patch('backend.api.services.job_service.get_firestore_service')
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
curl http://localhost:7000/health  # Verify server is running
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

- API Docs: http://localhost:7000/docs
- PRDs: `tasks/prds/`
- Task Lists: `tasks/`
