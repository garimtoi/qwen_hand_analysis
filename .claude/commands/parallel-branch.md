# Git 브랜치 기반 병렬 에이전트 작업

여러 에이전트를 각각 독립된 Git 브랜치에서 작업하도록 설정합니다.

## 입력
작업 목록: $ARGUMENTS

## 실행 절차

### Step 1: 현재 상태 확인

```bash
git status
git branch -a
```

현재 브랜치가 clean 상태인지 확인합니다.

### Step 2: 에이전트별 브랜치 생성 계획

각 작업에 대해 브랜치 이름을 결정합니다:

| 작업 | 에이전트 | 브랜치명 |
|------|---------|---------|
| Issue #20 Frontend | frontend-developer | `feature/issue-20-frontend` |
| Issue #19 Backend | backend-architect | `feature/issue-19-backend` |
| Issue #18 Infra | deployment-engineer | `feature/issue-18-infra` |
| 문서 업데이트 | general-purpose | `docs/update-progress` |

### Step 3: 에이전트 프롬프트에 브랜치 지시 포함

각 에이전트를 실행할 때 다음 지시를 프롬프트에 추가합니다:

```
## Git 브랜치 작업 규칙

1. 작업 시작 전 브랜치 생성:
   git checkout -b [브랜치명]

2. 작업 중 커밋:
   - 의미 있는 단위로 커밋
   - 커밋 메시지: "type: description [#이슈번호]"

3. 작업 완료 후:
   - 모든 변경사항 커밋
   - git push origin [브랜치명]
   - 브랜치명과 작업 요약 보고

4. 절대 main 브랜치에서 직접 작업하지 마세요!
```

### Step 4: 병렬 에이전트 실행

모든 에이전트를 병렬로 실행합니다. 각 에이전트는:
- 자신의 브랜치 생성
- 브랜치에서 작업 수행
- 커밋 및 푸시
- 결과 보고

### Step 5: 머지 전략

에이전트들이 완료되면:

```bash
# 1. 각 브랜치 확인
git fetch --all
git log --oneline --graph --all

# 2. 충돌 없는 브랜치 먼저 머지
git checkout main
git merge feature/issue-20-frontend --no-ff -m "Merge: Issue #20 Frontend"

# 3. 충돌 있는 브랜치는 수동 해결
git merge feature/issue-19-backend
# 충돌 시: 파일 수정 → git add → git commit

# 4. 또는 PR 생성 후 GitHub에서 머지
gh pr create --base main --head feature/issue-20-frontend
```

### Step 6: 결과 보고

```
## 브랜치 기반 병렬 작업 결과

### 생성된 브랜치
- feature/issue-20-frontend (Frontend Agent)
- feature/issue-19-backend (Backend Agent)
- feature/issue-18-infra (Infra Agent)

### 머지 상태
| 브랜치 | 상태 | 충돌 |
|--------|------|------|
| feature/issue-20-frontend | 머지 완료 | 없음 |
| feature/issue-19-backend | PR 생성됨 | 없음 |
| feature/issue-18-infra | 충돌 발생 | docker-compose.yml |

### 다음 단계
- [ ] PR #XX 리뷰 및 머지
- [ ] 충돌 해결 후 머지
```

---

## 에이전트 프롬프트 템플릿

병렬 에이전트 실행 시 각 에이전트에게 다음을 포함하세요:

```
## Git 브랜치 규칙 (필수)

이 작업은 독립된 Git 브랜치에서 수행합니다.

1. 작업 시작:
   git checkout main
   git pull origin main
   git checkout -b [지정된 브랜치명]

2. 작업 완료:
   git add .
   git commit -m "feat: [작업 설명] [#이슈번호]"
   git push origin [브랜치명]

3. 보고 사항:
   - 브랜치명
   - 커밋 해시
   - 수정된 파일 목록
   - PR 생성 여부

브랜치명: [여기에 브랜치명 지정]
```

---

## 장점

1. **충돌 자동 감지**: Git이 머지 시 충돌을 자동으로 감지
2. **안전한 롤백**: 문제 시 브랜치 삭제로 간단히 롤백
3. **코드 리뷰**: PR을 통해 각 에이전트 작업 리뷰 가능
4. **작업 이력**: Git history로 모든 변경 추적
5. **병렬 작업 보장**: 브랜치가 분리되어 절대 충돌 안 함
