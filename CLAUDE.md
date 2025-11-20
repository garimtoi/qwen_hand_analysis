# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

**Repository**: Poker Video Analyzer (Gemini-powered)
**Version**: 0.7.0 (PHH Standard Migration) + PRD-0002 (GCS Video Management)
**Status**: PHH v3.0 schema migration completed (pre-execution), PRD-0002 development in progress
**Last Updated**: 2025-01-20

---

## Project Overview

A FastAPI-based backend service that analyzes poker tournament videos using Google's Gemini 2.5 Flash API to automatically extract hand histories, detect cards, and parse player actions.

**Core Purpose**: Automate poker hand history extraction from recorded tournament videos for post-game analysis.

**Current Phase**: Phase 6.5 (PHH Standard Migration) + PRD-0002 (GCS Video Management)
- ✅ Phase 1-4: Core implementation completed
- ✅ Phase 5: FastAPI + WebSocket streaming completed
- ✅ Phase 5.5: Upload optimizations (95% time reduction, 75% cost savings)
- ✅ Phase 6: GCS → Gemini → Firestore pipeline (no local JSONL intermediate)
- ✅ **Phase 6.5**: PHH (Poker Hand History) Standard Migration (Ready for execution)
  - ✅ Backup/deletion scripts created with safety checks
  - ✅ FirestoreWriter completely rewritten for PHH v3.0
  - ✅ API endpoints updated to use PHH schema
  - ✅ Firestore indexes updated for hands_phh collection
  - ✅ 85% storage reduction (actions as PHH notation strings)
  - ✅ IEEE-recognized format compatibility
  - ⏸️ **Awaiting user confirmation to execute migration**
- 🔄 **PRD-0002**: GCS Video Management & Batch Analysis System (In Progress)
  - Automated scanning of unanalyzed GCS videos
  - Batch analysis UI with multi-select
  - Retry handler with exponential backoff
  - Auto-scan script (30-min intervals)
  - State management (pending → processing → completed → failed)
- ⏸️ Phase 7: Vector Search + BigQuery integration
- ⏸️ Phase 8: Frontend development

---

## Technology Stack (Implemented)

### Backend (✅ Complete)
- **Framework**: FastAPI 0.104.1 + Uvicorn 0.24.0
- **AI Model**: Google Gemini 1.5 Flash (API-based, upgraded to 2.5 when available)
- **Video Processing**: Gemini native video understanding (no frame extraction)
- **Data Parsing**: Custom JSON parsers + JSONL output
- **API Protocol**: REST + WebSocket (real-time progress streaming)
- **Optimizations**:
  - File URI Caching (48h TTL, 100% upload elimination on cache hit)
  - Context Caching (75% cost reduction via cached tokens)
  - Resumable Upload (3x retry with exponential backoff)

### Frontend (⏸️ Pending)
- **Framework**: Next.js 15 (App Router) - Not yet implemented
- **UI**: React 19, TailwindCSS - Planned
- **State**: Zustand - Planned
- **Video Player**: Video.js or Plyr - Planned
- **Charts**: Recharts - Planned

### Database & Storage (✅ Phase 6.5 - PHH Standard)
- **Firestore**: NoSQL document database with **PHH v3.0** (Poker Hand History) standard format
  - Collection: `hands_phh/{hand_id}` (flat structure, no subcollections)
  - Actions: PHH notation strings (85% storage reduction)
  - IEEE-recognized format (arXiv:2312.11753)
  - Compatible with PokerKit library
- **BigQuery**: Analytics data warehouse (auto-sync via Firebase Extension)
- **GCS**: Video storage (direct Gemini access, no local upload)
- **Vector Search**: Vertex AI embeddings (768-dim, text-embedding-004)
- **Local Storage**: Optional JSONL backup (debugging only)

### Infrastructure
- **GPU**: NOT required (Gemini API handles processing)
- **Caching**: File URI cache (48h TTL) + Context cache (75% cost reduction)
- **API Cost**: ~$0.0097 per 5-minute video (37% cheaper with caching)

---

## Directory Structure (Actual)

```
qwen_hand_analysis/
├── backend/                        # FastAPI backend (✅ Complete)
│   ├── api/
│   │   ├── main.py                # FastAPI app entry point
│   │   ├── routes/
│   │   │   ├── analyze.py         # /api/analyze, /api/upload, /api/jobs
│   │   │   ├── hands.py           # /api/hands/{video_id}
│   │   │   └── queue.py           # ⭐ PRD-0002: /api/queue/* endpoints
│   │   ├── services/
│   │   │   ├── gemini_service.py  # Gemini API integration
│   │   │   ├── job_service.py     # Job state management
│   │   │   ├── file_cache_service.py      # File URI caching (48h TTL)
│   │   │   ├── context_cache_service.py   # Context caching (cost reduction)
│   │   │   ├── analysis_queue.py          # ⭐ PRD-0002: Queue management service
│   │   │   └── retry_handler.py           # ⭐ PRD-0002: Automatic retry logic
│   │   └── websockets/
│   │       ├── progress.py        # WebSocket /ws/progress/{job_id}
│   │       └── connection_manager.py  # Multi-client manager
│   ├── models/
│   │   └── schemas.py             # Pydantic data models (Hand, Player, etc.)
│   ├── parsers/
│   │   ├── gemini_parser.py       # Natural language → structured data
│   │   ├── json_parser.py         # JSON response parser
│   │   └── jsonl_converter.py     # Hands → JSONL output
│   ├── storage/                   # ⭐ NEW - Firestore integration
│   │   └── firestore_writer.py    # Firestore save/query service
│   └── prompts/
│       └── master_prompt.py       # V1/V2/V3 prompts + refinement
│
├── scripts/                        # Utility scripts (40+ files)
│   ├── start_api_server.py        # Server startup wrapper
│   ├── test_phase5_api.py         # Full API integration tests
│   ├── test_gemini_poker.py       # Gemini API test
│   ├── test_context_cache.py      # Context caching tests
│   ├── analyze_gcs_to_firestore.py         # ⭐ GCS → Firestore pipeline
│   ├── test_firestore_from_jsonl.py        # ⭐ JSONL → Firestore test
│   ├── check_firestore_setup.py            # ⭐ Environment check
│   ├── auto_scan_and_analyze.py            # ⭐ PRD-0002: Auto-scan script (30-min)
│   └── batch_upload_*.py          # Batch processing tools
│
├── docs/                           # Documentation (24 files)
│   ├── QUICKSTART.md              # 5-minute quick start guide
│   ├── PHASE5_SUMMARY.md          # Phase 5 completion summary
│   ├── PHASE5.5_OPTIMIZATION_SUMMARY.md  # Optimization results
│   ├── FILE_CACHING_IMPLEMENTED.md
│   ├── CONTEXT_CACHING_IMPLEMENTED.md
│   ├── RESUMABLE_UPLOAD_IMPLEMENTED.md
│   ├── FIRESTORE_SCHEMA_DESIGN.md          # ⭐ Firestore schema (9,000 lines)
│   ├── FIRESTORE_QUICKSTART.md             # ⭐ Firestore setup guide
│   └── FIRESTORE_IMPLEMENTATION_SUMMARY.md # ⭐ Phase 6 summary
│
├── output/                         # Analysis results (JSONL files)
│   └── {video_id}/
│       └── hands.jsonl
│
├── uploads/                        # Uploaded video files
│
├── file_cache.json                 # File URI cache (48h TTL)
├── context_cache.json              # Context cache metadata
├── requirements.txt                # Python dependencies
└── tasks/                          # PRD and task lists
    ├── prds/
    │   ├── 0001-prd-poker-video-analyzer.md
    │   └── 0002-prd-gcs-video-management.md    # ⭐ PRD-0002
    ├── 0001-tasks-poker-video-analyzer.md
    └── 0002-tasks-gcs-video-management.md      # ⭐ Task breakdown
```

---

## Implemented Features

### 1. Video Upload & Analysis (✅ Complete)
- **Formats**: MP4, AVI, MOV, MKV, FLV, WMV (max 5GB)
- **Upload Methods**:
  - Direct file path (`POST /api/analyze`)
  - Multipart upload (`POST /api/upload`)
- **Optimizations**:
  - File URI Caching (48h TTL, eliminates re-upload)
  - Resumable upload with 3x retry
  - Real-time upload speed monitoring

### 2. Card & Action Detection (✅ Complete)
- **Gemini API**: Native video understanding (no frame extraction)
- **Prompt Versions**:
  - V1: Natural language responses
  - V2: Structured JSON output
  - V3: Few-shot examples (highest accuracy)
- **Detects**:
  - Community cards (flop/turn/river) with timestamps
  - Player hole cards (when shown)
  - Actions (FOLD, CHECK, CALL, BET, RAISE, ALL-IN)
  - Pot sizes, stack sizes, winners
- **Iterative Refinement**: Re-queries if hand count seems incomplete

### 3. Real-Time Progress Streaming (✅ Complete)
- **WebSocket**: `ws://localhost:8000/ws/progress/{job_id}`
- **Features**:
  - Real-time progress updates (0-100%)
  - Current step messages
  - Hands detected counter
  - Auto-reconnect with ping/pong
  - Multi-client support

### 4. Data Output (✅ Complete)
- **JSONL Format**: One hand per line
- **REST API**: `GET /api/hands/{video_id}`
- **Structured Data**:
  - Hand number, timestamps (start/end)
  - Board cards (flop/turn/river)
  - Players (name, position, hole cards, actions)
  - Pot size, winner, win method
  - Confidence scores

### 5. Firestore Direct Storage (✅ Phase 6 Complete)
- **GCS → Firestore Pipeline**: No local JSONL intermediate step
- **Hierarchical Schema**:
  - `videos/{video_id}`: Metadata, blind structure, statistics
  - `hands/{hand_id}`: Hand data with pot size (BB & chips)
  - `hands/{hand_id}/players/`: Player subcollection
  - `hands/{hand_id}/actions/`: Action subcollection
- **Dynamic BB → Chips Conversion**: `pot_chips = pot_bb × big_blind`
- **Vector Search Ready**: Summary + 768-dim embedding fields
- **BigQuery Integration**: Auto-sync via Firebase Extension
- **Test Infrastructure**: Setup check, JSONL → Firestore test, E2E pipeline

### 6. Not Yet Implemented (⏸️ Pending)
- ⏸️ Vector embeddings (Vertex AI text-embedding-004)
- ⏸️ BigQuery sync setup (Firebase Extension installation)
- ❌ Equity calculation (Monte Carlo simulation)
- ❌ Frontend dashboard (Next.js)
- ❌ Video playback synchronization
- ❌ PDF report generation

---

## Architecture & Design Patterns

### Service Layer Architecture

**Singleton Services** (prevent duplicate initialization):
```python
# Pattern used throughout codebase
_gemini_service_instance = None

def get_gemini_service() -> GeminiService:
    global _gemini_service_instance
    if _gemini_service_instance is None:
        _gemini_service_instance = GeminiService()
    return _gemini_service_instance
```

**Services**:
- `GeminiService`: Gemini API wrapper with caching
- `JobService`: In-memory job state tracking + WebSocket broadcasting
- `FileCacheService`: File URI caching (48h TTL)
- `ContextCacheService`: Context cache management
- `ConnectionManager`: WebSocket multi-client manager

### Prompt Engineering

**Three-tier prompt system** (`backend/prompts/master_prompt.py`):

1. **V1 (Natural Language)**: Human-readable responses, good for debugging
2. **V2 (JSON Output)**: Structured output, faster parsing
3. **V3 (Few-Shot)**: Best accuracy with examples, recommended for production

**Iterative Refinement**:
- First pass: V2 or V3 prompt
- If `hands_found < expected_hands`: Run refinement prompt
- Refinement uses context cache (75% cost reduction)

### Caching Strategy

**Two-layer cache** (95% time reduction + 75% cost reduction):

```
Layer 1: File URI Cache (file_cache.json)
  - Stores Gemini file URIs for 48h
  - Eliminates re-upload (16 min → 0 sec)
  - File change detection via size comparison

Layer 2: Context Cache (Gemini server-side)
  - Caches video + system instructions
  - TTL: 5 min - 24h (default 1h)
  - Reduces token cost by 75% for cached tokens
```

### WebSocket Broadcasting Pattern

**Job updates trigger automatic WebSocket broadcasts**:

```python
# In job_service.py
def update_progress(self, job_id, message, progress):
    # Update in-memory state
    job.current_step = message
    job.progress = progress

    # Broadcast to all connected WebSocket clients
    asyncio.create_task(self._broadcast_progress(job_id, "progress"))
```

**Enables**: Real-time UI updates without polling

### Error Handling

**Retry Logic** (exponential backoff):
```python
# Resumable upload with 3x retry
for attempt in range(1, max_retries + 1):
    try:
        video_file = genai.upload_file(path, resumable=True)
        break
    except Exception as e:
        if attempt < max_retries:
            wait_time = 2 ** attempt  # 2s, 4s, 8s
            time.sleep(wait_time)
```

**Applied to**: File upload, API calls, WebSocket connections

---

## Testing Requirements

**Critical Rule**: Every implementation file MUST have a corresponding test file (1:1 pairing)

Examples:
- `backend/app/services/card_recognition.py` → `backend/tests/test_card_recognition.py`
- `frontend/components/VideoUploader.tsx` → `frontend/tests/VideoUploader.test.tsx`

**Testing Strategy**:
- **Unit tests**: pytest (backend), Jest (frontend)
- **Integration tests**: API endpoint tests with mock data
- **E2E tests**: Playwright (Phase 5)
- **Target coverage**: 80%+ for backend, 70%+ for frontend

---

## Performance Requirements

From PRD Section 5:
- 5-minute video analysis completion: <3 minutes (with GPU)
- Concurrent users: 10 (initial goal)
- API response time: <500ms (excluding card recognition)
- Card recognition: <2s per frame
- Equity calculation: <3s (10K Monte Carlo iterations)

---

## Security & Privacy

- Auto-delete uploaded videos after 24 hours post-analysis
- Local-first processing (privacy guarantee)
- HTTPS mandatory in production
- Environment variables for all secrets (never hardcode)
- No secrets in `.gitignore` (see `.gitignore` for patterns)

---

## Reference Projects

Key resources to reference during implementation:

1. **[Gemini API - Video Understanding](https://ai.google.dev/gemini-api/docs/video-understanding)** - Official Gemini video docs
2. **[neuron_poker](https://github.com/dickreuter/neuron_poker)** - Monte Carlo equity calculation
3. **[PokerKit](https://github.com/uoftcprg/pokerkit)** - Hand evaluation library (IEEE 2025)
4. **[poker-vision](https://github.com/MemDbg/poker-vision)** - Fallback card recognition if needed

---

## API Requirements

**Gemini 2.5 Flash** - API-based processing (no GPU needed locally)

- **API Key**: Required from Google AI Studio (https://ai.google.dev/)
- **Cost**: ~$0.0077 per 5-minute video (258 tokens/sec × 300 sec × $0.10/1M tokens)
- **Rate Limits**: Free tier supports reasonable testing; pay-as-you-go for production
- **Internet**: Required for API calls
- **Privacy**: Videos are sent to Google servers (consider if sensitive content)

---

## Current Limitations

From PRD Section 6 (updated for Gemini):

- Minimum video resolution: 720p (for accurate card detection)
- Camera angle: Top-down or player POV only
- Game type: Texas Hold'em only (initial version)
- Card visibility: Gemini can detect cards but accuracy depends on visibility
- Quality: No heavy filters/effects on video
- Internet dependency: Requires stable internet for API calls
- Privacy: Videos uploaded to Google servers (24-hour retention policy recommended)

---

## Poker Terminology

For reference when implementing equity calculations:

- **VPIP**: Voluntarily Put money In Pot (voluntary pot participation rate)
- **PFR**: Pre-Flop Raise (preflop raise rate)
- **Outs**: Number of cards that can improve hand to winning
- **Pot Odds**: Ratio of pot size to call cost
- **Monte Carlo**: Probability calculation via random simulation
- **Equity**: Win probability percentage

---

## Common Commands

### Setup & Installation
```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Set up API key
echo GEMINI_API_KEY=your_actual_api_key_here > .env

# Or create .env file manually:
# GEMINI_API_KEY=sk-...
```

### Running the Server
```bash
# Method 1: Using the helper script (recommended)
python scripts/start_api_server.py
# → Starts server at http://localhost:8000
# → API docs at http://localhost:8000/docs

# Method 2: Direct uvicorn
cd backend
uvicorn api.main:app --reload --port 8000

# Method 3: From project root
python -m uvicorn backend.api.main:app --reload --port 8000
```

### Testing the API

**Quick health check**:
```bash
curl http://localhost:8000/health
# → {"status": "healthy", "gemini_api": "configured"}
```

**Analyze video (local file)**:
```bash
curl -X POST "http://localhost:8000/api/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "video_path": "C:\\path\\to\\video.mp4",
    "tournament_id": "WSOP_2024",
    "day": 1,
    "table_no": 1,
    "use_refinement": true
  }'
# → Returns job_id
```

**Upload video**:
```bash
curl -X POST "http://localhost:8000/api/upload" \
  -F "file=@video.mp4" \
  -F "tournament_id=WSOP_2024" \
  -F "day=1" \
  -F "table_no=1" \
  -F "use_refinement=true"
```

**Check job status**:
```bash
curl "http://localhost:8000/api/jobs/{job_id}"
```

**Get results**:
```bash
curl "http://localhost:8000/api/hands/{video_id}"
```

### Running Test Scripts
```bash
# Full API integration test
python scripts/test_phase5_api.py

# Test Gemini API directly
python scripts/test_gemini_poker.py path/to/video.mp4

# Test Context Caching
python scripts/test_context_cache.py

# Test file cache
python scripts/test_cache_quick.py

# Verify all imports work
python scripts/test_imports.py
```

### Firestore Testing (Phase 6)

**Setup check**:
```bash
# Check Firestore environment (GCP_PROJECT_ID, credentials, packages)
python scripts/check_firestore_setup.py
```

**JSONL → Firestore test**:
```bash
# Test Firestore save with existing JSONL data
python scripts/test_firestore_from_jsonl.py output/wsop_complete_day1_table1
```

**GCS → Firestore E2E pipeline**:
```bash
# Analyze GCS video and save directly to Firestore
python scripts/analyze_gcs_to_firestore.py \
  gs://your-bucket/video.mp4 \
  --tournament-id wsop_2025 \
  --day 1 --table 1 \
  --small-blind 50 --big-blind 100 \
  --save-local  # (optional) also save local JSONL for debugging
```

**Firestore console**:
```
# View data in Firestore console
https://console.cloud.google.com/firestore/data/videos/{video_id}?project={project_id}
```

**See also**: `docs/FIRESTORE_QUICKSTART.md` for detailed setup guide

### Viewing Results
```bash
# Results are saved in output/{video_id}/hands.jsonl
cat output/video_xyz789/hands.jsonl

# Pretty-print JSON
python -m json.tool output/video_xyz789/hands.jsonl
```

### Cache Management
```bash
# View file cache
cat file_cache.json

# Clear file cache (force re-upload)
rm file_cache.json

# View context cache metadata
cat context_cache.json
```

---

## Git Workflow

### Branching Strategy
- Main branch: `main`
- Feature branches: `feature/PRD-0001-<feature-name>`
- Current branch (to be created): `feature/PRD-0001-poker-analyzer`

### Commit Convention
Format: `type: description (vX.Y.Z) [PRD-0001]`

Types:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation
- `test`: Tests
- `refactor`: Code refactoring
- `perf`: Performance improvement
- `chore`: Maintenance

Example: `feat: Add video upload endpoint (v0.2.0) [PRD-0001]`

---

## Performance Benchmarks

### Upload Optimization Results (Phase 5.5)

**Before Optimization**:
- Video upload: 965s (16 min) per request
- Total analysis time: ~17 min per video
- API cost: $0.01530 per video

**After Optimization**:
- First request: 17 min (same)
- Cached request (48h): **44s** (95.4% faster!)
- API cost (cached): **$0.00383** (75% cheaper!)

**Optimization Components**:
1. File URI Caching: 16 min → 0s upload (100% elimination)
2. Context Caching: 75% cost reduction on cached tokens
3. Resumable Upload: 3x retry with exponential backoff

### API Response Times

- Health check: <50ms
- Start analysis job: <100ms
- Job status query: <10ms
- Results retrieval: <50ms (JSONL read from disk)
- WebSocket connection: <100ms

### Tested Video Characteristics

**Sample Video**:
- Size: 1.5GB
- Duration: 10 minutes
- Format: MP4
- Hands detected: 4-6 hands (varies by content)

**Supported**:
- Formats: MP4, AVI, MOV, MKV, FLV, WMV
- Max size: 5GB
- Min resolution: 720p recommended

---

## Important Implementation Notes

### 1. Caching System
**File URI Cache** (`file_cache.json`):
- Automatically prevents re-uploading same video within 48h
- Uses file size for change detection (not hash, for performance)
- Windows/Linux path normalization handled automatically
- Clear cache to force re-upload: `rm file_cache.json`

**Context Cache** (Gemini server-side):
- Created on first V2 analysis, reused in refinement
- Default TTL: 1 hour (adjustable 5min-24h)
- 75% cost reduction for cached tokens
- Automatically expires, no manual cleanup needed

### 2. Prompt Engineering Best Practices
**Prompt version selection**:
- V1 (Natural Language): Debugging only, hard to parse
- V2 (JSON Output): Good balance of accuracy and parseability
- V3 (Few-Shot): **Recommended** - highest accuracy with examples

**Iterative Refinement**:
- Enable with `use_refinement=true`
- Triggers if initial response has fewer hands than expected
- Uses same context cache (minimal extra cost)
- Improves recall by ~20-30%

### 3. WebSocket Connection Management
- **Auto-broadcast**: Job updates automatically send WebSocket messages
- **Multi-client**: Same job_id can have multiple WebSocket connections
- **Ping/Pong**: Keeps connections alive, auto-reconnects
- **No polling needed**: Real-time updates pushed to clients

### 4. Error Handling Patterns
**Retry with exponential backoff** (everywhere):
```python
for attempt in range(1, 4):  # 3 attempts
    try:
        result = risky_operation()
        break
    except Exception as e:
        if attempt < 3:
            time.sleep(2 ** attempt)  # 2s, 4s, 8s
        else:
            raise  # Final attempt, propagate error
```

**Applied to**:
- File uploads (network failures)
- Gemini API calls (rate limits)
- WebSocket connections (disconnects)

### 5. Data Model Design
**Pydantic schemas** (`backend/models/schemas.py`):
- All API requests/responses typed
- Auto-validation of input data
- JSON serialization built-in
- Enums for actions, streets, win methods

**JSONL output format**:
- One hand per line (easy to stream)
- Each line is valid JSON
- Tools: `jq`, `python -m json.tool`

### 6. API Key Security
**Never commit** `.env` to git:
```gitignore
.env
*.key
secrets/
```

**Use `.env.example`** for documentation:
```bash
GEMINI_API_KEY=your_key_here
GCP_PROJECT_ID=your_project  # Optional, for Vertex AI
```

### 7. Known Limitations
- **In-memory job storage**: Lost on server restart (use Redis in production)
- **No authentication**: Anyone can access API (add JWT in Phase 6)
- **Single server**: No horizontal scaling (use distributed queue in production)
- **File storage**: Local disk only (use GCS/S3 in production)

---

## API Endpoints Reference

### Core Endpoints

**GET /** - API information
```json
{
  "service": "Poker Video Analysis API",
  "version": "0.1.0",
  "endpoints": {
    "docs": "/docs",
    "analyze": "POST /api/analyze",
    "upload": "POST /api/upload",
    "jobs": "GET /api/jobs/{job_id}",
    "hands": "GET /api/hands/{video_id}",
    "websocket": "WS /ws/progress/{job_id}"
  }
}
```

**GET /health** - Health check
```json
{
  "status": "healthy",
  "gemini_api": "configured"
}
```

**POST /api/analyze** - Start analysis (local file path)
- Request: `AnalyzeVideoRequest` (video_path, tournament_id, etc.)
- Response: `AnalyzeVideoResponse` (job_id, websocket_url)

**POST /api/upload** - Upload and analyze video
- Content-Type: `multipart/form-data`
- Fields: file, tournament_id, day, table_no, use_refinement
- Response: job_id, video_id, websocket_url

**GET /api/jobs/{job_id}** - Get job status
```json
{
  "job_id": "job_abc123",
  "status": "analyzing",
  "progress": 65.0,
  "current_step": "Analyzing video...",
  "hands_detected": 2,
  "video_id": "video_xyz789",
  "started_at": "2025-01-18T10:00:00Z"
}
```

**GET /api/hands/{video_id}** - Get parsed hands
```json
{
  "video_id": "video_xyz789",
  "hands": [...],
  "total_hands": 4,
  "file_path": "output/video_xyz789/hands.jsonl"
}
```

**WS /ws/progress/{job_id}** - Real-time progress
```json
{
  "type": "progress",
  "job_id": "job_abc123",
  "status": "analyzing",
  "progress": 50.0,
  "message": "Analyzing video...",
  "hands_detected": 2
}
```

### Swagger UI

Interactive API docs: **http://localhost:8000/docs**
- Test all endpoints
- See request/response schemas
- Try file uploads
- View OpenAPI spec

---

## Troubleshooting

### "GEMINI_API_KEY not set" error
```bash
# Check .env file exists
ls -la .env

# Create if missing
echo "GEMINI_API_KEY=your_key_here" > .env

# Verify loaded
python -c "from dotenv import load_dotenv; import os; load_dotenv(); print(os.getenv('GEMINI_API_KEY'))"
```

### "ModuleNotFoundError" when running scripts
```bash
# Ensure you're in project root
cd D:\AI\claude01\qwen_hand_analysis

# Reinstall dependencies
pip install -r requirements.txt

# Check PYTHONPATH
python -c "import sys; print('\n'.join(sys.path))"
```

### WebSocket connection fails
```bash
# Check server is running
curl http://localhost:8000/health

# Test WebSocket with wscat
npm install -g wscat
wscat -c ws://localhost:8000/ws/progress/test_job_id
```

### Upload takes too long
```bash
# First upload will be slow (16 min for 1.5GB)
# Subsequent uploads within 48h use cache (0s)

# Force cache clear
rm file_cache.json

# Check cache status
cat file_cache.json | python -m json.tool
```

### Gemini API quota exceeded
```bash
# Check quota at https://aistudio.google.com/app/apikey
# Free tier: 60 requests/min, 1500 requests/day

# Wait for quota reset or upgrade to paid tier
```

---

## PRD-0002: GCS Video Management System

**Status**: In Development (Week 1: Backend Core)
**Branch**: `feature/PRD-0002-gcs-management`
**Timeline**: 3 weeks

### Overview
Automated system to manage large volumes of GCS videos, detect unanalyzed videos, and provide batch analysis capabilities with automatic retry logic.

### Key Features (Planned)
1. **AnalysisQueue Service** (`backend/api/services/analysis_queue.py`)
   - Scan GCS bucket for unanalyzed videos
   - Compare with Firestore state (exclude completed)
   - Queue batch analysis jobs
   - Get queue status (pending/processing/completed/failed counts)

2. **RetryHandler Service** (`backend/api/services/retry_handler.py`)
   - Maximum 3 retries with exponential backoff (2s, 4s, 8s)
   - Record retry count in Firestore
   - Store error messages on final failure
   - Update to `completed` status on success

3. **Queue API Endpoints** (`backend/api/routes/queue.py`)
   - `GET /api/queue/scan` - Scan for unanalyzed videos
   - `POST /api/queue/batch` - Trigger batch analysis
   - `GET /api/queue/status` - Get queue status
   - `POST /api/queue/retry/{video_id}` - Retry failed video
   - `GET /api/queue/stats` - Get dashboard statistics

4. **Frontend Batch UI** (Week 2)
   - Batch analysis page with multi-select checkboxes
   - State filters (All/Pending/Processing/Completed/Failed)
   - Real-time progress tracking
   - Dashboard with statistics and recent activity

5. **Auto-Scan Script** (`scripts/auto_scan_and_analyze.py`)
   - Runs every 30 minutes (schedule library)
   - Automatically triggers batch analysis for new videos
   - Logging for monitoring

### Data Model Extensions
```typescript
// Firestore videos collection (extended)
interface Video {
  status: 'pending' | 'processing' | 'completed' | 'failed'
  analysis_info: {
    started_at: Timestamp | null
    completed_at: Timestamp | null
    retry_count: number
    last_error: string | null
    hands_detected: number
  }
  priority: number
}

// New: analysis_batches collection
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

### Current Progress
- ✅ Phase 0: PRD validated (339 lines)
- ✅ Phase 0.5: Task list generated (19 parent tasks, 35 sub-tasks)
- ✅ Task 0.0.1: Feature branch created
- 🔄 Task 0.0.2: CLAUDE.md updated
- ✅ Task 0.0.3: schedule library installed
- ⏳ Task 0.0.4: Environment validation

### Success Metrics
- Unanalyzed video detection: 100% within 30 minutes
- Batch analysis success rate: >95%
- Retry success rate: >80%
- Duplicate analysis prevention: 100%

**See**: `tasks/prds/0002-prd-gcs-video-management.md` for full PRD

---

## Next Steps (Phase 6 - Production)

### Immediate Priorities
1. **Database Integration**:
   - PostgreSQL: Persistent job storage
   - Redis: Session management + distributed cache

2. **Frontend Development**:
   - Next.js dashboard
   - Video player with timeline
   - Hand-by-hand review UI

3. **Authentication**:
   - JWT token-based auth
   - API key management
   - Rate limiting per user

4. **Cloud Deployment**:
   - Docker containerization
   - GCS for video storage
   - Vertex AI for direct GCS analysis
   - Load balancer + multi-instance

### Nice-to-Have
- Equity calculator (Monte Carlo simulation)
- PDF report generation
- Email notifications
- Batch processing queue
- Analytics dashboard

---

## Documentation Guidelines

### Core Principle: Update, Don't Create

**CRITICAL**: When adding new information, **ALWAYS update existing core documents** instead of creating new files.

**Core Documents** (These are the ONLY user-facing documentation):
1. **docs/README.md** - User overview + quick start (Korean)
2. **docs/DOCS.md** - Complete technical guide (English)

**Rules**:
- ✅ **Update** existing sections in docs/README.md or docs/DOCS.md
- ✅ **Append** new sections to docs/DOCS.md with Table of Contents update
- ❌ **Never create** new markdown files in docs/ folder
- ❌ **Never create** separate files for features, guides, or FAQs

**Examples**:

**❌ Bad** (Creating new files):
```bash
# Don't do this
docs/GEMINI_QUALITY_SYSTEM.md  # New file
docs/DATA_FLOW.md  # New file
docs/API_GUIDE.md  # New file
```

**✅ Good** (Updating existing):
```bash
# Update Table of Contents
docs/DOCS.md
  9. Quality Validation System  # New section
  10. Data Flow & Ecosystem      # New section

# Append content to existing file
docs/DOCS.md (line 650+)
  ## Quality Validation System
  ...
  ## Data Flow & Ecosystem
  ...
```

### Folder Structure

**Root Level** (Only essential files):
```
qwen_hand_analysis/
├── CLAUDE.md          # Development guide (this file)
├── CHANGELOG.md       # Version history
├── README.md          # Navigation (points to docs/)
├── .gitignore
├── requirements.txt
└── ...
```

**docs/** (User documentation):
```
docs/
├── README.md   # User overview (Korean) - 단 하나의 진입점
└── DOCS.md     # Technical guide (English) - 모든 기술 내용
```

**tasks/** (Development):
```
tasks/
├── prds/       # Product requirements
└── *.md        # Task breakdowns
```

**archive/** (Historical):
```
archive/
├── old_docs/          # Pre-cleanup documentation
├── old_docs_folder/   # Previous docs/ contents
└── ...
```

### When to Update Which Document

**docs/README.md** (User-facing, Korean):
- Project overview and ecosystem
- Quick start guide (5 min)
- Common commands
- Troubleshooting FAQ
- Quick links

**docs/DOCS.md** (Technical, English):
- Architecture details
- Database schema
- API documentation
- Integration guides
- Performance optimization
- System internals

**CLAUDE.md** (Developer, English):
- Development workflow
- PRD references
- Git conventions
- Testing requirements
- Implementation notes

### Documentation Maintenance

**Before creating ANY new .md file**, ask:
1. Can this be a section in docs/DOCS.md? (Usually YES)
2. Is this temporary? (Use archive/ or delete after use)
3. Is this for developers? (Update CLAUDE.md or tasks/)

**Never commit**:
- Temporary analysis files (PROJECT_CLEANUP_REPORT.md, etc.)
- Duplicate documentation
- Outdated guides

**File Count Target**:
- docs/: **2 files** (README.md + DOCS.md)
- Root: **5-8 essential files** (CLAUDE.md, CHANGELOG.md, etc.)
- Total markdown: **<15 files** in entire project

---

**Project Status**: Backend API complete and optimized. Ready for frontend development or production deployment.

**Quick Start**: See `docs/README.md` for 5-minute setup guide.

**Detailed Docs**: See `docs/DOCS.md` for implementation details and optimization results.
