# GitHub Actions 설정 가이드

워크플로우 v2.0 활성화를 위한 GitHub 설정을 안내합니다.
**PR-Agent는 Groq 무료 티어 (Llama 3.3 70B)를 사용합니다.**

## 입력
설정 옵션: $ARGUMENTS

---

## Step 1: Groq API 키 발급 (무료)

### 1.1 Groq 계정 생성 및 API 키 발급

1. **https://console.groq.com** 접속
2. **Sign Up** (Google/GitHub 계정으로 간편 가입)
3. **API Keys** 메뉴 클릭
4. **Create API Key** 클릭
5. 이름 입력 (예: "pr-agent") → **Submit**
6. 생성된 키 복사: `gsk_...`

### 1.2 무료 티어 정보

| 항목 | 내용 |
|------|------|
| 모델 | Llama 3.3 70B Versatile |
| 속도 | ⚡ 초고속 (LPU 기술) |
| 비용 | **완전 무료** |
| Rate Limit | 분당 요청 제한 있음 (개인 프로젝트 충분) |

---

## Step 2: GitHub Secrets 설정

### 방법 A: GitHub CLI (권장)

```bash
# 1. GitHub CLI 로그인 확인
gh auth status

# 2. Groq API 키 설정 (대화형)
gh secret set GROQ_API_KEY
# → 프롬프트에서 gsk_... 키 입력

# 3. 설정 확인
gh secret list
```

### 방법 B: 웹 UI

1. **GitHub 저장소 접속**: https://github.com/{owner}/{repo}
2. **Settings 탭 클릭** (상단 메뉴)
3. **왼쪽 사이드바**: Security → Secrets and variables → Actions
4. **"New repository secret" 클릭**
5. **Secret 입력**:
   - Name: `GROQ_API_KEY`
   - Value: `gsk_...` (Groq API 키)
6. **"Add secret" 클릭**

### 필요한 Secrets 목록

| Secret 이름 | 용도 | 필수 여부 | 비용 |
|------------|------|----------|------|
| `GROQ_API_KEY` | PR-Agent AI 리뷰 | ✅ 필수 | **무료** |
| `GCP_SERVICE_ACCOUNT` | Firestore 접근 | ⚠️ 배포 시 | 유료 |
| `GEMINI_API_KEY` | Gemini API | ⚠️ 테스트 시 | 무료 티어 |

---

## Step 2: GitHub Actions 권한 설정

### 방법 A: GitHub CLI

```bash
# Actions 활성화 확인
gh api repos/{owner}/{repo}/actions/permissions

# 워크플로우 권한 설정 (필요시)
gh api repos/{owner}/{repo}/actions/permissions -X PUT -f enabled=true -f allowed_actions=all
```

### 방법 B: 웹 UI

1. **Settings → Actions → General**
2. **Actions permissions** 섹션:
   - ✅ "Allow all actions and reusable workflows" 선택
3. **Workflow permissions** 섹션:
   - ✅ "Read and write permissions" 선택
   - ✅ "Allow GitHub Actions to create and approve pull requests" 체크
4. **Save 클릭**

---

## Step 3: 설정 검증

```bash
# 1. Workflow 파일 확인
ls -la .github/workflows/

# 2. 로컬에서 workflow 문법 검사
gh workflow list

# 3. 수동으로 workflow 실행 테스트
gh workflow run parallel-quality-gates.yml

# 4. 실행 상태 확인
gh run list --workflow=parallel-quality-gates.yml
```

---

## Step 4: PR-Agent 추가 설정 (선택)

### Option A: Qodo Merge App 설치 (가장 쉬움)

1. https://github.com/apps/qodo-merge 접속
2. "Install" 클릭
3. 저장소 선택 후 설치 완료

### Option B: Self-hosted (현재 설정)

`.pr_agent.toml` 파일로 설정됨 (이미 생성 완료)

---

## 자동 실행 명령어

설정 완료 후 다음 명령어 실행:

```bash
# GitHub Secrets 상태 확인
gh secret list

# Actions 상태 확인
gh workflow list

# 수동 테스트 실행
gh workflow run parallel-quality-gates.yml --field area=all
```

---

## 문제 해결

### "Resource not accessible by integration" 에러

```bash
# Workflow permissions 확인
gh api repos/{owner}/{repo}/actions/permissions
```

→ Settings → Actions → Workflow permissions → "Read and write" 선택

### PR-Agent 응답 없음

1. `OPENAI_API_KEY` Secret 확인
2. `.pr_agent.toml` 파일 존재 확인
3. Workflow 로그 확인: `gh run view --log`

---

## 출력

설정 완료 시 다음을 보고합니다:
- [ ] Secrets 설정 상태
- [ ] Actions 권한 상태
- [ ] Workflow 활성화 상태
- [ ] 테스트 실행 결과
