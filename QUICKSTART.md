# 빠른 시작 가이드

포커 영상 분석 API를 5분 안에 실행해보세요!

## 📦 1단계: 설치 (1분)

```bash
# 의존성 설치
pip install -r requirements.txt
```

필수 패키지:
- `fastapi` - 웹 API 프레임워크
- `uvicorn` - ASGI 서버
- `google-generativeai` - Gemini API
- `aiohttp` - 비동기 HTTP 클라이언트
- `websockets` - WebSocket 지원

## 🔑 2단계: API 키 설정 (1분)

`.env` 파일 생성:

```bash
echo GEMINI_API_KEY=your_actual_api_key_here > .env
```

**API 키 발급**: https://makersuite.google.com/app/apikey

## 🚀 3단계: 서버 시작 (10초)

```bash
python scripts/start_api_server.py
```

서버가 시작되면:
```
============================================================
Starting Poker Video Analysis API Server
============================================================

📡 Server URL: http://localhost:8000
📚 API Docs: http://localhost:8000/docs
🔌 WebSocket: ws://localhost:8000/ws/progress/{job_id}

Press Ctrl+C to stop
============================================================
```

## 🧪 4단계: API 테스트 (2분)

### Option A: Swagger UI (추천, 가장 쉬움)

1. 브라우저에서 http://localhost:8000/docs 열기
2. `GET /health` 펼치기
3. **"Try it out"** 클릭
4. **"Execute"** 클릭
5. Response 확인:
```json
{
  "status": "healthy",
  "gemini_api": "configured"
}
```

### Option B: 명령줄 (curl)

```bash
curl http://localhost:8000/health
```

## 🎬 5단계: 영상 분석 실행

### 방법 1: 로컬 파일 경로 (Swagger UI)

1. http://localhost:8000/docs에서 `POST /api/analyze` 펼치기
2. **"Try it out"** 클릭
3. Request body 입력:
```json
{
  "video_path": "C:\\path\\to\\your\\poker_video.mp4",
  "tournament_id": "TEST_TOURNAMENT",
  "day": 1,
  "table_no": 1,
  "use_refinement": false
}
```
4. **"Execute"** 클릭
5. Response에서 `job_id` 복사

### 방법 2: 파일 업로드 (Swagger UI)

1. http://localhost:8000/docs에서 `POST /api/upload` 펼치기
2. **"Try it out"** 클릭
3. **"Choose File"** 버튼으로 영상 파일 선택
4. 메타데이터 입력:
   - `tournament_id`: TEST
   - `day`: 1
   - `table_no`: 1
   - `use_refinement`: false
5. **"Execute"** 클릭
6. Response에서 `job_id` 복사

## 📊 6단계: 진행 상황 확인

### WebSocket 연결 (Chrome DevTools)

1. 브라우저에서 F12 눌러 개발자 도구 열기
2. Console 탭으로 이동
3. 다음 코드 붙여넣기 (job_id 수정):

```javascript
const jobId = "job_abc123";  // 위에서 복사한 job_id 입력
const ws = new WebSocket(`ws://localhost:8000/ws/progress/${jobId}`);

ws.onopen = () => console.log("✅ WebSocket connected");

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log(`📊 Progress: ${data.progress.toFixed(1)}%`);
  console.log(`📝 Message: ${data.message}`);

  if (data.hands_detected) {
    console.log(`🃏 Hands detected: ${data.hands_detected}`);
  }

  if (data.type === "completed") {
    console.log("🎉 Analysis completed!");
    ws.close();
  } else if (data.type === "error") {
    console.error("❌ Error:", data.error);
    ws.close();
  }
};

ws.onerror = (error) => console.error("❌ WebSocket error:", error);
```

4. 실시간 진행 상황 확인!

## 🎯 7단계: 결과 조회

### 작업 상태 조회 (Swagger UI)

1. `GET /api/jobs/{job_id}` 펼치기
2. **"Try it out"** 클릭
3. `job_id` 입력 (위에서 복사)
4. **"Execute"** 클릭
5. 현재 상태 확인:

```json
{
  "job_id": "job_abc123",
  "status": "completed",
  "video_id": "video_xyz789",
  "progress": 100.0,
  "current_step": "Completed",
  "hands_detected": 4,
  "error": null,
  "started_at": "2025-01-18T10:30:00Z",
  "completed_at": "2025-01-18T10:32:15Z"
}
```

### 분석 결과 조회 (Swagger UI)

1. `GET /api/hands/{video_id}` 펼치기
2. **"Try it out"** 클릭
3. `video_id` 입력 (위 응답의 `video_id` 사용)
4. **"Execute"** 클릭
5. 파싱된 핸드 데이터 확인:

```json
{
  "video_id": "video_xyz789",
  "hands": [
    {
      "hand_number": 1,
      "start_sec": 20.5,
      "end_sec": 125.0,
      "board_cards": ["Ah", "Kd", "Qc", "Js", "10h"],
      "players": [
        {
          "name": "Player 1",
          "position": "BTN",
          "hole_cards": ["As", "Ks"],
          "stack_bb": 150.0
        }
      ],
      "pot_size_bb": 45.5,
      "winner": "Player 1",
      "confidence": 0.98
    }
  ],
  "total_hands": 4,
  "file_path": "output/video_xyz789/hands.jsonl"
}
```

## 📁 JSONL 파일 확인

분석 결과는 `output/{video_id}/hands.jsonl`에 저장됩니다:

```bash
# 파일 내용 확인
cat output/video_xyz789/hands.jsonl
```

각 줄은 하나의 핸드를 JSON 형식으로 저장:
```json
{"hand_number":1,"start_sec":20.5,"end_sec":125.0,"board_cards":["Ah","Kd","Qc","Js","10h"],"players":[{"name":"Player 1","position":"BTN","hole_cards":["As","Ks"],"stack_bb":150.0}],"pot_size_bb":45.5,"winner":"Player 1","confidence":0.98}
{"hand_number":2,"start_sec":125.5,"end_sec":230.0,...}
```

## 🧰 추가 도구

### 자동 테스트 실행

전체 API 테스트 실행:
```bash
# 서버가 실행 중이어야 함!
python scripts/test_phase5_api.py
```

### Import 테스트

모든 모듈이 정상적으로 로드되는지 확인:
```bash
python scripts/test_imports.py
```

## 🐛 문제 해결

### "ModuleNotFoundError" 에러
```bash
# 프로젝트 루트에서 실행했는지 확인
cd D:\AI\claude01\qwen_hand_analysis

# 의존성 재설치
pip install -r requirements.txt
```

### "Connection refused" 에러
```bash
# 서버가 실행 중인지 확인
# 다른 터미널에서:
python scripts/start_api_server.py
```

### "GEMINI_API_KEY not set" 경고
```bash
# .env 파일 확인
cat .env

# 없으면 생성
echo GEMINI_API_KEY=your_api_key_here > .env
```

### "Video file not found" 에러
- 영상 파일 경로가 올바른지 확인
- Windows 경로는 백슬래시 두 개 사용: `C:\\path\\to\\video.mp4`
- 또는 슬래시 사용: `C:/path/to/video.mp4`

## 📚 더 알아보기

- **API 전체 문서**: http://localhost:8000/docs
- **Phase 5 테스트 가이드**: `docs/PHASE5_TESTING.md`
- **Phase 5 완료 요약**: `docs/PHASE5_SUMMARY.md`
- **영상 업로드 최적화**: `docs/video_upload_optimization.md`

## 🎉 완료!

이제 포커 영상 분석 API를 사용할 준비가 되었습니다!

다음 단계:
1. 실제 토너먼트 영상으로 테스트
2. 프롬프트 최적화 (V2 vs V3)
3. Iterative Refinement 활성화 (`use_refinement: true`)
4. 결과 데이터 분석 및 검증
5. Phase 6: 프로덕션 배포 준비

**질문이나 문제가 있으면 알려주세요!**
