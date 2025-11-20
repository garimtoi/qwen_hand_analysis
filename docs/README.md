# 포커 핸드 분석기 (Poker Hand Analyzer)

**Gemini 2.5 Flash를 사용한 AI 기반 포커 영상 분석**

**버전**: 0.6.0 (Phase 6 - Firestore 직접 저장)
**상태**: GCS → Firestore 파이프라인 완료 ✅ | PRD-0002 진행 중 🔄
**최종 업데이트**: 2025-01-20

---

## 🌐 GGProduction 영상 처리 생태계

**인과 관계 (Dependency Chain):**

```
[0. qwen_hand_analysis] 🎯  포커 영상 AI 분석 (현재 프로젝트)
   - Gemini 2.5 Flash 영상 분석
   - JSONL 3파일 생성 (hands, hand_players, actions)
   - Firestore 직접 저장
   - GCS 영상 관리 (PRD-0002)
        ↓ 데이터 제공

[1. archive-mam] ⭐            검색 & 아카이빙 (핵심 다운스트림)
   - Vertex AI Vector Search (768차원 임베딩)
   - BigQuery 분석
   - Qwen3-8B LLM (Ollama)
   - Next.js 16 + React 19 프론트엔드

[2. man_subclip]               영상 편집 플랫폼
   - HLS Proxy 렌더링
   - 타임코드 미리보기
   - 원본 품질 서브클립 추출
```

### 프로젝트 위치
- `D:\AI\claude01\qwen_hand_analysis` - 현재 (영상 분석)
- `D:\AI\claude01\man_subclip` - 개발 중 (70%)
- `D:\AI\claude01\archive-mam` - Phase 2 완료 (검색 UI)

---

## 🎯 이 프로젝트의 역할

**우리 팀**: Gemini AI 영상 분석 → JSONL 3파일 + metadata.json 제공

Google의 Gemini 2.5 Flash를 사용하여 토너먼트 포커 영상에서 핸드 히스토리를 자동으로 추출합니다.

**입력**: 포커 토너먼트 영상 (MP4, AVI, MOV 등)
**출력**: Firestore 데이터베이스에 구조화된 핸드 데이터

```
Video.mp4 → Gemini 2.5 Flash → Firestore
                ↓
        hands/{hand_id}
          ├── players/{player_id}
          └── actions/{action_id}

        ↓ JSONL 3파일

    man_subclip & archive-mam
    (다운스트림 프로젝트에서 사용)
```

### 제공 데이터

```
output/{video_id}/
├── hands.jsonl           # 핸드 기본 정보
├── hand_players.jsonl    # 플레이어별 정보
├── actions.jsonl         # 액션 타임라인
└── metadata.json         # 블라인드 구조, 토너먼트 정보
```

**다운스트림 프로젝트** (인과 관계 순서):
1. → **archive-mam** ⭐: JSONL → Vertex AI 임베딩 → Vector Search (핵심)
2. → **man_subclip**: 메타데이터 → HLS Proxy → 서브클립 추출

---

## ⚡ 빠른 시작 (5분)

### 사전 준비

```bash
# 1. Python 의존성 설치
pip install -r requirements.txt

# 2. API 키 설정
cp .env.example .env
# .env 파일을 편집하여 GEMINI_API_KEY 추가

# 3. GCP 인증 정보 설정
# GCP Console에서 서비스 계정 키 JSON 다운로드
# credentials.json으로 저장
```

### 첫 분석 실행

```bash
# GCS 영상 분석
python scripts/analyze_gcs_to_firestore.py \
  gs://wsop-archive-raw/your-video.mp4 \
  --tournament-id wsop_2025 \
  --day 1 \
  --table 1 \
  --small-blind 50 \
  --big-blind 100
```

**결과 저장 위치**:
- Firestore: `videos/{video_id}`, `hands/{hand_id}`
- 선택사항: `output/{video_id}/hands.jsonl` (로컬 백업)

---

## 🚀 기능

### ✅ 완료 (Phase 1-6)

- **영상 분석**: Gemini 2.5 Flash 네이티브 영상 이해
- **카드 인식**: 홀카드, 보드카드 (플랍/턴/리버)
- **액션 인식**: FOLD, CHECK, CALL, BET, RAISE, ALL-IN
- **Firestore 저장**: 하위 컬렉션을 포함한 계층적 스키마
- **GCS 통합**: Cloud Storage에서 직접 영상 접근
- **파일 캐싱**: 48시간 TTL (재업로드 제거, 95% 시간 단축)
- **컨텍스트 캐싱**: 75% API 비용 절감
- **REST API**: WebSocket 진행 상황 스트리밍이 포함된 FastAPI 서버
- **실시간 업데이트**: WebSocket 기반 진행 상황 추적

### 🔄 진행 중 (PRD-0002)

- **자동 스캔**: 30분 간격으로 새 영상 스캔
- **배치 분석**: 다중 선택 + 대량 처리 UI
- **재시도 핸들러**: 지수 백오프를 통한 자동 재시도 (3회)
- **상태 관리**: pending → processing → completed/failed

### ⏸️ 계획 중 (Phase 7+)

- **벡터 검색**: Vertex AI 임베딩을 사용한 시맨틱 검색
- **BigQuery**: 분석을 위한 자동 동기화
- **프론트엔드 대시보드**: Next.js + React UI
- **형평성 계산**: 몬테카를로 시뮬레이션

---

## 📁 프로젝트 구조

```
qwen_hand_analysis/
├── README.md                    # 👈 현재 파일
├── DOCS.md                      # 완전한 기술 가이드
├── CLAUDE.md                    # Claude Code 개발 가이드
│
├── backend/                     # FastAPI 백엔드
│   ├── api/
│   │   ├── main.py              # 서버 진입점
│   │   ├── routes/              # API 엔드포인트
│   │   │   ├── analyze.py       # 분석 엔드포인트
│   │   │   ├── videos.py        # 영상 관리
│   │   │   └── queue.py         # PRD-0002: 큐 관리 (계획)
│   │   └── services/            # 비즈니스 로직
│   │       ├── gemini_service.py
│   │       ├── file_cache_service.py
│   │       └── analysis_queue.py  # PRD-0002 (계획)
│   ├── models/                  # 데이터 모델 (Pydantic)
│   ├── parsers/                 # JSONL 변환기
│   ├── storage/                 # Firestore 통합
│   └── prompts/                 # Gemini 프롬프트 (V1/V2/V3)
│
├── scripts/                     # 유틸리티 스크립트
│   ├── analyze_gcs_to_firestore.py  # 메인 분석 스크립트 ⭐
│   ├── start_api_server.py          # 서버 실행기
│   ├── check_firestore_setup.py     # 환경 검사기
│   └── firestore_query_examples.py  # 30+ 쿼리 예제
│
├── tasks/                       # PRD 및 작업 목록
│   ├── prds/
│   │   ├── 0001-prd-poker-video-analyzer.md
│   │   └── 0002-prd-gcs-video-management.md  # PRD-0002
│   ├── 0001-tasks-poker-video-analyzer.md
│   └── 0002-tasks-gcs-video-management.md
│
├── output/                      # 로컬 JSONL 백업 (선택사항)
├── uploads/                     # 로컬 영상 업로드
└── archive/                     # 이전 구현
```

---

## 🛠️ 사용법

### 옵션 1: GCS 영상 분석 (권장)

```bash
python scripts/analyze_gcs_to_firestore.py \
  gs://wsop-archive-raw/tournaments/wsop_2025/day1/table1.mp4 \
  --tournament-id wsop_2025 \
  --day 1 \
  --table 1 \
  --small-blind 50 \
  --big-blind 100 \
  --save-local  # 선택사항: 로컬 JSONL도 저장
```

**기능**:
- ✅ 로컬 다운로드 불필요 (직접 GCS 접근)
- ✅ 파일 URI 캐싱 (48시간 TTL)
- ✅ 컨텍스트 캐싱 (75% 비용 절감)
- ✅ Firestore 직접 저장

### 옵션 2: API 서버 실행

```bash
# 서버 시작
python scripts/start_api_server.py

# 서버 실행 위치: http://localhost:7000
# API 문서: http://localhost:7000/docs
```

**API 테스트**:
```bash
# 헬스 체크
curl http://localhost:7000/health

# GCS 영상 목록
curl http://localhost:7000/api/videos/gcs

# 분석 트리거
curl -X POST http://localhost:7000/api/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "video_path": "gs://wsop-archive-raw/video.mp4",
    "tournament_id": "wsop_2025",
    "day": 1,
    "table_no": 1
  }'
```

### 옵션 3: Docker

```bash
# 빌드 및 실행
docker-compose up -d

# 로그 확인
docker-compose logs -f api
```

---

## 📊 Firestore 스키마

### videos/{video_id}

```typescript
{
  video_id: "wsop_2025_day1_table1",
  gcs_uri: "gs://wsop-archive-raw/...",
  tournament_info: {
    tournament_id: "wsop_2025",
    day: 1,
    table_no: 1
  },
  blind_structure: {
    small_blind: 50,
    big_blind: 100
  },
  metadata: {
    total_hands: 45,
    analyzed_at: Timestamp
  },
  status: "completed"
}
```

### hands/{hand_id}

```typescript
{
  hand_id: "wsop_2025_day1_table1_hand_001",
  video_id: "wsop_2025_day1_table1",
  hand_number: 1,
  board_cards: {
    flop: ["Ah", "Kd", "Qc"],
    turn: "Js",
    river: "Td"
  },
  pot_bb: 25.5,        // 빅블라인드 단위
  pot_chips: 2550,     // pot_bb × big_blind
  winner: "Player 1",
  summary: "Player 1이 로얄 플러시로 승리..."
}
```

**하위 컬렉션**:
- `hands/{hand_id}/players/{player_id}` - 플레이어 데이터
- `hands/{hand_id}/actions/{action_id}` - 액션 시퀀스

**전체 스키마는 [DOCS.md](./DOCS.md#firestore-database)를 참조하세요.**

---

## 🔍 쿼리 예제

```python
from google.cloud import firestore

db = firestore.Client()

# 영상의 모든 핸드 가져오기
hands = db.collection('hands') \
  .where('video_id', '==', 'wsop_2025_day1_table1') \
  .order_by('hand_number') \
  .stream()

# 큰 팟 찾기 (>20 BB)
big_pots = db.collection('hands') \
  .where('pot_bb', '>', 20) \
  .order_by('pot_bb', direction=firestore.Query.DESCENDING) \
  .limit(10) \
  .stream()

# 완료된 영상 가져오기
videos = db.collection('videos') \
  .where('status', '==', 'completed') \
  .stream()
```

**30개 이상의 예제는 `scripts/firestore_query_examples.py`를 참조하세요.**

---

## 💰 비용

### Gemini API (영상당)

| 시간 | 토큰 | 비용 (최초) | 비용 (캐시) |
|------|------|------------|-------------|
| 1분  | 15,480 | $0.0015    | $0.0004     |
| 5분  | 77,400 | $0.0077    | $0.0019     |
| 1시간 | 928,800 | $0.0929   | $0.0232     |

**컨텍스트 캐싱으로 75% 저렴** ✅

### Firestore

| 저장된 핸드 | 저장 용량 | 읽기 | 월 비용 |
|-----------|---------|------|--------|
| 10,000    | 50 MB   | 1M   | ~$0.10 |
| 100,000   | 500 MB  | 10M  | ~$1.00 |
| 1,000,000 | 5 GB    | 100M | ~$10.00|

**대부분의 사용 사례에서 매우 저렴** ✅

---

## 📖 문서

- **README.md** (현재 파일) - 프로젝트 개요 + 빠른 시작
- **[DOCS.md](./DOCS.md)** - 완전한 기술 문서
- **[CLAUDE.md](../CLAUDE.md)** - Claude Code 개발 가이드

**상세 주제** (DOCS.md 참조):
- 아키텍처
- Firestore 스키마
- GCS 통합
- API 참조
- 모니터링 시스템
- Docker 배포
- 테스트
- 트러블슈팅

---

## 🧪 테스트

```bash
# 모든 테스트 실행
pytest tests/ -v

# 커버리지 포함
pytest tests/ -v --cov=backend --cov-report=term-missing

# Firestore 설정 테스트
python scripts/check_firestore_setup.py

# GCS → Firestore 파이프라인 테스트
python scripts/test_firestore_from_jsonl.py output/wsop_2025_day1_table1
```

---

## 🐛 문제 해결

### 자주 발생하는 문제

**1. Gemini API 429 에러 (할당량 초과)**
```bash
# https://aistudio.google.com/app/apikey에서 할당량 확인
# 무료 티어: 60 req/min, 1500 req/day
# 필요시 유료 티어로 업그레이드
```

**2. Firestore 인증 오류**
```bash
# 인증 정보 확인
ls -lah credentials.json

# 환경 변수 확인
echo $GOOGLE_APPLICATION_CREDENTIALS

# 연결 테스트
python scripts/check_firestore_setup.py
```

**3. 포트 7000 이미 사용 중**
```bash
# 프로세스 찾기
netstat -ano | findstr ":7000"

# 프로세스 종료
taskkill /F /PID <PID>

# 또는 다른 포트 사용
python scripts/start_api_server.py --port 7001
```

**더 많은 정보는 [DOCS.md#troubleshooting](./DOCS.md#troubleshooting)를 참조하세요.**

---

## 🚧 현재 개발 중 (PRD-0002)

**GCS 영상 관리 시스템** (3주 일정)

**1주차** (진행 중):
- ✅ Feature 브랜치 생성
- ✅ CLAUDE.md 업데이트
- 🔄 백엔드 서비스 (AnalysisQueue, RetryHandler)

**2주차** (계획):
- 프론트엔드 배치 분석 UI
- 다중 선택 영상 테이블
- 대시보드 통계

**3주차** (계획):
- 자동 스캔 스크립트 (30분 간격)
- 통합 테스트
- 문서화

**자세한 내용은 `tasks/prds/0002-prd-gcs-video-management.md`를 참조하세요.**

---

## 🤝 기여

이 프로젝트는 내부 프로젝트입니다. 이슈나 기능 요청:

1. GitHub에 이슈 생성
2. 재현 단계 포함
3. 관련 로그 첨부

---

## 📜 라이선스

MIT License

---

## 📞 빠른 링크

### 사용자 문서
- 📚 **[기술 문서](./DOCS.md)** - 완전한 가이드 (품질 보정, 데이터 플로우 포함)
- 🌐 **[API 문서](http://localhost:7000/docs)** - 대화형 API 참조 (서버 실행 시)

### 개발 문서
- 🛠️ **[개발 가이드](../CLAUDE.md)** - Claude Code용
- 📋 **[PRD-0001](../tasks/prds/0001-prd-poker-video-analyzer.md)** - 원본 요구사항
- 📋 **[PRD-0002](../tasks/prds/0002-prd-gcs-video-management.md)** - GCS 관리 (현재)

**최종 업데이트**: 2025-01-20
