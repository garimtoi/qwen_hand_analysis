# Firestore → PostgreSQL 마이그레이션 가이드

**버전**: 1.0.0
**작성일**: 2025-11-27
**대상**: Firestore PHH v3.0 → PostgreSQL hands 테이블

---

## 목차

1. [개요](#개요)
2. [사전 요구사항](#사전-요구사항)
3. [마이그레이션 단계](#마이그레이션-단계)
4. [검증 절차](#검증-절차)
5. [롤백 절차](#롤백-절차)
6. [트러블슈팅](#트러블슈팅)
7. [데이터 매핑 상세](#데이터-매핑-상세)

---

## 개요

### 목적
기존 Firestore의 PHH v3.0 핸드 데이터를 PostgreSQL hands 테이블로 마이그레이션하여:
- 복잡한 SQL 쿼리 지원 (JOIN, 집계, 전문 검색)
- 인덱스 기반 빠른 검색 성능
- OTT 플랫폼과의 통합

### 아키텍처

```
┌──────────────────┐       ┌──────────────────┐
│   Firestore      │       │   PostgreSQL     │
│  (hands_phh)     │ ───▶  │    (hands)       │
│                  │       │                  │
│  PHH v3.0        │       │  검색 최적화      │
│  표준 포맷       │       │  + PHH JSONB     │
└──────────────────┘       └──────────────────┘
```

### 데이터 보존 정책
- **Firestore**: 마이그레이션 후에도 유지 (원본 데이터)
- **PostgreSQL**: 새로 생성 (검색 및 OTT용)
- **중복 저장**: 양쪽 모두 유지하여 안전성 확보

---

## 사전 요구사항

### 1. 환경변수 설정

`.env` 파일에 다음 변수 설정:

```bash
# Firestore
GCP_PROJECT_ID=your-gcp-project
GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account.json

# PostgreSQL
DATABASE_URL=postgresql+asyncpg://pokervod:password@localhost:5432/pokervod
```

### 2. PostgreSQL 테이블 생성

Alembic 마이그레이션 실행:

```bash
cd pokervod-api
alembic upgrade head
```

또는 수동 테이블 생성:

```sql
-- PRD-0004-OTT-integrated-design.md 참조
CREATE TABLE hands (
    id VARCHAR(200) PRIMARY KEY,
    video_id VARCHAR(200) REFERENCES videos(id) ON DELETE CASCADE,
    hand_number INT NOT NULL,
    start_sec FLOAT NOT NULL,
    end_sec FLOAT NOT NULL,
    winner VARCHAR(100),
    pot_size_bb FLOAT,
    is_all_in BOOLEAN DEFAULT FALSE,
    is_showdown BOOLEAN DEFAULT FALSE,
    is_highlight BOOLEAN DEFAULT FALSE,
    highlight_score FLOAT DEFAULT 0.0,
    hand_type VARCHAR(50),
    players_involved TEXT[],
    action_summary VARCHAR(200),
    board_cards VARCHAR(20),
    phh_data JSONB,
    created_at TIMESTAMP DEFAULT NOW()
);

-- 인덱스 생성
CREATE INDEX idx_hands_video ON hands(video_id);
CREATE INDEX idx_hands_winner ON hands(winner);
CREATE INDEX idx_hands_players ON hands USING GIN(players_involved);
CREATE INDEX idx_hands_highlight ON hands(highlight_score DESC);
CREATE INDEX idx_hands_pot ON hands(pot_size_bb DESC);
```

### 3. Python 패키지 설치

```bash
pip install google-cloud-firestore sqlalchemy asyncpg python-dotenv
```

### 4. 디스크 공간 확인

Firestore 핸드 개수에 따라 필요한 디스크 공간:
- 1,000 hands ≈ 10 MB
- 10,000 hands ≈ 100 MB
- 100,000 hands ≈ 1 GB

```bash
# PostgreSQL 디스크 공간 확인
df -h /var/lib/postgresql
```

---

## 마이그레이션 단계

### Step 1: 마이그레이션 미리보기 (Dry Run)

실제 데이터 쓰기 없이 변환 결과 확인:

```bash
python scripts/migrate_firestore_to_postgres.py --dry-run
```

**출력 예시:**
```
================================================================================
Firestore → PostgreSQL 마이그레이션 시작
Mode: DRY RUN (미리보기)
Video ID filter: ALL
Batch size: 100
================================================================================
[INFO] Fetching hands from Firestore collection: hands_phh
[INFO] Fetched 523 hands from Firestore
[INFO] Total Firestore hands: 523
[INFO] Transformed 523 hands (skipped 0)
[INFO] DRY RUN mode: Skipping PostgreSQL insertion
[INFO] Sample transformed hand:
{
  "id": "h_video123_001",
  "video_id": "video123",
  "hand_number": 1,
  "start_sec": 10.5,
  "end_sec": 95.2,
  "winner": "Phil Ivey",
  "pot_size_bb": 125.5,
  "is_all_in": true,
  "is_showdown": true,
  "is_highlight": true,
  "highlight_score": 0.95,
  "hand_type": null,
  "players_involved": ["Phil Ivey", "Tom Dwan"],
  "action_summary": "Phil Ivey vs Tom Dwan",
  "board_cards": "Qc 7h 2s 4d 9c",
  "phh_data": { ... }
}
================================================================================
마이그레이션 완료
Total Firestore hands: 523
Migrated: 0
Skipped: 0
Failed: 0
Duration: 2.34s
================================================================================
```

### Step 2: 샘플 마이그레이션 (테스트)

소량의 데이터로 실제 마이그레이션 테스트:

```bash
# 처음 10개만 마이그레이션
python scripts/migrate_firestore_to_postgres.py --execute --limit 10
```

### Step 3: 특정 video_id 마이그레이션

특정 영상의 핸드만 먼저 마이그레이션:

```bash
python scripts/migrate_firestore_to_postgres.py --execute --video-id VIDEO_ID
```

### Step 4: 전체 마이그레이션 실행

모든 핸드 마이그레이션:

```bash
python scripts/migrate_firestore_to_postgres.py --execute
```

**권장 옵션:**
```bash
# 배치 크기 조정 (대용량 데이터)
python scripts/migrate_firestore_to_postgres.py --execute --batch-size 50

# 로그 파일 확인
tail -f migration.log
```

### Step 5: 백그라운드 실행 (대용량)

핸드 개수가 10,000개 이상인 경우:

```bash
# nohup으로 백그라운드 실행
nohup python scripts/migrate_firestore_to_postgres.py --execute > migration_output.log 2>&1 &

# 프로세스 확인
ps aux | grep migrate_firestore

# 진행 상황 모니터링
tail -f migration.log
```

---

## 검증 절차

### Step 1: 기본 검증 (샘플 100개)

```bash
python scripts/verify_migration.py
```

**출력 예시:**
```
================================================================================
마이그레이션 검증 시작
Mode: SAMPLE (size=100)
Video ID filter: ALL
================================================================================
[INFO] Counting hands in Firestore collection: hands_phh
[INFO] Firestore hands count: 523
[INFO] Counting hands in PostgreSQL
[INFO] PostgreSQL hands count: 523
[INFO] Count match: True
[INFO] Selected 100 hands for validation
[INFO] Sample validation complete: 100 passed, 0 failed
================================================================================
검증 결과 요약
Record count match: True
Sample validation: 100/100 passed
Critical issues: 0
Warning issues: 0
PostgreSQL-only hands: 0
Firestore-only hands: 0
================================================================================

✅ 검증 성공: 모든 검사 통과
```

### Step 2: 전체 검증

```bash
python scripts/verify_migration.py --full
```

### Step 3: 특정 video_id 검증

```bash
python scripts/verify_migration.py --video-id VIDEO_ID
```

### Step 4: 검증 이슈 분석

검증 실패 시 로그 확인:

```bash
grep "Critical Issues" verification.log
grep "Warning Issues" verification.log
```

**주요 검증 항목:**
1. **레코드 수 일치**: Firestore 개수 == PostgreSQL 개수
2. **필수 필드 존재**: id, video_id, hand_number, start_sec, end_sec
3. **데이터 무결성**: Firestore 값 == PostgreSQL 값
4. **타임코드 유효성**: start_sec < end_sec
5. **PHH 데이터 존재**: phh_data JSONB 필드

---

## 롤백 절차

마이그레이션 실패 또는 데이터 이슈 발견 시:

### Step 1: 롤백 미리보기

```bash
python scripts/rollback_migration.py --dry-run
```

### Step 2: 전체 롤백 실행

```bash
python scripts/rollback_migration.py --execute
```

**주의사항:**
- PostgreSQL 데이터만 삭제됩니다
- Firestore 데이터는 영향받지 않습니다
- 실행 시 5초 대기 후 삭제 시작
- Ctrl+C로 취소 가능

### Step 3: 특정 조건 롤백

```bash
# 특정 video_id만 롤백
python scripts/rollback_migration.py --execute --video-id VIDEO_ID

# 특정 날짜 이후 마이그레이션된 핸드만 롤백
python scripts/rollback_migration.py --execute --after 2025-11-27
```

### Step 4: 재마이그레이션

롤백 후 문제 수정하여 재마이그레이션:

```bash
# 1. 이슈 수정 (Firestore 데이터 또는 변환 로직)
# 2. 재마이그레이션 실행
python scripts/migrate_firestore_to_postgres.py --execute
```

---

## 트러블슈팅

### 문제 1: "GCP_PROJECT_ID not set" 에러

**원인**: 환경변수 미설정

**해결:**
```bash
export GCP_PROJECT_ID=your-gcp-project
export GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account.json
```

또는 `.env` 파일 확인:
```bash
cat .env | grep GCP_PROJECT_ID
```

### 문제 2: "Failed to import Hand model" 에러

**원인**: pokervod-api 모듈 경로 문제

**해결:**
```bash
# pokervod-api가 있는지 확인
ls -la pokervod-api/app/models/hand.py

# PYTHONPATH 설정
export PYTHONPATH=$PYTHONPATH:$(pwd)/pokervod-api
```

### 문제 3: "Database connection failed" 에러

**원인**: PostgreSQL 연결 실패

**해결:**
```bash
# PostgreSQL 실행 확인
docker-compose -f docker-compose.ott.yml ps

# DATABASE_URL 확인
echo $DATABASE_URL

# 수동 연결 테스트
psql postgresql://pokervod:password@localhost:5432/pokervod
```

### 문제 4: "Firestore permission denied" 에러

**원인**: Service Account 권한 부족

**해결:**
1. GCP Console → IAM
2. Service Account에 `Cloud Datastore User` 역할 추가
3. 새 서비스 계정 키 다운로드

### 문제 5: "Skipped N hands (missing id or video_id)"

**원인**: Firestore 데이터 불완전

**해결:**
```bash
# 스킵된 핸드 확인
grep "Skipping hand" migration.log

# Firestore 데이터 확인
python -c "
from google.cloud import firestore
db = firestore.Client(project='your-project')
hands = db.collection('hands_phh').stream()
for hand in hands:
    data = hand.to_dict()
    if not data.get('hand_id') or not data.get('_video_id'):
        print(f'Incomplete hand: {hand.id}')
"
```

### 문제 6: "PostgreSQL insertion failed" (대용량)

**원인**: 메모리 부족 또는 배치 크기 과다

**해결:**
```bash
# 배치 크기 줄이기
python scripts/migrate_firestore_to_postgres.py --execute --batch-size 50

# PostgreSQL 메모리 설정 확인
docker exec -it pokervod-postgres psql -U pokervod -c "SHOW shared_buffers;"
```

### 문제 7: "Validation failed: mismatch in start_sec"

**원인**: 부동소수점 정밀도 차이 (허용 오차 0.1초)

**해결:**
- 0.1초 이내 차이는 정상 (warning으로 무시 가능)
- 0.1초 초과 차이는 Firestore 데이터 확인 필요

---

## 데이터 매핑 상세

### Firestore PHH v3.0 → PostgreSQL 변환

| Firestore Field | PostgreSQL Column | 변환 로직 |
|-----------------|-------------------|-----------|
| `hand_id` | `id` | 직접 매핑 |
| `_video_id` | `video_id` | 직접 매핑 |
| `hand` | `hand_number` | 직접 매핑 |
| `_start_sec` | `start_sec` | 직접 매핑 |
| `_end_sec` | `end_sec` | 직접 매핑 |
| `_winner` | `winner` | 직접 매핑 |
| `starting_stacks[]` | `pot_size_bb` | (시작 스택 합 - 종료 스택 합) / big_blind |
| `_board_cards[]` | `board_cards` | 공백으로 join (예: "Qc 7h 2s 4d 9c") |
| `players[]` | `players_involved` | PostgreSQL ARRAY |
| `actions[]` | `phh_data` | JSONB에 전체 저장 |
| - | `is_all_in` | 휴리스틱 (finishing_stacks에 0 포함) |
| - | `is_showdown` | 휴리스틱 (board_cards 5장) |
| - | `highlight_score` | 계산 (올인 +0.3, 쇼다운 +0.2, 팟 크기) |
| - | `is_highlight` | highlight_score >= 0.7 |
| `_tags[]` | `hand_type` | 태그 기반 분류 (cooler, bluff 등) |
| `players[]` | `action_summary` | "Player1 vs Player2" 또는 "N-way pot" |
| (전체) | `phh_data` | Firestore 문서 전체를 JSONB로 저장 |

### 하이라이트 점수 계산 알고리즘

```python
def calculate_highlight_score(hand):
    score = 0.0

    # 올인 보너스
    if is_all_in:
        score += 0.3

    # 쇼다운 보너스
    if is_showdown:
        score += 0.2

    # 팟 사이즈 보너스
    if pot_bb >= 100:
        score += 0.3
    elif pot_bb >= 50:
        score += 0.2
    elif pot_bb >= 20:
        score += 0.1

    # Confidence 가중치
    score *= confidence

    return min(score, 1.0)
```

### PHH JSONB 스키마

PostgreSQL `phh_data` 컬럼에 저장되는 전체 PHH 데이터:

```json
{
  "hand_id": "h_video123_001",
  "hand": 1,
  "variant": "NT",
  "antes": [0, 0],
  "blinds_or_straddles": [50, 100],
  "starting_stacks": [10000, 15000],
  "finishing_stacks": [8500, 16500],
  "players": ["Phil Ivey", "Tom Dwan"],
  "actions": [
    "d dh p1 AsKs",
    "d dh p2 QhQd",
    "p1 cbr 300",
    "p2 cbr 900",
    "p1 cbr 2400",
    "p2 cc",
    "d db Qc7h2s",
    "p1 cbr 1500",
    "p2 ai",
    "p1 cc"
  ],
  "_video_id": "video123",
  "_start_sec": 10.5,
  "_end_sec": 95.2,
  "_board_cards": ["Qc", "7h", "2s", "4d", "9c"],
  "_winner": "Tom Dwan",
  "_win_method": "showdown",
  "_confidence": 0.95,
  "_tags": ["all_in", "showdown"]
}
```

---

## 성능 최적화 팁

### 1. 배치 크기 조정

- 소규모 (< 1,000 hands): `--batch-size 100` (기본)
- 중규모 (1,000 ~ 10,000): `--batch-size 50`
- 대규모 (> 10,000): `--batch-size 25`

### 2. 인덱스 후처리

마이그레이션 후 인덱스 재생성:

```sql
REINDEX INDEX idx_hands_video;
REINDEX INDEX idx_hands_players;
VACUUM ANALYZE hands;
```

### 3. 병렬 마이그레이션 (고급)

video_id별로 병렬 실행:

```bash
# video_id 목록 추출
psql -c "SELECT DISTINCT video_id FROM videos;" > video_ids.txt

# GNU parallel로 병렬 실행
cat video_ids.txt | parallel -j 4 \
  python scripts/migrate_firestore_to_postgres.py --execute --video-id {}
```

---

## 체크리스트

### 마이그레이션 전
- [ ] 환경변수 설정 확인 (GCP_PROJECT_ID, DATABASE_URL)
- [ ] PostgreSQL 테이블 생성 확인 (`alembic upgrade head`)
- [ ] 디스크 공간 확인 (최소 1GB 여유)
- [ ] Dry run 실행 및 샘플 데이터 확인
- [ ] 백업 계획 수립 (PostgreSQL dump)

### 마이그레이션 중
- [ ] 로그 파일 모니터링 (`tail -f migration.log`)
- [ ] 에러 발생 시 즉시 중단 및 분석
- [ ] 배치별 진행 상황 확인

### 마이그레이션 후
- [ ] 검증 스크립트 실행 (`verify_migration.py`)
- [ ] 레코드 수 일치 확인
- [ ] 샘플 데이터 무결성 검증 (100개 이상)
- [ ] PostgreSQL 인덱스 재생성 및 최적화
- [ ] OTT API 연동 테스트

### 롤백 준비
- [ ] 롤백 스크립트 테스트 (`--dry-run`)
- [ ] 롤백 조건 정의 (어떤 경우 롤백할 것인가)
- [ ] Firestore 데이터 백업 확인

---

## FAQ

### Q1: 마이그레이션 중 Firestore 데이터가 변경되면 어떻게 되나요?

**A**: 마이그레이션은 시작 시점의 스냅샷을 기준으로 합니다. 마이그레이션 중 Firestore에 추가된 데이터는 포함되지 않습니다. 재마이그레이션 필요.

### Q2: PostgreSQL에 이미 데이터가 있으면 어떻게 되나요?

**A**: `INSERT ON CONFLICT DO UPDATE`를 사용하여 Upsert 방식으로 동작합니다. 동일한 `id`가 있으면 업데이트됩니다.

### Q3: 마이그레이션 실패 시 Firestore 데이터는 안전한가요?

**A**: 네, 마이그레이션은 읽기 전용입니다. Firestore 데이터는 절대 수정되지 않습니다.

### Q4: 마이그레이션 시간은 얼마나 걸리나요?

**A**:
- 1,000 hands: ~1분
- 10,000 hands: ~10분
- 100,000 hands: ~90분

(네트워크 및 하드웨어에 따라 다름)

### Q5: 마이그레이션 후 Firestore를 계속 사용해도 되나요?

**A**: 네, 권장됩니다. Firestore는 원본 데이터로 유지하고, PostgreSQL은 검색/OTT용으로 사용하세요.

---

## 참고 문서

- [PRD-0004: OTT 통합 설계](../tasks/prds/PRD-0004-OTT-integrated-design.md)
- [Firestore Writer (PHH v3.0)](../backend/storage/firestore_writer.py)
- [PostgreSQL Hand Model](../pokervod-api/app/models/hand.py)
- [PHH Standard](https://github.com/uoftcprg/phh-std)

---

**작성자**: Claude Code
**최종 수정일**: 2025-11-27
**문의**: Issue #17
