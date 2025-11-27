# PR 머지 및 문서 통합

병렬 에이전트 작업 완료 후 PR 리뷰, 머지, 문서 업데이트를 통합 처리합니다.

## 입력
PR 목록 또는 브랜치 목록: $ARGUMENTS

## 실행 절차

### Step 1: PR 상태 확인

```bash
# 모든 PR 목록 확인
gh pr list --state open

# 각 PR 상세 정보
gh pr view <PR번호> --json title,state,mergeable,reviews
```

각 PR의 상태를 테이블로 정리:

| PR # | 제목 | 상태 | 머지 가능 | 리뷰 |
|------|------|------|----------|------|
| #XX | ... | open | yes/no | approved/pending |

### Step 2: 코드 리뷰 실행

각 PR에 대해 `code-reviewer` 에이전트로 리뷰:

```
## 리뷰 항목
- [ ] 코드 품질 (가독성, 중복, 복잡도)
- [ ] 보안 취약점 (OWASP Top 10)
- [ ] 아키텍처 일관성
- [ ] 테스트 커버리지
```

리뷰 결과:
| PR # | 품질 | 보안 | 아키텍처 | 결과 |
|------|------|------|---------|------|
| #XX | ✅ | ✅ | ⚠️ | 조건부 승인 |

### Step 3: 충돌 확인 및 해결

```bash
# 충돌 확인
git fetch origin
git checkout main
git merge --no-commit --no-ff origin/feature/xxx

# 충돌 시
git merge --abort
# 수동 해결 필요 알림
```

충돌 상태:
| 브랜치 | main과 충돌 | 충돌 파일 |
|--------|------------|----------|
| feature/frontend | 없음 | - |
| feature/backend | 있음 | config.py |

### Step 4: 머지 실행

**사용자 승인 후 실행:**

```bash
# 충돌 없는 PR 먼저 머지
gh pr merge <PR번호> --merge --delete-branch

# 또는 squash 머지
gh pr merge <PR번호> --squash --delete-branch
```

머지 순서 (의존성 고려):
1. infra (기반)
2. backend (infra 의존)
3. frontend (backend API 의존)
4. docs (마지막)

### Step 5: CLAUDE.md 및 문서 업데이트

**메인 대화에서만 실행** (서브 에이전트 금지):

```markdown
## 업데이트 항목

### CLAUDE.md
- [ ] 새 기능 설명 추가
- [ ] 새 명령어 추가
- [ ] 아키텍처 변경 반영

### tasks/prds/PRD-XXXX.md
- [ ] 완료된 이슈 체크 표시
- [ ] 진행 상황 업데이트

### 기타 문서
- [ ] README.md 업데이트 (필요시)
- [ ] CHANGELOG.md 추가
```

### Step 6: 최종 확인

```bash
# 머지 후 상태 확인
git log --oneline -10
gh pr list --state merged --limit 5

# 브랜치 정리 확인
git branch -a
```

---

## 출력 형식

```
## PR 머지 및 문서 통합 결과

### 머지 완료
| PR # | 브랜치 | 머지 방식 | 커밋 |
|------|--------|----------|------|
| #XX | feature/frontend | squash | abc123 |
| #XX | feature/backend | merge | def456 |

### 문서 업데이트
- [x] CLAUDE.md - 새 기능 X 추가
- [x] PRD-0003-MVP.md - Issue #20, #21 완료 표시
- [ ] CHANGELOG.md - 미작성 (필요시 요청)

### 다음 단계
- [ ] 배포 준비
- [ ] 테스트 실행
```

---

## 안전 규칙

1. **머지 전 항상 사용자 승인 요청**
2. **CLAUDE.md는 메인 대화에서만 수정**
3. **강제 푸시(--force) 절대 금지**
4. **main 브랜치 직접 커밋 금지**

---

## 사용 예시

```bash
# PR 번호로 실행
/pr-merge #101 #102 #103

# 브랜치 이름으로 실행
/pr-merge feature/frontend feature/backend

# 전체 열린 PR 처리
/pr-merge --all-open
```
