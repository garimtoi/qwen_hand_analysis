# 워크플로우 v2.0 실행

GitHub Actions Matrix + PR-Agent + LangGraph 상태 관리 + Group Chat 패턴을 활용한 병렬 에이전트 워크플로우를 실행합니다.

## 입력
작업 옵션: $ARGUMENTS

---

## 워크플로우 v2.0 실행

### Step 1: 사전 검증

다음을 확인하세요:

```bash
# 1. Git 상태 확인 (clean 상태 필수)
git status

# 2. GitHub Actions 워크플로우 파일 확인
ls .github/workflows/

# 3. PR-Agent 설정 확인
cat .pr_agent.toml
```

### Step 2: 워크플로우 상태 초기화

상태 파일 생성: `.claude/workflow_state.json`

```json
{
  "workflow_id": "v2-{timestamp}",
  "version": "2.0",
  "started_at": "{현재시간}",
  "status": "running",
  "pipelines": {
    "frontend": {
      "branch": "feature/frontend-{작업명}",
      "current_step": "implement",
      "steps_completed": [],
      "retry_count": 0,
      "issues": [],
      "agent": "frontend-developer"
    },
    "backend": {
      "branch": "feature/backend-{작업명}",
      "current_step": "implement",
      "steps_completed": [],
      "retry_count": 0,
      "issues": [],
      "agent": "backend-architect"
    },
    "infra": {
      "branch": "feature/infra-{작업명}",
      "current_step": "implement",
      "steps_completed": [],
      "retry_count": 0,
      "issues": [],
      "agent": "deployment-engineer"
    }
  },
  "checkpoints": [],
  "global_issues": []
}
```

### Step 3: 브랜치 생성 (병렬)

각 영역별 브랜치를 생성합니다:

```bash
# main 최신화
git checkout main && git pull origin main

# 3개 브랜치 생성
git checkout -b feature/frontend-{작업명} main
git checkout main
git checkout -b feature/backend-{작업명} main
git checkout main
git checkout -b feature/infra-{작업명} main
git checkout main
```

### Step 4: 3개 파이프라인 병렬 실행

**Task 도구로 3개 에이전트 병렬 실행:**

각 에이전트에게 다음 지시 포함:

```
## v2.0 워크플로우 규칙

### 브랜치
- 브랜치명: {해당 브랜치}
- main 직접 작업 금지
- 작업 완료 후 git push origin {브랜치}

### 커밋 규칙
- Conventional Commits 형식
- 이슈 번호 포함: feat: ... [#XX]

### 테스트
- 프론트엔드: npx playwright test
- 백엔드: pytest backend/tests/ -v
- 인프라: docker-compose config --quiet

### 완료 보고
작업 완료 시 다음 형식으로 보고:
{
  "status": "complete",
  "branch": "{브랜치명}",
  "commits": ["hash1", "hash2"],
  "files_changed": ["file1.ts", "file2.py"],
  "tests_passed": true/false
}

### 보호된 파일 (수정 금지)
- CLAUDE.md, .claude/**, pyproject.toml, .env*
```

### Step 5: 테스트 및 리뷰 (각 파이프라인)

각 파이프라인 완료 후:

1. **테스트 에이전트 실행**
   - 프론트엔드: `playwright-engineer`
   - 백엔드: `test-automator`
   - 인프라: `deployment-engineer` (dry-run)

2. **코드 리뷰** (테스트 통과 시)
   - `code-reviewer` 에이전트
   - Critical 0, High 0 필수

3. **실패 시 Group Chat** (3건+ 또는 재시도 2회+)
   - debugger + security-auditor + 구현 에이전트 협의
   - 합의된 수정안 실행

### Step 6: PR 생성

모든 파이프라인 통과 시:

```bash
# 각 브랜치에서 PR 생성
gh pr create --base main --head feature/frontend-{작업명} \
  --title "feat: Frontend - {작업 설명}" \
  --body "## Summary\n- ...\n\n## Test Results\n- Playwright: ✅\n- Code Review: ✅"

gh pr create --base main --head feature/backend-{작업명} ...
gh pr create --base main --head feature/infra-{작업명} ...
```

### Step 7: GitHub Actions 자동 실행

PR 생성 시 자동으로:
1. `parallel-quality-gates.yml` → Matrix 병렬 테스트
2. `pr-agent.yml` → AI 코드 리뷰

### Step 8: 머지 및 완료

```bash
# 모든 PR 상태 확인
gh pr list --state open

# 충돌 없으면 머지 (순차)
gh pr merge {frontend-PR} --squash
gh pr merge {backend-PR} --squash
gh pr merge {infra-PR} --squash
```

---

## 사용 예시

```
# 전체 MVP 구현
/workflow-v2 mvp

# 특정 이슈 구현
/workflow-v2 #20 #21 #22

# 특정 영역만
/workflow-v2 frontend-only
/workflow-v2 backend-only
```

---

## 출력 형식

```
## 워크플로우 v2.0 실행 결과

### 파이프라인 상태
| 영역 | 브랜치 | 테스트 | 리뷰 | PR |
|------|--------|--------|------|-----|
| Frontend | feature/frontend-mvp | ✅ | ✅ | #XX |
| Backend | feature/backend-mvp | ✅ | ✅ | #XX |
| Infra | feature/infra-mvp | ✅ | ✅ | #XX |

### GitHub Actions 결과
- parallel-quality-gates: ✅ 통과
- pr-agent: ✅ AI 리뷰 완료

### 다음 단계
- [ ] PR 머지 승인
- [ ] 문서 업데이트 (메인에서)
```

---

## v2.0 기능 요약

| 기능 | 설명 |
|------|------|
| **GitHub Actions Matrix** | 3개 영역 클라우드 병렬 테스트 |
| **PR-Agent** | AI 자동 코드 리뷰 |
| **상태 관리** | workflow_state.json 체크포인트 |
| **Group Chat** | 복잡 실패 시 다중 에이전트 협의 |
| **엄격 게이트** | Critical 0, High 0 필수 |
