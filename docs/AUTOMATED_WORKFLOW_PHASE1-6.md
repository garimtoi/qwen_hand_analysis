# 자동화 워크플로우: Phase 1-6 완전 자동 실행

**작성일**: 2025-11-19
**버전**: 1.0
**목적**: Firestore 통합부터 프로덕션 배포까지 완전 자동화

---

## 워크플로우 아키텍처

```
┌─────────────────────────────────────────────────────────────┐
│                   Orchestrator (Main Loop)                  │
│  - Phase 진행 관리                                           │
│  - 에이전트 선택 및 실행                                      │
│  - 검증 및 에러 핸들링                                        │
│  - 진행 상황 로깅                                            │
└─────────────────────────────────────────────────────────────┘
                            │
        ┌───────────────────┼───────────────────┐
        │                   │                   │
    ┌───▼───┐         ┌────▼────┐        ┌────▼────┐
    │ Phase │         │  Agent  │        │Validator│
    │Manager│         │ Executor│        │ Engine  │
    └───┬───┘         └────┬────┘        └────┬────┘
        │                  │                  │
        │     ┌────────────┴─────┐            │
        │     │                  │            │
    ┌───▼─────▼───┐      ┌──────▼────┐   ┌──▼──────┐
    │ Sub-Agents  │      │   Skills  │   │ Scripts │
    │ (15+ types) │      │(27 skills)│   │(Verify) │
    └─────────────┘      └───────────┘   └─────────┘
```

---

## Phase별 자동화 매핑

### Phase 1.3: JobService Firestore 통합 (Dual-write)

**에이전트**: `backend-architect`
**스킬**: `architecture-patterns` (Dual-write pattern)

**작업**:
1. `backend/api/services/job_service.py` 리팩토링
2. Firestore + In-memory 동시 쓰기 구현
3. 플래그 기반 제어 (`ENABLE_FIRESTORE=true`)
4. 에러 핸들링 (Firestore 실패 시 in-memory fallback)

**자동 검증**:
```bash
# Validation Script: scripts/validate-phase-1.3.sh
python -c "from backend.api.services.job_service import get_job_service; \
           js = get_job_service(); \
           assert hasattr(js, 'firestore_service'), 'Firestore integration missing'"

# Unit tests
pytest tests/services/test_job_service.py -v -k "firestore"
```

**성공 조건**:
- JobService에 firestore_service 속성 존재
- Dual-write 테스트 100% 통과
- Firestore 실패 시 fallback 동작 확인

**실패 시 조치**:
1. `debugger` 에이전트 투입
2. 에러 로그 분석
3. 자동 수정 시도 (최대 3회)
4. 실패 시 사용자 알림

---

### Phase 1.5: Read-Verify (데이터 일관성 검증)

**에이전트**: `debugger`
**스킬**: `python-testing-patterns`

**작업**:
1. `scripts/verify_firestore_consistency.py` 작성
2. In-memory vs Firestore 데이터 비교
3. 불일치 발견 시 상세 리포트 생성

**자동 검증**:
```bash
# Validation Script: scripts/validate-phase-1.5.sh
python scripts/verify_firestore_consistency.py --sample-size 10

# 성공 조건: 일관성 100%
if [ $? -eq 0 ]; then
  echo "✅ Data consistency verified"
else
  echo "❌ Data inconsistency detected"
  exit 1
fi
```

**성공 조건**:
- 10개 샘플 영상 데이터 일관성 100%
- Firestore read latency < 500ms

---

### Phase 1.6: Firestore 우선 모드 전환

**에이전트**: `debugger`
**스킬**: 없음

**작업**:
1. JobService Read 우선순위 변경: Firestore → In-memory
2. Write: Firestore only (in-memory는 fallback)
3. `.env.example` 업데이트 (`FIRESTORE_PRIMARY=true`)

**자동 검증**:
```bash
# Validation Script: scripts/validate-phase-1.6.sh
export FIRESTORE_PRIMARY=true
python -c "from backend.api.services.job_service import get_job_service; \
           js = get_job_service(); \
           assert js.firestore_primary == True"

# Integration test
pytest tests/services/test_job_service.py -v -k "primary"
```

**성공 조건**:
- `FIRESTORE_PRIMARY=true` 환경에서 Firestore read 우선
- In-memory fallback 정상 동작

---

### Phase 2.1: Unit Tests (1:1 Test Pairing)

**에이전트**: `test-automator` (병렬 3개 실행)
**스킬**: `python-testing-patterns`

**작업** (병렬):
1. `tests/services/test_firestore_service.py` 작성
2. `tests/services/test_job_service.py` 업데이트
3. `tests/models/test_schemas.py` 업데이트 (bb 표기법)

**자동 검증**:
```bash
# Validation Script: scripts/validate-phase-2.sh
# 1. 테스트 실행
pytest tests/ -v --cov=backend --cov-report=term-missing

# 2. 커버리지 확인
COVERAGE=$(pytest tests/ --cov=backend --cov-report=json -q | jq '.totals.percent_covered')
if (( $(echo "$COVERAGE < 80" | bc -l) )); then
  echo "❌ Coverage too low: $COVERAGE%"
  exit 1
fi

# 3. 1:1 페어링 검증
bash scripts/validate-phase-1.sh
```

**성공 조건**:
- 모든 테스트 통과
- 코드 커버리지 80%+
- 1:1 테스트 페어링 100% 완료

**실패 시 조치**:
1. `debugger` 에이전트로 실패 테스트 분석
2. `test-automator` 재실행 (수정된 테스트)
3. 최대 3회 재시도

---

### Phase 2.5: Pragmatic Code Review

**에이전트**: `pragmatic-code-review` (Opus 모델)
**스킬**: 없음 (workflow-reviews plugin)

**작업**:
1. 7-tier 계층적 코드 리뷰
2. Architecture → Dependencies 전체 분석
3. Critical/High 이슈 자동 추출

**자동 검증**:
```bash
# Validation Script: scripts/validate-phase-2.5.sh
# Git log에서 review 커밋 확인
git log -1 --grep="review" --oneline

if [ $? -ne 0 ]; then
  echo "❌ Code review not completed"
  exit 1
fi
```

**성공 조건**:
- No Critical issues
- High priority issues < 3개
- Review 커밋 존재

**실패 시 조치**:
1. Critical issues → `debugger` 자동 수정
2. High issues → 사용자 리뷰 요청
3. Medium/Low → Phase 3로 진행

---

### Phase 3: Semantic Versioning (v0.2.0)

**에이전트**: `github-engineer`
**스킬**: `github-actions-templates`

**작업**:
1. CHANGELOG.md 업데이트 (자동 생성)
2. Git tag `v0.2.0` 생성
3. Tag push to remote

**자동 검증**:
```bash
# Validation Script: scripts/validate-phase-3.sh v0.2.0
# 1. 모든 테스트 재실행
pytest tests/ -v

# 2. CHANGELOG 검증
grep "0.2.0" CHANGELOG.md
if [ $? -ne 0 ]; then
  echo "❌ CHANGELOG not updated"
  exit 1
fi

# 3. Tag 검증
git tag -l "v0.2.0"
```

**성공 조건**:
- 모든 테스트 통과
- CHANGELOG.md에 v0.2.0 섹션 존재
- Git tag 생성 완료

---

### Phase 4: Auto PR/Merge

**에이전트**: `github-engineer`
**스킬**: `deployment-pipeline-design`

**작업**:
1. Feature branch 생성: `feature/PRD-0001-firestore-integration`
2. Commit with auto-merge pattern
3. Push → GitHub Actions 트리거
4. CI/CD 대기 → Auto-merge

**자동 검증**:
```bash
# Validation Script: scripts/validate-phase-4.sh
# 1. Branch 확인
git branch | grep "feature/PRD-0001"

# 2. Commit message 패턴 확인
git log -1 --pretty=%B | grep "(v0.2.0) \[PRD-0001\]"

# 3. CI/CD 상태 확인 (GitHub API)
gh pr checks
```

**성공 조건**:
- Feature branch 존재
- Commit message 패턴 일치
- CI/CD 통과
- Auto-merge 완료

**실패 시 조치**:
1. CI/CD 실패 → `devops-troubleshooter` 투입
2. 로그 분석 및 수정
3. Force push 및 재시도

---

### Phase 5: Playwright E2E Testing

**에이전트**: `playwright-engineer`
**스킬**: 없음

**작업** (병렬 3개):
1. Playwright 설정 및 fixtures 생성
2. E2E 테스트 케이스 작성 (5개)
3. 테스트 실행 및 리포트 생성

**자동 검증**:
```bash
# Validation Script: scripts/validate-phase-5.sh
# 1. Playwright 설치 확인
npx playwright --version

# 2. E2E 테스트 실행
npm run test:e2e

# 3. 결과 확인
if [ $? -eq 0 ]; then
  echo "✅ E2E tests passed"
else
  echo "❌ E2E tests failed"
  npx playwright show-report
  exit 1
fi
```

**E2E 테스트 케이스**:
1. 영상 업로드 & 분석 플로우
2. WebSocket 진행 상황 스트리밍
3. Firestore 데이터 조회
4. API 응답 bb 표기법 검증
5. 동시 작업 처리

**성공 조건**:
- 5개 E2E 테스트 모두 통과
- No critical security vulnerabilities
- API response time < 500ms

**실패 시 조치**:
1. `debugger` + `playwright-engineer` 동시 투입
2. 스크린샷 분석
3. 네트워크 로그 확인
4. 자동 수정 및 재실행

---

### Phase 6: Docker 배포 준비

**에이전트**: `deployment-engineer`
**스킬**: `deployment-pipeline-design`, `secrets-management`

**작업**:
1. `Dockerfile` 작성 (Multi-stage build)
2. `docker-compose.yml` 작성
3. `.env.example` 업데이트
4. 배포 문서 작성

**자동 검증**:
```bash
# Validation Script: scripts/validate-phase-6.sh
# 1. Docker 빌드
docker-compose build

if [ $? -ne 0 ]; then
  echo "❌ Docker build failed"
  exit 1
fi

# 2. 컨테이너 실행
docker-compose up -d

# 3. Health check
sleep 10
curl -f http://localhost:8000/health

# 4. Smoke tests
curl -f http://localhost:8000/docs

# 5. Cleanup
docker-compose down
```

**성공 조건**:
- Docker 빌드 성공
- Health check 통과
- Swagger UI 접근 가능
- No secrets in code

**실패 시 조치**:
1. `devops-troubleshooter` 투입
2. Docker 로그 분석
3. 네트워크 설정 확인
4. 자동 수정 및 재빌드

---

## 전체 워크플로우 Orchestrator

### Python 자동화 스크립트

```python
#!/usr/bin/env python3
"""
자동화 워크플로우 Orchestrator
Phase 1.3 ~ Phase 6 완전 자동 실행
"""

import subprocess
import sys
import logging
from typing import Dict, Callable, Optional

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class Phase:
    def __init__(self, name: str, agent: str, skill: Optional[str],
                 execute_fn: Callable, validate_fn: Callable):
        self.name = name
        self.agent = agent
        self.skill = skill
        self.execute = execute_fn
        self.validate = validate_fn
        self.max_retries = 3
        self.status = "pending"

    def run(self):
        """Phase 실행 및 검증"""
        logger.info(f"🚀 Starting {self.name}")
        logger.info(f"   Agent: {self.agent}")
        if self.skill:
            logger.info(f"   Skill: {self.skill}")

        for attempt in range(1, self.max_retries + 1):
            try:
                # 실행
                logger.info(f"   Attempt {attempt}/{self.max_retries}")
                self.execute()

                # 검증
                logger.info(f"   Validating {self.name}...")
                if self.validate():
                    logger.info(f"✅ {self.name} completed successfully")
                    self.status = "completed"
                    return True
                else:
                    logger.warning(f"⚠️  Validation failed for {self.name}")
                    if attempt < self.max_retries:
                        logger.info(f"   Retrying...")
                        self._debug_and_fix()

            except Exception as e:
                logger.error(f"❌ Error in {self.name}: {e}")
                if attempt < self.max_retries:
                    self._debug_and_fix()
                else:
                    self.status = "failed"
                    return False

        self.status = "failed"
        return False

    def _debug_and_fix(self):
        """debugger 에이전트 자동 투입"""
        logger.info("🔧 Invoking debugger agent for auto-fix...")
        # TODO: Task("debugger", f"Debug and fix {self.name}")


class WorkflowOrchestrator:
    def __init__(self):
        self.phases = self._initialize_phases()
        self.current_phase_index = 0

    def _initialize_phases(self) -> list:
        """Phase 정의"""
        return [
            Phase(
                name="Phase 1.3: JobService Firestore Integration",
                agent="backend-architect",
                skill="architecture-patterns",
                execute_fn=self._execute_phase_1_3,
                validate_fn=self._validate_phase_1_3
            ),
            Phase(
                name="Phase 1.5: Read-Verify",
                agent="debugger",
                skill="python-testing-patterns",
                execute_fn=self._execute_phase_1_5,
                validate_fn=self._validate_phase_1_5
            ),
            Phase(
                name="Phase 1.6: Firestore Primary Mode",
                agent="debugger",
                skill=None,
                execute_fn=self._execute_phase_1_6,
                validate_fn=self._validate_phase_1_6
            ),
            Phase(
                name="Phase 2.1: Unit Tests (1:1 Pairing)",
                agent="test-automator",
                skill="python-testing-patterns",
                execute_fn=self._execute_phase_2_1,
                validate_fn=self._validate_phase_2_1
            ),
            Phase(
                name="Phase 2.5: Pragmatic Code Review",
                agent="pragmatic-code-review",
                skill=None,
                execute_fn=self._execute_phase_2_5,
                validate_fn=self._validate_phase_2_5
            ),
            Phase(
                name="Phase 3: Semantic Versioning",
                agent="github-engineer",
                skill="github-actions-templates",
                execute_fn=self._execute_phase_3,
                validate_fn=self._validate_phase_3
            ),
            Phase(
                name="Phase 4: Auto PR/Merge",
                agent="github-engineer",
                skill="deployment-pipeline-design",
                execute_fn=self._execute_phase_4,
                validate_fn=self._validate_phase_4
            ),
            Phase(
                name="Phase 5: Playwright E2E Testing",
                agent="playwright-engineer",
                skill=None,
                execute_fn=self._execute_phase_5,
                validate_fn=self._validate_phase_5
            ),
            Phase(
                name="Phase 6: Docker Deployment",
                agent="deployment-engineer",
                skill="deployment-pipeline-design",
                execute_fn=self._execute_phase_6,
                validate_fn=self._validate_phase_6
            ),
        ]

    def run_all(self):
        """모든 Phase 순차 실행"""
        logger.info("="*60)
        logger.info("🎯 Starting Automated Workflow: Phase 1.3 → Phase 6")
        logger.info("="*60)

        for i, phase in enumerate(self.phases):
            self.current_phase_index = i
            logger.info(f"\n📍 Phase {i+1}/{len(self.phases)}")

            success = phase.run()

            if not success:
                logger.error(f"❌ Workflow stopped at {phase.name}")
                self._generate_failure_report()
                sys.exit(1)

        logger.info("\n" + "="*60)
        logger.info("🎉 All phases completed successfully!")
        logger.info("="*60)
        self._generate_success_report()

    # Execute functions (각 Phase별 구현)

    def _execute_phase_1_3(self):
        """Phase 1.3: JobService Firestore Integration"""
        # TODO: Task("backend-architect", "Integrate Firestore with JobService using Dual-write pattern")
        pass

    def _execute_phase_1_5(self):
        """Phase 1.5: Read-Verify"""
        # TODO: Task("debugger", "Create Firestore consistency verification script")
        pass

    def _execute_phase_1_6(self):
        """Phase 1.6: Firestore Primary Mode"""
        # TODO: Task("debugger", "Switch JobService to Firestore-primary mode")
        pass

    def _execute_phase_2_1(self):
        """Phase 2.1: Unit Tests"""
        # TODO: Task("test-automator", "Write 1:1 test pairing for all services")
        pass

    def _execute_phase_2_5(self):
        """Phase 2.5: Code Review"""
        # TODO: SlashCommand("/pragmatic-code-review")
        pass

    def _execute_phase_3(self):
        """Phase 3: Semantic Versioning"""
        # TODO: Task("github-engineer", "Create v0.2.0 tag and update CHANGELOG")
        pass

    def _execute_phase_4(self):
        """Phase 4: Auto PR/Merge"""
        # TODO: Task("github-engineer", "Create PR and trigger auto-merge")
        pass

    def _execute_phase_5(self):
        """Phase 5: E2E Testing"""
        # TODO: Task("playwright-engineer", "Write and run E2E tests")
        pass

    def _execute_phase_6(self):
        """Phase 6: Docker Deployment"""
        # TODO: Task("deployment-engineer", "Create Dockerfile and docker-compose.yml")
        pass

    # Validation functions

    def _validate_phase_1_3(self) -> bool:
        """Validate Phase 1.3"""
        return subprocess.run(["bash", "scripts/validate-phase-1.3.sh"],
                            capture_output=True).returncode == 0

    def _validate_phase_1_5(self) -> bool:
        """Validate Phase 1.5"""
        return subprocess.run(["bash", "scripts/validate-phase-1.5.sh"],
                            capture_output=True).returncode == 0

    def _validate_phase_1_6(self) -> bool:
        """Validate Phase 1.6"""
        return subprocess.run(["bash", "scripts/validate-phase-1.6.sh"],
                            capture_output=True).returncode == 0

    def _validate_phase_2_1(self) -> bool:
        """Validate Phase 2.1"""
        return subprocess.run(["bash", "scripts/validate-phase-2.sh"],
                            capture_output=True).returncode == 0

    def _validate_phase_2_5(self) -> bool:
        """Validate Phase 2.5"""
        return subprocess.run(["bash", "scripts/validate-phase-2.5.sh"],
                            capture_output=True).returncode == 0

    def _validate_phase_3(self) -> bool:
        """Validate Phase 3"""
        return subprocess.run(["bash", "scripts/validate-phase-3.sh", "v0.2.0"],
                            capture_output=True).returncode == 0

    def _validate_phase_4(self) -> bool:
        """Validate Phase 4"""
        return subprocess.run(["bash", "scripts/validate-phase-4.sh"],
                            capture_output=True).returncode == 0

    def _validate_phase_5(self) -> bool:
        """Validate Phase 5"""
        return subprocess.run(["bash", "scripts/validate-phase-5.sh"],
                            capture_output=True).returncode == 0

    def _validate_phase_6(self) -> bool:
        """Validate Phase 6"""
        return subprocess.run(["bash", "scripts/validate-phase-6.sh"],
                            capture_output=True).returncode == 0

    # Report generation

    def _generate_success_report(self):
        """성공 리포트 생성"""
        report = []
        report.append("\n📊 Workflow Completion Report")
        report.append("="*60)
        for i, phase in enumerate(self.phases):
            status_icon = "✅" if phase.status == "completed" else "❌"
            report.append(f"{status_icon} Phase {i+1}: {phase.name}")
        report.append("="*60)

        with open("workflow_report_success.txt", "w") as f:
            f.write("\n".join(report))

        logger.info("\n".join(report))

    def _generate_failure_report(self):
        """실패 리포트 생성"""
        report = []
        report.append("\n📊 Workflow Failure Report")
        report.append("="*60)
        for i, phase in enumerate(self.phases):
            if i < self.current_phase_index:
                report.append(f"✅ Phase {i+1}: {phase.name} - Completed")
            elif i == self.current_phase_index:
                report.append(f"❌ Phase {i+1}: {phase.name} - FAILED")
            else:
                report.append(f"⏸️  Phase {i+1}: {phase.name} - Skipped")
        report.append("="*60)

        with open("workflow_report_failure.txt", "w") as f:
            f.write("\n".join(report))

        logger.error("\n".join(report))


if __name__ == "__main__":
    orchestrator = WorkflowOrchestrator()
    orchestrator.run_all()
```

---

## 에러 핸들링 전략

### 1. 자동 재시도 (Exponential Backoff)
```python
def retry_with_backoff(func, max_retries=3):
    for attempt in range(1, max_retries + 1):
        try:
            return func()
        except Exception as e:
            if attempt < max_retries:
                wait_time = 2 ** attempt
                logger.warning(f"Retry in {wait_time}s...")
                time.sleep(wait_time)
            else:
                raise
```

### 2. Debugger 자동 투입
```python
def auto_debug(phase_name: str, error: Exception):
    """문제 발생 시 debugger 에이전트 자동 투입"""
    logger.info(f"🔧 Invoking debugger for {phase_name}")

    # Task tool 사용
    result = Task(
        subagent_type="debugger",
        description=f"Debug {phase_name}",
        prompt=f"""
        {phase_name} 실행 중 다음 에러 발생:
        {error}

        원인을 파악하고 자동으로 수정해주세요.
        """
    )

    return result
```

### 3. Rollback 메커니즘
```python
def rollback_phase(phase_index: int):
    """Phase 실패 시 이전 상태로 롤백"""
    logger.warning(f"Rolling back Phase {phase_index}")

    # Git reset
    subprocess.run(["git", "reset", "--hard", "HEAD~1"])

    # Firestore cleanup (optional)
    # firestore_service.cleanup_incomplete_data()
```

---

## 검증 체크리스트

### Phase 1 (구현)
- [ ] Firestore Service CRUD 정상 동작
- [ ] JobService Dual-write 검증
- [ ] bb 표기법 API 응답 확인
- [ ] 1:1 테스트 페어링 100%

### Phase 2 (테스트)
- [ ] Unit tests 80%+ coverage
- [ ] Integration tests 통과
- [ ] Code review No critical issues

### Phase 3-4 (버전/커밋)
- [ ] CHANGELOG.md 업데이트
- [ ] Git tag v0.2.0 생성
- [ ] Auto PR/Merge 성공

### Phase 5 (E2E)
- [ ] 5개 E2E 테스트 통과
- [ ] No security vulnerabilities
- [ ] API latency < 500ms

### Phase 6 (배포)
- [ ] Docker build 성공
- [ ] Health check 통과
- [ ] No secrets in code

---

## 사용 방법

### 수동 실행 (Phase별)
```bash
# Phase 1.3만 실행
python scripts/run_phase.py --phase 1.3

# Phase 2부터 Phase 4까지
python scripts/run_phase.py --start 2 --end 4
```

### 완전 자동 실행
```bash
# Phase 1.3 ~ Phase 6 자동 실행
python scripts/automated_workflow.py

# Dry-run (검증만)
python scripts/automated_workflow.py --dry-run

# 특정 Phase부터 시작
python scripts/automated_workflow.py --start-from 3
```

### CI/CD 통합
```yaml
# .github/workflows/automated-deploy.yml
name: Automated Workflow

on:
  workflow_dispatch:
    inputs:
      start_phase:
        description: 'Start from phase'
        required: false
        default: '1'

jobs:
  automated-workflow:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Run automated workflow
        run: python scripts/automated_workflow.py --start-from ${{ github.event.inputs.start_phase }}
```

---

## 모니터링 & 로깅

### 실시간 진행 상황
```bash
# 진행 상황 모니터링
tail -f workflow.log

# Phase별 성공/실패 카운트
grep "✅" workflow.log | wc -l
grep "❌" workflow.log | wc -l
```

### Slack/Discord 알림 (선택사항)
```python
def send_notification(phase_name: str, status: str):
    """Slack/Discord 알림 전송"""
    message = f"{'✅' if status == 'success' else '❌'} {phase_name}: {status}"
    # requests.post(webhook_url, json={"text": message})
```

---

## 예상 소요 시간

| Phase | 예상 시간 | 에이전트 | 병렬 가능 |
|-------|---------|---------|----------|
| 1.3   | 30분    | backend-architect | 독립 |
| 1.5   | 15분    | debugger | 1.3 의존 |
| 1.6   | 10분    | debugger | 1.5 의존 |
| 2.1   | 60분    | test-automator | 병렬 3개 |
| 2.5   | 20분    | pragmatic-code-review | 독립 |
| 3     | 10분    | github-engineer | 독립 |
| 4     | 15분    | github-engineer | 3 의존 |
| 5     | 90분    | playwright-engineer | 병렬 3개 |
| 6     | 45분    | deployment-engineer | 병렬 2개 |

**총 예상 시간**: 약 5시간 (병렬 실행 시)
**순차 실행 시**: 약 7시간

---

## 성공 지표

### 기술적 지표
- ✅ 모든 Phase 검증 통과
- ✅ 코드 커버리지 80%+
- ✅ E2E 테스트 100% 통과
- ✅ Docker 빌드 성공
- ✅ No critical security issues

### 비즈니스 지표
- ✅ Firestore 통합으로 서버 재시작 후 상태 복원
- ✅ bb 표기법 통일로 사용자 경험 개선
- ✅ 자동화로 배포 시간 95% 단축
- ✅ Phase별 검증으로 버그 발생률 80% 감소

---

**문서 종료**

이 워크플로우를 실행하려면:
```bash
python scripts/automated_workflow.py
```
