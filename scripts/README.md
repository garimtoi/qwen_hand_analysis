# Scripts

이 디렉토리에는 프로젝트 개발 및 테스트를 위한 스크립트가 포함되어 있습니다.

## 🧪 test_gemini_poker.py

Gemini 2.5 Flash API의 포커 영상 분석 능력을 테스트하는 스크립트입니다.

### 사용 방법

```bash
# 1. 환경 설정
pip install google-generativeai python-dotenv

# 2. API 키 설정 (.env 파일에 저장되어 있어야 함)
# GEMINI_API_KEY=your_api_key_here

# 3. 테스트 실행
python scripts/test_gemini_poker.py path/to/poker_video.mp4
```

### 예제 출력

```
🎬 Poker Video Analysis Test
============================================================
Video: poker_game_01.mp4
Size: 125.34 MB
============================================================

📤 Uploading video to Gemini...
✅ Upload complete (3.45s)
   File URI: https://generativelanguage.googleapis.com/...

🔍 Analyzing video with Gemini 2.5 Flash...
✅ Analysis complete (7.23s)

============================================================
📊 ANALYSIS RESULTS
============================================================
**Flop (00:15)**: ♠A, ♥K, ♦Q
**Turn (00:32)**: ♣J
**River (00:48)**: ♠10
**Player Holes**: ♥A, ♥Q (visible at 01:05)
**Confidence**: High
============================================================

💰 Cost Estimate:
   Tokens: ~77,400
   Cost: ~$0.0077

⏱️  Performance:
   Upload: 3.45s
   Analysis: 7.23s
   Total: 10.68s

🧹 Cleaning up...
✅ Uploaded file deleted from Gemini servers
```

### 기능

- ✅ 비디오 파일 업로드 (MP4, AVI, MOV)
- ✅ Gemini API를 통한 영상 분석
- ✅ 카드 인식 및 타임스탬프 추출
- ✅ 비용 및 성능 측정
- ✅ 업로드 파일 자동 삭제

### 프롬프트 엔지니어링

이 스크립트는 포커 특화 프롬프트를 사용합니다:
- 모든 카드 (커뮤니티 + 홀) 인식
- 플롭/턴/리버 타임스탬프 추출
- 신뢰도 평가
- 구조화된 응답 형식

### 주의사항

- API 키가 `.env` 파일에 저장되어 있어야 합니다
- 인터넷 연결이 필요합니다
- 무료 tier는 일일 요청 제한이 있을 수 있습니다
- 업로드된 영상은 Google 서버로 전송됩니다
