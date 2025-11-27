# 병렬 에이전트 실행 규칙

## 필수: 병렬 실행 전 충돌 검사

**여러 에이전트를 병렬로 실행하기 전에 반드시 `/parallel-check` 커맨드를 실행하세요.**

```bash
/parallel-check frontend-agent: Issue #20, backend-agent: Issue #19, infra-agent: Issue #18
```

---

## 충돌 검사 절차

### Step 1: 파일 범위 분석
각 에이전트가 수정할 파일 목록을 나열합니다.

```
작업 A: [에이전트명]
├── 수정: path/to/file1.ts
├── 수정: path/to/file2.py
└── 생성: path/to/new_file.tsx

작업 B: [에이전트명]
├── 수정: path/to/file3.ts
└── 수정: path/to/file4.py
```

### Step 2: 충돌 매트릭스 생성

| 파일 | 작업 A | 작업 B | 작업 C | 충돌 |
|------|--------|--------|--------|------|
| config.py | W | R | - | - |
| schema.ts | W | W | - | ⚠️ |
| README.md | - | W | W | ⚠️ |

- **W** = Write (수정/생성)
- **R** = Read (읽기만)
- **⚠️** = 충돌 (동일 파일 다중 Write)

### Step 3: 실행 계획 결정

**충돌 없음 → 병렬 실행 가능**
```
[병렬 실행]
├── 작업 A (에이전트 X)
├── 작업 B (에이전트 Y)
└── 작업 C (에이전트 Z)
```

**충돌 있음 → 순차 실행 필요**
```
[순차 실행]
Phase 1: 작업 A (기반 작업)
Phase 2: 작업 B, C (병렬 가능)
Phase 3: 작업 D (통합)
```

### Step 4: 사용자 승인 요청

분석 결과를 표로 요약하고 사용자에게 실행 승인을 요청합니다.

---

## 에이전트별 파일 범위 (권장)

| 에이전트 | 전용 디렉토리 | 공유 가능 (읽기) |
|---------|-------------|-----------------|
| `frontend-developer` | `pokervod-frontend/**` | `pokervod-api/app/schemas/**` |
| `backend-architect` | `pokervod-api/**` | `tasks/prds/**` |
| `deployment-engineer` | `pokervod-mvp/**`, `pokervod-poc/**` | `docker-compose*.yml` |
| `general-purpose` (docs) | `tasks/**`, `**/README.md` | 모든 파일 |

---

## 충돌 시 처리 방안

### 1. 동일 파일 수정 충돌
→ **순차 실행으로 전환**

### 2. 의존성 충돌 (B가 A의 결과물 필요)
→ **Phase 분리**: 기반 작업 → 의존 작업

### 3. 공유 설정 파일 (docker-compose.yml, package.json 등)
→ **단일 에이전트만 수정**, 나머지는 읽기만

### 4. CLAUDE.md 등 공통 문서
→ **마지막 Phase에서 단일 에이전트가 통합 업데이트**

---

## 출력 형식 예시

```
## 병렬 작업 충돌 검사 결과

### 작업 목록
1. [작업명] - [에이전트] - [파일 수]개 파일
2. ...

### 충돌 분석
- 충돌 파일: N개
- 충돌 상세: [파일명] (작업A ↔ 작업B)

### 실행 계획
[병렬/순차] 실행 권장

Phase 1: 작업 A, B (병렬)
Phase 2: 작업 C (순차)

### 승인 요청
위 계획대로 진행하시겠습니까? (Y/N)
```

---

## 실제 충돌 사례 (2024-11-27)

### 문제 발생
- 4개 에이전트 (frontend, backend, infra, docs) 병렬 실행
- docs 에이전트가 `CLAUDE.md` 수정 시도
- 메인 대화에서도 `CLAUDE.md` 수정 시도
- **결과**: "File has been unexpectedly modified" 오류 발생

### 해결 방법
- 공통 파일은 **마지막 단계에서 단일 주체가 수정**
- 또는 **별도 파일로 분리** (예: `.claude/PARALLEL_AGENT_RULES.md`)

---

## 커맨드 사용법

```bash
# 병렬 작업 전 충돌 검사
/parallel-check <작업 목록>

# 예시
/parallel-check frontend: pokervod-frontend 개발, backend: pokervod-api 개발, infra: docker-compose 설정
```
