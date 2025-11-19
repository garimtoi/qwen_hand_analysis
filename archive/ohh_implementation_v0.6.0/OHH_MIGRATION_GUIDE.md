# OHH 마이그레이션 가이드

**목적**: 기존 JSONL 포맷을 산업 표준 Open Hand History (OHH) v1.4.7로 변환
**상태**: Production Ready
**업데이트**: 2025-01-18

---

## 1. 개요

### 변경 사항

**기존 (JSONL)**:
```
output/{video_id}/
├── hands.jsonl           (플랫 스키마)
├── hand_players.jsonl    (분리됨)
└── actions.jsonl         (분리됨)
```

**신규 (OHH v1.4.7)**:
```
output/{video_id}.ohh.json   (산업 표준, 중첩 JSON)
```

### 왜 OHH인가?

- ✅ **산업 표준**: PokerStars, HoldemManager, PokerTracker 호환
- ✅ **통합 포맷**: 1개 파일에 모든 정보 (hands + players + actions)
- ✅ **MAM 팀 전달 최적화**: 산업 표준 준수로 변환 부담 최소화
- ✅ **타 도구 호환**: Poker 분석 도구들과 즉시 연동 가능
- ✅ **공식 스펙**: https://hh-specs.handhistory.org

---

## 2. 빠른 시작 (5분)

### Step 1: 기존 데이터 변환

```bash
# 1개 디렉토리 변환
python scripts/convert_to_ohh.py \
  --input output/wsop_complete_day1_table1 \
  --output output/wsop_complete_day1_table1.ohh.json
```

**출력**:
```
============================================================
  JSONL → OHH Converter v1.0
============================================================

Input:  output/wsop_complete_day1_table1
Output: output/wsop_complete_day1_table1.ohh.json

[*] Loaded 3 hands, 21 player records, 30 actions
[OK] Converted 3 hands to OHH format
[OK] Saved 3 hands to output/wsop_complete_day1_table1.ohh.json
    File size: 13.4 KB

============================================================
  Conversion Complete!
============================================================
```

### Step 2: OHH 포맷 검증

```bash
python scripts/validate_ohh.py output/wsop_complete_day1_table1.ohh.json
```

**출력**:
```
============================================================
  OHH Validation Report
============================================================

Hands Validated: 3
Errors: 0
Warnings: 0

[OK] All checks passed! OHH format is valid.
```

### Step 3: GCS 업로드 (선택 사항)

```bash
python scripts/upload_ohh_to_gcs.py \
  --input output/wsop_complete_day1_table1 \
  --tournament-id wsop_2025 \
  --day 1 \
  --table 1
```

**GCS 구조**:
```
gs://poker-analysis-data/
├── raw/wsop_2025/day1/table1/
│   ├── hands.jsonl
│   ├── hand_players.jsonl
│   ├── actions.jsonl
│   └── metadata.json
└── ohh/wsop_2025/day1/table1.ohh.json
```

---

## 3. OHH 포맷 상세

### 전체 구조

```json
[
  {
    "ohh": {
      "spec_version": "1.4.7",
      "internal_version": "qwen_hand_analysis_v0.5.5",
      "site_name": "WSOP",
      "network_name": "WSOP",
      "game_number": "wsop_complete_day1_table1_h001",
      "start_date_utc": "2025-01-18T00:00:20Z",
      "game_type": "Hold'em",
      "table_name": "wsop_complete_day1_table1",
      "table_size": 9,
      "game_format": "Tournament",

      "bet_limit": {
        "limit_type": "NL",
        "small_blind": 50,
        "big_blind": 100,
        "min_buy_in": 5000,
        "max_buy_in": 10000
      },

      "currency": "chips",
      "dealer_seat": 3,

      "players": [
        {
          "id": "player_green",
          "seat": 3,
          "name": "GREEN",
          "starting_stack": 2340,
          "is_sitting_out": false
        }
      ],

      "rounds": [
        {
          "street": "preflop",
          "cards": [],
          "actions": [
            {
              "action_number": 1,
              "player_id": "player_green",
              "action": "raise",
              "amount": 350,
              "is_allin": false
            }
          ]
        },
        {
          "street": "flop",
          "cards": ["As", "Kd", "7c"],
          "actions": [...]
        }
      ],

      "pots": [
        {
          "number": 1,
          "amount": 540,
          "rake": 0,
          "player_wins": [
            {
              "player_id": "player_green",
              "win_amount": 540
            }
          ]
        }
      ]
    }
  }
]
```

### 핵심 변경사항

| 항목 | JSONL (기존) | OHH (신규) |
|------|-------------|-----------|
| **파일 수** | 3개 분리 | 1개 통합 |
| **스키마** | 플랫 | 중첩 |
| **금액 단위** | BB | Chips (BB × 100) |
| **Board 카드** | 플랫 배열 | street별 분리 (flop/turn/river) |
| **Player ID** | 이름 그대로 | Normalized (player_green) |
| **Actions** | 별도 파일 | rounds 내 포함 |

---

## 4. 변환 로직 상세

### 4.1. 금액 변환 (BB → Chips)

```python
# 기존 JSONL (BB 단위)
{
  "pot_size_bb": 5.4,
  "amount_bb": 3.5
}

# OHH (Chips 단위)
{
  "amount": 540,      # 5.4 BB × 100 = 540 chips
  "amount": 350       # 3.5 BB × 100 = 350 chips
}
```

**변환 규칙**: `chips = BB × 100` (BB 100을 기본 블라인드로 가정)

### 4.2. Board 카드 분리

```python
# 기존 JSONL (플랫)
{
  "board_cards": ["As", "Kd", "7c", "5s", "Qh"],
  "flop_timestamp": 309.0,
  "turn_timestamp": 329.0,
  "river_timestamp": 374.0
}

# OHH (street별 분리)
{
  "rounds": [
    {"street": "flop", "cards": ["As", "Kd", "7c"]},
    {"street": "turn", "cards": ["5s"]},
    {"street": "river", "cards": ["Qh"]}
  ]
}
```

### 4.3. Player ID Normalization

```python
# 기존 JSONL
{
  "player_name": "Phil Hellmuth"
}

# OHH
{
  "player_id": "player_phil_hellmuth",
  "name": "Phil Hellmuth"
}
```

**변환 로직**:
1. 소문자 변환: `Phil Hellmuth` → `phil hellmuth`
2. 공백을 언더스코어로: `phil hellmuth` → `phil_hellmuth`
3. prefix 추가: `player_phil_hellmuth`

### 4.4. Actions 통합

```python
# 기존 JSONL (actions.jsonl)
{
  "hand_id": "h001",
  "player_name": "Green",
  "street": "PREFLOP",
  "action_type": "RAISE",
  "amount_bb": 3.5
}

# OHH (rounds[].actions[])
{
  "rounds": [
    {
      "street": "preflop",
      "actions": [
        {
          "action_number": 1,
          "player_id": "player_green",
          "action": "raise",
          "amount": 350,
          "is_allin": false
        }
      ]
    }
  ]
}
```

---

## 5. 일괄 변환 스크립트

### 모든 output 디렉토리 변환

```bash
#!/bin/bash
# scripts/convert_all_to_ohh.sh

for dir in output/*/; do
  # 디렉토리인지 확인
  if [ ! -d "$dir" ]; then
    continue
  fi

  # hands.jsonl이 있는지 확인
  if [ ! -f "$dir/hands.jsonl" ]; then
    continue
  fi

  # 변환
  dirname=$(basename "$dir")
  echo "Converting $dirname..."

  python scripts/convert_to_ohh.py \
    --input "$dir" \
    --output "output/${dirname}.ohh.json"

  # 검증
  python scripts/validate_ohh.py "output/${dirname}.ohh.json"

  echo "---"
done

echo "All conversions complete!"
```

**실행**:
```bash
chmod +x scripts/convert_all_to_ohh.sh
./scripts/convert_all_to_ohh.sh
```

---

## 6. 문제 해결

### Q1: "File not found" 에러

```bash
[ERROR] Directory not found: output/wsop_complete_day1_table1
```

**해결**: 올바른 경로 확인
```bash
ls -la output/
python scripts/convert_to_ohh.py --input output/wsop_complete_day1_table1
```

### Q2: "Missing 'hands.jsonl'" 경고

```bash
[WARNING] File not found: hands.jsonl, returning empty list
```

**해결**: JSONL 파일이 있는지 확인
```bash
ls -la output/wsop_complete_day1_table1/
# 확인: hands.jsonl, hand_players.jsonl, actions.jsonl 존재 여부
```

### Q3: 변환 후 빈 배열

```bash
[OK] Converted 0 hands to OHH format
```

**해결**: hands.jsonl이 비어있거나 형식이 잘못됨
```bash
# hands.jsonl 확인
cat output/wsop_complete_day1_table1/hands.jsonl

# JSONL 형식 검증 (각 라인이 valid JSON인지)
python -c "import json; [json.loads(line) for line in open('output/wsop_complete_day1_table1/hands.jsonl')]"
```

### Q4: Validation 경고/에러

```bash
[!] Hand 1: Unusual action 'all-in'
```

**이것은 경고**: OHH 표준은 'all-in'을 'raise'로 표현하지만, 우리는 `is_allin: true`로 구분

**무시 가능**: Errors가 0이면 OK

---

## 7. MAM 팀 전달 체크리스트

### 전달 전 확인

- [ ] **OHH 변환 완료**: 모든 JSONL → OHH JSON 변환
- [ ] **검증 통과**: `validate_ohh.py` 실행, Errors = 0
- [ ] **GCS 업로드**: Raw JSONL + OHH JSON 모두 업로드
- [ ] **메타데이터 생성**: metadata.json 포함
- [ ] **문서 첨부**: 이 가이드 + DATABASE_SCHEMA.md + SOLUTION_ANALYSIS.md

### 전달 패키지

```
전달 내용:
1. GCS 경로
   - Raw: gs://poker-analysis-data/raw/wsop_2025/
   - OHH: gs://poker-analysis-data/ohh/wsop_2025/

2. 문서
   - OHH_MIGRATION_GUIDE.md (이 파일)
   - DATABASE_SCHEMA.md (JSONL 스키마 상세)
   - SOLUTION_ANALYSIS.md (산업 표준 조사 결과)

3. 스크립트
   - scripts/convert_to_ohh.py (변환 도구)
   - scripts/validate_ohh.py (검증 도구)
   - scripts/upload_ohh_to_gcs.py (업로드 도구)

4. 샘플 데이터
   - output/wsop_complete_day1_table1.ohh.json (3 hands)
   - output/wsop_archive_day1_table1.ohh.json (3 hands)
```

### 전달 메시지 템플릿

```
Subject: [데이터 전달] Poker Hand Analysis - OHH v1.4.7 Format

안녕하세요,

Poker 영상 분석 데이터를 산업 표준 Open Hand History (OHH) v1.4.7 포맷으로 변환하여 전달드립니다.

**데이터 위치**:
- Raw JSONL: gs://poker-analysis-data/raw/wsop_2025/
- OHH JSON: gs://poker-analysis-data/ohh/wsop_2025/

**OHH 스펙**:
- 버전: v1.4.7 (산업 표준)
- 공식 문서: https://hh-specs.handhistory.org
- PokerStars, HoldemManager, PokerTracker 호환

**문서**:
- OHH_MIGRATION_GUIDE.md: OHH 포맷 및 변환 가이드
- DATABASE_SCHEMA.md: 기존 JSONL 스키마 상세
- SOLUTION_ANALYSIS.md: 산업 표준 조사 및 권장 사항

**변환 도구**:
모든 스크립트는 scripts/ 디렉토리에 포함:
- convert_to_ohh.py: JSONL → OHH 변환
- validate_ohh.py: OHH 포맷 검증
- upload_ohh_to_gcs.py: GCS 업로드

**다음 단계**:
MAM PRD에 따라 OHH → Firestore 변환을 진행하시면 됩니다.
필요 시 변환 로직 지원 가능합니다.

감사합니다.
```

---

## 8. 다음 단계 (MAM 팀)

### OHH → MAM Firestore 변환 (Option)

만약 MAM 팀이 추가 지원이 필요하면:

**제공 가능**:
1. `scripts/convert_to_mam.py` - OHH → MAM PRD 스키마 변환
2. `scripts/generate_semantics.py` - AI 요약 + Embedding 생성
3. `scripts/index_to_vertex_ai.py` - Vertex AI Vector Search 인덱싱

**비용**: ~$10/month (Vertex AI embeddings + queries)
**기간**: 3-5일 추가 개발

**현재는 Option A (OHH 전달)로 진행**하며, 필요 시 Option B (완전 자동화) 추가 가능합니다.

---

## 9. 참고 자료

### OHH 공식 문서
- **Specification**: https://hh-specs.handhistory.org
- **GitHub**: https://github.com/homanp/ohh
- **PokerNow Converter**: https://github.com/DrkYoda/PokerNow-OpenHandHistory-Converter--Python-

### 관련 표준
- **PHH (학술용)**: https://github.com/uoftcprg/phh-std
- **PokerKit**: https://github.com/uoftcprg/pokerkit

### 내부 문서
- `docs/DATABASE_SCHEMA.md` - JSONL 스키마 상세
- `docs/SOLUTION_ANALYSIS.md` - 산업 표준 조사
- `docs/WEB_SERVICE_ROADMAP.md` - 웹 서비스 구축 로드맵

---

**Status**: ✅ Production Ready
**Version**: 1.0.0
**Last Updated**: 2025-01-18
