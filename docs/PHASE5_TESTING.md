# Phase 5 테스트 가이드

FastAPI 백엔드 및 WebSocket 진행 상황 스트리밍 테스트

## 📋 테스트 범위

### Phase 5 구현 완료 기능

1. **WebSocket 진행 상황 스트리밍**
   - 실시간 작업 진행 상황 업데이트
   - 다중 클라이언트 연결 지원
   - Ping/Pong keepalive 메커니즘

2. **영상 업로드 API**
   - 파일 업로드 (mp4, avi, mov, mkv, flv, wmv)
   - 파일 크기 검증 (5GB 제한)
   - 고유 파일명 생성 (UUID)
   - 자동 백그라운드 분석 시작

3. **작업 관리 시스템**
   - Job 생성 및 상태 추적
   - Progress 업데이트 및 WebSocket 브로드캐스트
   - 에러 처리

## 🚀 빠른 시작

### 1. 의존성 설치

```bash
pip install -r requirements.txt
```

새로 추가된 의존성:
- `aiohttp==3.9.1` - 비동기 HTTP 클라이언트
- `websockets==12.0` - WebSocket 클라이언트

### 2. 환경 변수 설정

`.env` 파일 생성:

```bash
GEMINI_API_KEY=your_api_key_here
GCP_PROJECT_ID=your_project_id  # Optional
```

### 3. 서버 시작

**방법 1: 스크립트 사용**
```bash
python scripts/start_api_server.py
```

**방법 2: 직접 실행**
```bash
uvicorn backend.api.main:app --reload
```

서버가 시작되면:
- 📡 **API**: http://localhost:8000
- 📚 **Docs**: http://localhost:8000/docs
- 🔌 **WebSocket**: ws://localhost:8000/ws/progress/{job_id}

### 4. 테스트 실행

**새 터미널 열고 실행**:

```bash
python scripts/test_phase5_api.py
```

## 📝 테스트 항목

### Test 1: Health Check ✅
- **Endpoint**: `GET /health`
- **검증**: API 서버 정상 작동 및 Gemini API 키 설정 확인

### Test 2: Analyze Endpoint ✅
- **Endpoint**: `POST /api/analyze`
- **검증**: 로컬 영상 파일 경로로 분석 작업 생성
- **Request**:
```json
{
  "video_path": "/path/to/video.mp4",
  "tournament_id": "TEST_TOURNAMENT",
  "day": 1,
  "table_no": 1,
  "use_refinement": false,
  "expected_hands": null
}
```
- **Response**:
```json
{
  "job_id": "job_abc123",
  "status": "pending",
  "message": "Analysis job created successfully",
  "video_id": "video_xyz789",
  "websocket_url": "ws://localhost:8000/ws/progress/job_abc123"
}
```

### Test 3: Upload Endpoint ✅
- **Endpoint**: `POST /api/upload`
- **검증**: 영상 파일 업로드 및 자동 분석 시작
- **Form Data**:
  - `file`: 영상 파일 (multipart/form-data)
  - `tournament_id`: "TEST_UPLOAD"
  - `day`: 1
  - `table_no`: 1
  - `use_refinement`: false
- **Response**: Analyze endpoint와 동일

### Test 4: Job Status ✅
- **Endpoint**: `GET /api/jobs/{job_id}`
- **검증**: 작업 상태 조회
- **Response**:
```json
{
  "job_id": "job_abc123",
  "status": "analyzing",
  "video_id": "video_xyz789",
  "progress": 45.5,
  "current_step": "Analyzing video with V2 prompt...",
  "hands_detected": 3,
  "error": null,
  "started_at": "2025-01-18T10:30:00Z",
  "completed_at": null
}
```

### Test 5: WebSocket Progress Streaming ✅
- **Endpoint**: `WS /ws/progress/{job_id}`
- **검증**: 실시간 진행 상황 메시지 수신
- **Messages**:

**초기 연결**:
```json
{
  "type": "connected",
  "job_id": "job_abc123",
  "status": "analyzing",
  "progress": 0.0,
  "message": "Connected to job job_abc123",
  "hands_detected": null
}
```

**진행 중**:
```json
{
  "type": "progress",
  "job_id": "job_abc123",
  "status": "analyzing",
  "progress": 45.5,
  "message": "Analyzing video with V2 prompt...",
  "hands_detected": 3
}
```

**완료**:
```json
{
  "type": "completed",
  "job_id": "job_abc123",
  "status": "completed",
  "progress": 100.0,
  "message": "Completed",
  "hands_detected": 4
}
```

**에러**:
```json
{
  "type": "error",
  "job_id": "job_abc123",
  "status": "failed",
  "progress": 50.0,
  "message": "Analysis failed",
  "error": "Video upload failed: timeout"
}
```

### Test 6: Ping/Pong ✅
- **WebSocket**: 클라이언트 → "ping" → 서버 → {"type": "pong"}
- **검증**: WebSocket 연결 유지 확인

## 🔧 수동 테스트 (Swagger UI)

브라우저에서 http://localhost:8000/docs 열기

### 1. Health Check
1. `GET /health` 펼치기
2. "Try it out" 클릭
3. "Execute" 클릭
4. Response: `{"status": "healthy", "gemini_api": "configured"}`

### 2. Video Analysis
1. `POST /api/analyze` 펼치기
2. "Try it out" 클릭
3. Request body 입력:
```json
{
  "video_path": "C:\\path\\to\\your\\video.mp4",
  "tournament_id": "TEST",
  "day": 1,
  "table_no": 1,
  "use_refinement": false
}
```
4. "Execute" 클릭
5. Response에서 `job_id` 복사

### 3. Job Status
1. `GET /api/jobs/{job_id}` 펼치기
2. "Try it out" 클릭
3. `job_id` 입력 (위에서 복사)
4. "Execute" 클릭
5. Response에서 진행 상황 확인

### 4. WebSocket (별도 도구 필요)

**Option 1: Chrome Extension (Simple WebSocket Client)**
1. Chrome Web Store에서 "Simple WebSocket Client" 설치
2. URL 입력: `ws://localhost:8000/ws/progress/{job_id}`
3. "Connect" 클릭
4. 실시간 메시지 수신 확인

**Option 2: JavaScript Console (Chrome DevTools)**
```javascript
const ws = new WebSocket('ws://localhost:8000/ws/progress/job_abc123');

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log('Progress:', data);
};

ws.onopen = () => console.log('Connected');
ws.onerror = (error) => console.error('Error:', error);
```

**Option 3: Python Script**
```python
import asyncio
import websockets
import json

async def test_websocket():
    uri = "ws://localhost:8000/ws/progress/job_abc123"
    async with websockets.connect(uri) as websocket:
        async for message in websocket:
            data = json.loads(message)
            print(f"Progress: {data['progress']}% - {data['message']}")

asyncio.run(test_websocket())
```

## 📊 예상 테스트 결과

### 성공 시나리오
```
============================================================
Phase 5 API 테스트 시작
Timestamp: 2025-01-18T10:30:00
============================================================

=== 1. Health Check 테스트 ===
Status: 200
Response: {
  "status": "healthy",
  "gemini_api": "configured"
}
✅ Health check passed

=== 2. Analyze Endpoint 테스트 ===
Status: 200
Response: {
  "job_id": "job_abc123",
  "status": "pending",
  "message": "Analysis job created successfully",
  "video_id": "video_xyz789",
  "websocket_url": "ws://localhost:8000/ws/progress/job_abc123"
}
✅ Analyze endpoint passed

=== 3. Upload Endpoint 테스트 ===
Status: 200
Response: {
  "job_id": "job_def456",
  "status": "pending",
  "message": "File uploaded successfully: test.mp4 (1.50MB)",
  "video_id": "video_uvw012",
  "websocket_url": "ws://localhost:8000/ws/progress/job_def456"
}
✅ Upload endpoint passed

=== 4. Job Status 테스트 (job_id: job_abc123) ===
Status: 200
Response: {
  "job_id": "job_abc123",
  "status": "analyzing",
  "video_id": "video_xyz789",
  "progress": 15.0,
  "current_step": "Uploading video to Gemini API...",
  "hands_detected": null,
  "error": null,
  "started_at": "2025-01-18T10:30:05Z",
  "completed_at": null
}
✅ Job status check passed

=== 5. WebSocket Progress 테스트 (job_id: job_abc123) ===
Listening for 30 seconds...
✅ WebSocket connected

📨 Message #1:
  Type: connected
  Status: analyzing
  Progress: 15.0%
  Message: Connected to job job_abc123

📨 Message #2:
  Type: progress
  Status: analyzing
  Progress: 20.0%
  Message: Uploading video to Gemini API...

📨 Message #3:
  Type: progress
  Status: analyzing
  Progress: 45.0%
  Message: Analyzing video with V2 prompt...

📨 Message #4:
  Type: progress
  Status: analyzing
  Progress: 75.0%
  Message: Analyzing video with V2 prompt...
  Hands Detected: 3

📨 Message #5:
  Type: completed
  Status: completed
  Progress: 100.0%
  Message: Completed
  Hands Detected: 4

✅ Job completed

📊 Total messages received: 5
✅ WebSocket progress streaming passed

============================================================
Phase 5 API 테스트 완료
============================================================
```

## ⚠️  일반적인 문제 해결

### 1. "Connection refused" 에러
**원인**: FastAPI 서버가 실행되지 않음

**해결**:
```bash
# 서버 시작
python scripts/start_api_server.py
```

### 2. "GEMINI_API_KEY not set" 경고
**원인**: 환경 변수 미설정

**해결**:
```bash
# .env 파일 생성
echo "GEMINI_API_KEY=your_key_here" > .env
```

### 3. "Video file not found" 에러
**원인**: 테스트 영상 경로 오류

**해결**:
- `test_phase5_api.py`의 `test_video_path` 수정
- 실제 존재하는 영상 파일 경로 입력

### 4. WebSocket 연결 타임아웃
**원인**: Job이 이미 완료됨 또는 존재하지 않음

**해결**:
- 새 Job 생성 후 즉시 WebSocket 연결
- Job ID가 정확한지 확인

### 5. "File too large" 에러
**원인**: 5GB 이상 파일 업로드 시도

**해결**:
- 더 작은 파일 사용
- 또는 `analyze.py`의 `MAX_FILE_SIZE` 증가

## 📈 성능 벤치마크

예상 성능 (10분 샘플 영상 기준):

| 단계 | 예상 시간 | Progress |
|------|----------|----------|
| 영상 업로드 (Gemini API) | 30-60초 | 0-20% |
| V2 프롬프트 분석 | 60-90초 | 20-70% |
| JSONL 변환 | 1-2초 | 70-100% |
| **총 소요 시간** | **~2-3분** | **100%** |

실제 영상 길이에 따라 달라질 수 있습니다:
- 1분 영상: ~30초
- 10분 영상: ~2-3분
- 60분 영상: ~15-20분

## ✅ Phase 5 완료 조건

다음 모든 테스트가 통과하면 Phase 5 완료:

- [ ] Health check API 응답 (200 OK)
- [ ] Video analyze API 작업 생성 (200 OK)
- [ ] Video upload API 파일 저장 및 작업 생성 (200 OK)
- [ ] Job status API 상태 조회 (200 OK)
- [ ] WebSocket 연결 성공
- [ ] WebSocket 실시간 메시지 수신 (5+ messages)
- [ ] WebSocket 완료 메시지 수신
- [ ] Ping/Pong 응답

## 🚀 다음 단계 (Phase 6)

Phase 5 완료 후:

1. **프로덕션 데이터베이스 통합** (PostgreSQL/Redis)
2. **Docker 컨테이너화**
3. **클라우드 배포** (GCP/AWS)
4. **모니터링 및 로깅** (Prometheus, Grafana)
5. **부하 테스트** (Locust)
6. **CI/CD 파이프라인** (GitHub Actions)

---

## 📞 지원

문제 발생 시:
1. 서버 로그 확인 (터미널 출력)
2. `.env` 파일 확인
3. `requirements.txt` 재설치
4. GitHub Issues 보고
