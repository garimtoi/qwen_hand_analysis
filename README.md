# Poker Hand Analyzer

**Gemini 2.0 Flash를 사용한 포커 영상 자동 분석 시스템**

**버전**: 0.5.5 | **상태**: Backend 완료, MAM 팀 핸드오프 준비 완료 ✅ | **최종 업데이트**: 2025-01-19

---

## 🎯 프로젝트 역할 정의

**이 프로젝트의 핵심 역할**:
- **우리 팀**: Gemini AI 영상 분석 → JSONL 3파일 (hands, hand_players, actions) + metadata.json 제공
- **MAM 팀**: JSONL → Firestore 스키마 설계 + Vertex AI Vector Search 구축

**핸드오프 문서**:
- [`DB_SCHEMA_HANDOFF.md`](./DB_SCHEMA_HANDOFF.md) - MAM 팀 전달용 DB 스키마 아키텍처 (1,100+ 줄) ⭐
- [`HANDOFF_COMPLETE.md`](./HANDOFF_COMPLETE.md) - 핸드오프 완료 요약

**우리의 초점**:
- ✅ JSONL 데이터 품질 향상
- ✅ Gemini 프롬프트 최적화
- ✅ metadata.json 자동 생성 (블라인드 구조 포함)
- ✅ 데이터 품질 검증 시스템

**MAM 팀의 작업**:
- Firestore 스키마 설계 (JSONL 기반)
- BB → Chips 변환 (metadata.json의 blind_structure 사용)
- Vertex AI 임베딩 생성
- Vector Search 인덱싱

---

## 🚀 빠른 시작 (5분)

### 1단계: 영상 분석
```bash
python scripts/analyze_monitored.py \
  "gs://wsop-archive-raw/your-video.mp4" \
  --tournament-id wsop_2025 \
  --day 1 \
  --table 1
```

### 2단계: 결과 확인
```bash
# JSONL 파일 생성됨
ls output/wsop_2025_day1_table1/
  ├── hands.jsonl         # 핸드 데이터
  ├── hand_players.jsonl  # 플레이어 데이터
  └── actions.jsonl       # 액션 데이터
```

### 3단계: GCS 업로드 + Firestore 인덱스 (선택)
```bash
# 로컬 Firestore만 (검색용)
python scripts/convert_to_firestore.py output/wsop_2025_day1_table1

# 또는 GCS + Firestore (뒤 프로젝트와 연결)
python scripts/upload_to_gcs.py output/wsop_2025_day1_table1 \
  --tournament-id wsop_2025 --day 1 --table 1 \
  --gcs-video-uri "gs://wsop-archive-raw/your-video.mp4"
```

**완료!** 🎉

---

## 📖 전체 문서 (작업별 빠른 링크)

### 🎯 핵심 작업

| 작업 | 문서 | 소요 시간 |
|------|------|----------|
| **처음 시작하기** | 👉 [`QUICKSTART.md`](./QUICKSTART.md) | 5분 |
| **데이터베이스 구축** | 👉 [`DATABASE-SETUP.md`](./DATABASE-SETUP.md) | 10분 |
| **모니터링 설정** | 👉 [`MONITORING-SETUP.md`](./MONITORING-SETUP.md) | 15분 |
| **데이터 파이프라인** | 👉 [`PIPELINE-SETUP.md`](./PIPELINE-SETUP.md) | 20분 |

### 📚 상세 가이드

#### 1. 설정 (Setup)
- **GCP 할당량 증가**: [`docs/GCP_QUOTA_INCREASE_GUIDE.md`](./docs/GCP_QUOTA_INCREASE_GUIDE.md) - API 한도 늘리기
- **환경 변수 설정**: `.env.example` 참조

#### 2. 데이터베이스 (Database)
- **Firestore 완전 가이드**: [`docs/FIRESTORE_DATABASE_GUIDE.md`](./docs/FIRESTORE_DATABASE_GUIDE.md) - 600+ 줄
- **데이터베이스 솔루션 요약**: [`docs/DATABASE_SOLUTION_SUMMARY.md`](./docs/DATABASE_SOLUTION_SUMMARY.md) - 빠른 참조
- **네이밍 규칙**: [`docs/NAMING_CONVENTIONS.md`](./docs/NAMING_CONVENTIONS.md) - Hand ID 구조
- **데이터 파이프라인**: [`docs/DATA_PIPELINE_GUIDE.md`](./docs/DATA_PIPELINE_GUIDE.md) - GCS + Firestore 연결 ⭐

#### 3. 모니터링 (Monitoring)
- **시스템 설계**: [`docs/MONITORING_SYSTEM_DESIGN.md`](./docs/MONITORING_SYSTEM_DESIGN.md) - 아키텍처
- **사용 가이드**: [`docs/MONITORING_USAGE_GUIDE.md`](./docs/MONITORING_USAGE_GUIDE.md) - 실제 사용법
- **테스트 결과**: [`docs/MONITORING_TEST_RESULTS.md`](./docs/MONITORING_TEST_RESULTS.md) - 검증 완료

#### 4. 참고 자료 (References)
- **PRD (요구사항 정의서)**: [`tasks/prds/0001-prd-poker-video-analyzer.md`](./tasks/prds/0001-prd-poker-video-analyzer.md)
- **Task List**: [`tasks/0001-tasks-poker-video-analyzer.md`](./tasks/0001-tasks-poker-video-analyzer.md)

---

## 🛠️ 주요 스크립트

### 분석 스크립트
```bash
# 모니터링 포함 분석 (권장)
python scripts/analyze_monitored.py "gs://video.mp4" --tournament-id wsop --day 1 --table 1

# 기본 분석 (빠름)
python scripts/analyze_gcs_direct.py "gs://video.mp4" --tournament-id wsop --day 1 --table 1
```

### 데이터베이스 스크립트
```bash
# Firestore 변환 (미리보기)
python scripts/convert_to_firestore.py output/wsop_2025_day1_table1 --dry-run

# Firestore 업로드
python scripts/convert_to_firestore.py output/wsop_2025_day1_table1

# 검색 예시 (30+ 샘플)
python scripts/firestore_query_examples.py
```

### API 서버
```bash
# FastAPI 서버 실행
python scripts/start_api_server.py

# 또는
cd backend && uvicorn api.main:app --reload
```

---

## 📁 프로젝트 구조

```
qwen_hand_analysis/
├── README.md                    # 👈 지금 여기
├── QUICKSTART.md                # 5분 빠른 시작
├── DATABASE-SETUP.md            # 데이터베이스 설정
├── MONITORING-SETUP.md          # 모니터링 설정
│
├── scripts/                     # 실행 스크립트
│   ├── analyze_monitored.py    # 모니터링 포함 분석 ⭐
│   ├── convert_to_firestore.py # Firestore 변환 ⭐
│   ├── firestore_query_examples.py # 검색 예시
│   └── ...
│
├── backend/                     # 백엔드 코드
│   ├── api/                     # FastAPI 엔드포인트
│   ├── models/                  # 데이터 모델
│   ├── parsers/                 # JSONL 변환
│   ├── monitoring/              # 모니터링 시스템
│   └── prompts/                 # Gemini 프롬프트
│
├── docs/                        # 상세 문서
│   ├── FIRESTORE_DATABASE_GUIDE.md
│   ├── MONITORING_USAGE_GUIDE.md
│   ├── GCP_QUOTA_INCREASE_GUIDE.md
│   └── ...
│
├── output/                      # 분석 결과 (JSONL)
├── progress/                    # 진행 상황 (JSON)
└── tasks/                       # PRD & Task Lists
```

---

## 🎯 사용 시나리오

### 시나리오 1: 첫 사용
1. [`QUICKSTART.md`](./QUICKSTART.md) 읽기 (5분)
2. 샘플 영상으로 테스트
3. 결과 확인

### 시나리오 2: 대량 영상 처리
1. [`docs/GCP_QUOTA_INCREASE_GUIDE.md`](./docs/GCP_QUOTA_INCREASE_GUIDE.md) - 할당량 증가
2. [`MONITORING-SETUP.md`](./MONITORING-SETUP.md) - 모니터링 설정
3. 배치 스크립트 실행

### 시나리오 3: 데이터베이스 구축
1. [`DATABASE-SETUP.md`](./DATABASE-SETUP.md) - Firestore 설정 (10분)
2. JSONL → Firestore 변환
3. [`docs/FIRESTORE_DATABASE_GUIDE.md`](./docs/FIRESTORE_DATABASE_GUIDE.md) - 검색 방법

### 시나리오 4: 검색 & 분석
1. [`scripts/firestore_query_examples.py`](./scripts/firestore_query_examples.py) - 30+ 검색 예시
2. Python 또는 Firestore 콘솔에서 쿼리
3. BigQuery 통합 (향후)

### 시나리오 5: 뒤 프로젝트와 연결 ⭐
1. [`docs/DATA_PIPELINE_GUIDE.md`](./docs/DATA_PIPELINE_GUIDE.md) - GCS + Firestore 아키텍처
2. `scripts/upload_to_gcs.py` - JSONL을 GCS에 체계적으로 업로드
3. `scripts/downstream_data_consumer.py` - 뒤 프로젝트가 데이터 소비하는 방법

---

## ⚡ 주요 기능

### ✅ 완료된 기능
- **영상 분석**: Gemini 2.0 Flash로 자동 핸드 인식
- **JSONL 변환**: 3개 파일 (hands, players, actions)
- **모니터링**: 실시간 진행 상황 추적 + Hook 시스템
- **Firestore 통합**: NoSQL 데이터베이스로 변환
- **검색 쿼리**: 30+ 검색 예시 제공

### 🚧 개발 예정
- **Vector Search**: 시맨틱 검색 (자연어)
- **BigQuery 통합**: 대규모 분석
- **Web Dashboard**: 실시간 UI
- **API 서버**: RESTful API

---

## 💰 비용

### API 비용 (Gemini 2.0 Flash)
- **5분 영상**: ~$0.0015
- **1시간 영상**: ~$0.02
- **무료 할당량**: 60 req/min (테스트용 충분)

### 데이터베이스 비용 (Firestore)
- **10K 핸드**: $0.10/월 (거의 무료)
- **100K 핸드**: $1/월
- **1M 핸드**: $10/월

**총 비용**: 매우 저렴! (월 $10 이내로 충분)

---

## 🔧 트러블슈팅

### 문제 1: 429 에러 (할당량 초과)
**해결**: [`docs/GCP_QUOTA_INCREASE_GUIDE.md`](./docs/GCP_QUOTA_INCREASE_GUIDE.md) 참조

### 문제 2: Windows 인코딩 오류
**해결**: 모두 수정 완료 (cp949 호환)

### 문제 3: JSONL 변환 실패
**해결**: dict/Hand 객체 모두 지원하도록 수정 완료

### 문제 4: Firestore 인증 오류
**해결**: [`DATABASE-SETUP.md`](./DATABASE-SETUP.md) - 서비스 계정 키 설정

---

## 📊 성능

### 분석 속도
- **1분 영상**: ~10초
- **5분 영상**: ~60초
- **1시간 영상**: ~12분

### 정확도
- **카드 인식**: 70-95% (영상 품질에 따라)
- **핸드 분리**: 85-95%
- **액션 인식**: 60-80%

---

## 🤝 기여

문제 발견 시:
1. Issue 등록
2. 재현 방법 포함
3. 로그 첨부

---

## 📞 문의

- **문서 문제**: README 업데이트 요청
- **버그 리포트**: Issue 등록
- **기능 요청**: Issue 등록

---

## 📜 라이선스

MIT License

---

**빠른 링크**:
- 🚀 [빠른 시작](./QUICKSTART.md)
- 💾 [데이터베이스 설정](./DATABASE-SETUP.md)
- 📊 [모니터링 설정](./MONITORING-SETUP.md)
- 📚 [전체 문서 목록](./docs/)

**핸드오프 문서** (MAM 팀):
- 📄 [DB 스키마 핸드오프](./DB_SCHEMA_HANDOFF.md) - DB 스키마 아키텍처 (1,100+ 줄)
- ✅ [핸드오프 완료 요약](./HANDOFF_COMPLETE.md) - 완료된 작업 및 다음 단계

**마지막 업데이트**: 2025-01-19
