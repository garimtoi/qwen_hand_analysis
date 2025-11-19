
# 📘 **ATI 포커 영상 분석 솔루션 – PRD (최종 정제본 v1.0)**

**Purpose:**
WSOP 및 글로벌 포커 방송의 “핸드 단위 이해 가능한 메타데이터”를 자동 생성해
아카이브 / 검색 / 자동 클립 생성 / 하이라이트 제작에 활용하기 위한
**AI 기반 분석 엔진의 요구사항 문서**

---

# 0. 시스템 목적 (Mission)

포커 영상(멀티캠/MXR/클린피드/메인 믹스)을 입력으로 받아,

> **“핸드 단위 구조화된 메타데이터(Hand → Player → Action → Chip → Tags)”**
> 를 자동 생성하는 AI 분석 엔진을 만든다.

이 엔진은 WSOP 아카이브, 방송 제작, 하이라이트 자동화의 **핵심 기초데이터**가 된다.

---

# 1. 입력(Input) 정의

## 1.1 주요 입력 형태

* 방송 믹스(MXR)
* 테이블 클린피드
* 딜러캠(선택)
* 해설 오디오(선택)
* 그래픽 오버레이 수집 (HUD)
* RFID 신호(선택적)
* 토너먼트 로그(Structure / Level / Blinds)

## 1.2 입력 Metadata (필수)

* Video ID
* Tournament ID
* Day
* Table
* FPS
* Timestamp alignment 정보 (싱크를 위한 기준)

---

# 2. 출력(Output): 메타데이터 구조

ATI 분석 엔진은 아래 5개 구성요소를 출력해야 한다.

## 2.1 **Hand-Level Metadata (핸드 단위)**

핸드의 시작/끝, Pot, 보드, 태그 등 “핸드를 나타내는 핵심 정보” 정리.

**필드 리스트**

```
hand_id
tournament_id
day
table_no
video_id
start_sec
end_sec
board_cards[]
pot_size_bb
actions_count
players_involved[]
tags[]
confidence_score
```

핵심 태그 예시:

* HERO_CALL
* COOLER
* BUBBLE
* HUGE_POT
* FINAL_TABLE
* BAD_BEAT
* RIVER_CALL
* ALL_IN

---

## 2.2 **Player-Level Metadata (핸드 내 플레이어 정보)**

```
hand_id
player_id
seat_no
hole_cards (optional)
starting_stack
ending_stack
stack_change
is_winner
aliases[] (정글맨 / Jungleman / Daniel Cates)
```

---

## 2.3 **Action-Level Metadata (행동 로그)**

행동 단위의 granularity:

```
hand_id
action_index
player_id
street (PREFLOP/FLOP/TURN/RIVER)
action_type (BET/CALL/FOLD/RAISE/ALL-IN/CHECK)
amount_bb
time_offset (sec)
```

Action detection 방식:

* HUD OCR
* 칩 오디오 + 칩 무빙 인식
* 플레이어 제스처
* 해설 멘트 보조(옵션)

---

## 2.4 **Chip Tracking (스택 추적)**

핸드별 스택 변화를 구조화:

```
player_id
initial_stack_bb
final_stack_bb
delta
```

칩 스택 산출 방식:

* HUD 스택 표시 OCR
* RFID 데이터(가능 시)
* 행동 로그 기반 추정

---

## 2.5 **Video-Level 정보(프록시/구간별 특징점)**

각 영상에 대해:

```
video_id
duration_sec
fps
scene_timestamps[]
shot_change_points[]
crowd_reaction_points[]
highlight_candidates[]
```

---

# 3. 분석 파이프라인 (AI Workflow)

## 단계 1: 영상 전처리

* 오디오/비디오 싱크 정렬
* FPS 보정
* 장면 전환 감지 (SHOT DETECTION)
* HUD OCR용 Enhancement

## 단계 2: HUD / 속성 추출

* 딜러 버튼 위치 감지
* 블라인드 OCR
* 스택 OCR
* 액션 오버레이 감지 (Call / Raise / All-in 등)

## 단계 3: 핸드 경계(Hand Boundary Detection)

핸드가 시작/종료하는 구간을 탐지:

### 기준:

* 그래픽 변화
* 딜러 버튼 이동
* HUD 리셋
* 행동 패턴
* 컷 변화

핵심 성능 목표:

* **정확도 95% 이상**
* **±1초 이내의 경계 오차**

---

## 단계 4: 플레이어 행동(PLAYER ACTION) 탐지

### Input:

* HUD 정보
* 칩 소리/칩 무빙
* 손/제스처(선택)
* 해설 멘트 보조

### Output:

* “BET 20bb @ 1423.2 sec”
* “CALL 20bb @ 1424.0 sec”
* “FOLD @ 1426.4 sec”

### 성능 목표:

* **행동 분류 정확도 80% 이상**
* 타입/금액 인식 정확도 70% 이상

---

## 단계 5: 보드 카드(Board Cards) 인식

```
board_cards = ["Ah","Kd","7c","2d","2s"]
```

기준:

* HUD OCR
* RFID 데이터(가능 시)
* 그래픽 텍스트 인식
* Adaptive 학습

정확도 목표:

* **98% 이상**

---

## 단계 6: 태그 추출 (Tagging Engine)

예:

* “HERO_CALL”
* “COOLER”
* “BUBBLE_MOMENT”
* “TILT”
* “CHIP_UP”

규칙 기반 + ML 기반 혼합.

---

# 4. 시스템 요구사항

## 4.1 정확도 기준

| 항목                    | 목표   |
| --------------------- | ---- |
| Hand Boundary         | 95%+ |
| Board OCR             | 98%+ |
| HUD Stack OCR         | 90%+ |
| Action Detection      | 80%+ |
| Player Identification | 95%+ |

---

## 4.2 성능 기준

| 항목        | 목표            |
| --------- | ------------- |
| 1시간 영상 처리 | **< 20분**     |
| GPU       | 1~2 GPU 처리 기준 |
| 병렬 처리     | 테이블 단위 병렬     |

---

# 5. 데이터 출력 형식 (정식 요구)

ATI가 우리(GG PRODUCTION)에 제공해야 하는 출력물 형식.

## 5.1 파일 포맷

* JSONL (line-based JSON)
* Parquet (선택)

## 5.2 파일 단위

```
hands.jsonl
hand_players.jsonl
actions.jsonl
chips.jsonl
videos.jsonl
```

## 5.3 전체 스키마 문서 포함

각 파일마다:

```
schema/hands.json
schema/actions.json
...
```

이 스키마는 이후 PostgreSQL·Typesense로 그대로 Ingest 가능해야 한다.

---

# 6. 연동 방식

## 6.1 저장소

* GCS Bucket
  `gs://wsop-analytics/{tournament}/{day}/`
  에 drop

## 6.2 업데이트 방식

* 전체 덤프 제공 or
* 증분 업데이트 지원 (`updated_at` 기준)

## 6.3 품질 검증 데이터 포함

* Confidence Score
* 실패한 OCR/행동 항목 로그
* Manual Review Mode 지원(선택)

---

# 7. 활용 시나리오 (Downstream Use Cases)

ATI 엔진이 만든 메타데이터는 아래 시스템들이 사용한다:

### ✔ WSOP MAM / 검색 시스템

* Typesense 인덱싱
* Qwen 기반 자연어 검색
* 프록시 재생 & 서브클립

### ✔ 하이라이트 자동 추천

* “Cooler Top 10” 자동 생성
* “Hero Call Best 5” 추천
* Final Table 손맛 영상 자동 생성

### ✔ 방송 대본 보조

* 캐스터/해설 대본 자동 초안
* 플레이어 스토리라인 자동 요약

---

# 8. 향후 확장성

### ① 멀티테이블 자동 동기화

* 동일 핸드의 다른 테이블/카메라 매핑
* Multi-cam view linking

### ② 멀티모달 분석

* 텍스트 + 얼굴 인식 + 오디오 기반 Tilt/Emotion 탐지

### ③ 게임 스테이트 예측

* SPR, Equity, EV 추정
* Bluff/Value Action 추정

### ④ 실시간 분석

* 딜레이드 방송에 실시간 메타데이터 제공

---

# 9. 결론

ATI 포커 분석 엔진이 만드는 메타데이터는:

* WSOP 아카이브의 **핵심 인프라 데이터**이며
* 자연어 검색(MAM)과 하이라이트 자동화의 **기초**이며
* 상용 MAM 솔루션을 뛰어넘는 **도메인 특화한 가치의 원천**

이 PRD는 **GG PRODUCTION ↔ ATI(NSUS)** 간
정확한 요구정의서이자 협업 기준점 역할을 한다.

