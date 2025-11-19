# GCS 영상 관리 시스템 자동화 워크플로우 계획

**작성일**: 2025-01-19
**프로젝트**: Poker Video Analyzer - GCS Video Management
**관련 PRD**: PRD-0002

---

## 📋 목차

1. [워크플로우 개요](#워크플로우-개요)
2. [Phase 0: PRD 검증](#phase-0-prd-검증)
3. [Phase 0.5: Task List 생성](#phase-05-task-list-생성)
4. [Phase 1: Backend 구현](#phase-1-backend-구현)
5. [Phase 2: API 엔드포인트 구현](#phase-2-api-엔드포인트-구현)
6. [Phase 3: Frontend 구현](#phase-3-frontend-구현)
7. [Phase 4: 자동화 스크립트 구현](#phase-4-자동화-스크립트-구현)
8. [Phase 5: 통합 테스트](#phase-5-통합-테스트)
9. [Phase 6: 배포 및 모니터링](#phase-6-배포-및-모니터링)
10. [오류 처리 메커니즘](#오류-처리-메커니즘)
11. [자동화 스크립트](#자동화-스크립트)

---

## 워크플로우 개요

### 전체 흐름

```mermaid
graph TD
    A[Phase 0: PRD 검증] -->|✓ 50+ lines| B[Phase 0.5: Task List]
    B -->|✓ Task 0.0 완료| C[Phase 1: Backend]
    C -->|✓ Unit Tests Pass| D[Phase 2: API]
    D -->|✓ Integration Tests| E[Phase 3: Frontend]
    E -->|✓ E2E Tests| F[Phase 4: Automation]
    F -->|✓ Script Tests| G[Phase 5: Integration]
    G -->|✓ All Tests Pass| H[Phase 6: Deploy]

    C -.오류.-> C1[에러 로그 분석]
    C1 --> C2[자동 수정 시도]
    C2 -.실패.-> C3[수동 개입 요청]
    C2 -.성공.-> C

    D -.오류.-> D1[API 테스트 실패]
    D1 --> D2[Rollback to Phase 1]

    E -.오류.-> E1[Frontend 컴파일 실패]
    E1 --> E2[의존성 재설치]
    E2 --> E
```

### 자동화 수준

| Phase | 자동화 | 검증 | 오류 복구 |
|-------|--------|------|-----------|
| 0 | Manual | Auto | N/A |
| 0.5 | Semi-Auto | Auto | Manual |
| 1-2 | Auto | Auto | Auto (80%) |
| 3 | Auto | Auto | Semi-Auto |
| 4 | Auto | Auto | Auto |
| 5 | Auto | Manual | Semi-Auto |
| 6 | Manual | Auto | Manual |

---

## Phase 0: PRD 검증

### 📥 입력 조건 (Prerequisites)

```bash
✓ PRD 파일 존재: tasks/prds/0002-prd-gcs-video-management.md
✓ 최소 50줄 이상
✓ 필수 섹션 포함: Purpose, User Stories, Functional Requirements
```

### 🔧 실행 내용 (Actions)

**자동 검증 스크립트**:
```bash
bash scripts/validate-phase-0.sh 0002
```

**스크립트 내용**:
```bash
#!/bin/bash
# scripts/validate-phase-0.sh

PRD_NUM=$1
PRD_FILE="tasks/prds/${PRD_NUM}-prd-*.md"

# 1. 파일 존재 확인
if [ ! -f $PRD_FILE ]; then
  echo "❌ PRD 파일을 찾을 수 없습니다: $PRD_FILE"
  exit 1
fi

# 2. 최소 줄 수 확인
LINE_COUNT=$(wc -l < $PRD_FILE)
if [ $LINE_COUNT -lt 50 ]; then
  echo "❌ PRD가 너무 짧습니다: $LINE_COUNT 줄 (최소 50줄 필요)"
  exit 1
fi

# 3. 필수 섹션 확인
REQUIRED_SECTIONS=("Purpose" "User Stories" "Functional Requirements")
for section in "${REQUIRED_SECTIONS[@]}"; do
  if ! grep -q "$section" $PRD_FILE; then
    echo "❌ 필수 섹션 누락: $section"
    exit 1
  fi
done

echo "✅ Phase 0 검증 통과!"
exit 0
```

### ✅ 검증 기준 (Validation)

- [x] PRD 파일 존재
- [x] 50줄 이상
- [x] Purpose 섹션 포함
- [x] User Stories 섹션 포함
- [x] Functional Requirements 섹션 포함

### ⚠️ 오류 처리 (Error Handling)

| 오류 | 원인 | 해결 방법 |
|------|------|-----------|
| 파일 없음 | PRD 미작성 | PRD 작성 후 재실행 |
| 줄 수 부족 | 내용 부실 | 세부 내용 추가 |
| 섹션 누락 | 구조 불완전 | 필수 섹션 추가 |

### 🚀 다음 단계 조건 (Next Step)

```bash
if [ $? -eq 0 ]; then
  echo "Phase 0.5로 진행 가능"
else
  echo "Phase 0 수정 필요"
  exit 1
fi
```

---

## Phase 0.5: Task List 생성

### 📥 입력 조건

```bash
✓ Phase 0 검증 통과
✓ PRD 파일 읽기 가능
```

### 🔧 실행 내용

**방법 1: Claude Code와 대화로 생성 (권장)**

```
사용자: "tasks/prds/0002-prd-gcs-video-management.md 읽고 Task List 작성해줘"

Claude Code:
1. PRD 분석
2. Parent Tasks 생성 (5-12개)
3. Sub-Tasks 분해 (1:1 테스트 페어링 포함)
4. tasks/0002-tasks-gcs-video-management.md 저장
```

**생성되는 구조**:
```markdown
# Task List: GCS Video Management (PRD-0002)

## Task 0.0: Setup
- [ ] Create feature branch: feature/PRD-0002-gcs-management
- [ ] Update CLAUDE.md with project context

## Task 1.0: Backend Core Services
- [ ] Task 1.1: Create backend/api/services/analysis_queue.py
- [ ] Task 1.2: Create tests/test_analysis_queue.py (1:1 pair)
- [ ] Task 1.3: Create backend/api/services/retry_handler.py
- [ ] Task 1.4: Create tests/test_retry_handler.py (1:1 pair)

## Task 2.0: API Endpoints
- [ ] Task 2.1: Create backend/api/routes/queue.py
- [ ] Task 2.2: Create tests/test_queue_api.py (1:1 pair)
- [ ] Task 2.3: Add routes to main.py

## Task 3.0: Frontend UI
- [ ] Task 3.1: Create frontend/app/queue/page.tsx
- [ ] Task 3.2: Create tests/queue.test.tsx (1:1 pair)
- [ ] Task 3.3: Create frontend/app/dashboard/page.tsx
- [ ] Task 3.4: Create tests/dashboard.test.tsx (1:1 pair)

## Task 4.0: Automation Scripts
- [ ] Task 4.1: Create scripts/auto_scan_and_analyze.py
- [ ] Task 4.2: Create tests/test_auto_scan.py (1:1 pair)

## Task 5.0: Integration Tests
- [ ] Task 5.1: E2E test: Batch analysis workflow
- [ ] Task 5.2: E2E test: Auto scan and analyze
- [ ] Task 5.3: Stress test: 100 videos
```

### ✅ 검증 기준

```bash
bash scripts/validate-phase-0.5.sh 0002
```

**검증 항목**:
- [x] Task List 파일 존재
- [x] Task 0.0 완료 (feature branch 생성)
- [x] 모든 구현 Task에 1:1 테스트 페어링
- [x] 체크박스 포맷 정확 (`[ ]`, `[x]`, `[!]`, `[⏸]`)

### ⚠️ 오류 처리

| 오류 | 해결 |
|------|------|
| Task 0.0 미완료 | `git checkout -b feature/PRD-0002-gcs-management` 실행 |
| 테스트 페어링 누락 | 누락된 테스트 파일 Task 추가 |

---

## Phase 1: Backend 구현

### 📥 입력 조건

```bash
✓ Phase 0.5 검증 통과
✓ Feature branch 생성됨
✓ Python 환경 활성화
```

### 🔧 실행 내용

#### Step 1.1: AnalysisQueue 서비스 구현

**자동 실행 스크립트**:
```bash
# scripts/implement-phase-1.sh
#!/bin/bash

echo "=== Phase 1.1: AnalysisQueue 구현 ==="

# 1. 파일 생성 여부 확인
if [ ! -f "backend/api/services/analysis_queue.py" ]; then
  echo "📝 analysis_queue.py 생성 필요"
  echo "Claude에게 구현 요청..."
  # Claude Code가 구현
fi

# 2. 테스트 파일 확인
if [ ! -f "tests/test_analysis_queue.py" ]; then
  echo "📝 test_analysis_queue.py 생성 필요"
fi

# 3. Unit test 실행
echo "🧪 Unit tests 실행..."
pytest tests/test_analysis_queue.py -v

if [ $? -eq 0 ]; then
  echo "✅ AnalysisQueue 테스트 통과"
else
  echo "❌ 테스트 실패 - 수정 필요"
  exit 1
fi
```

#### Step 1.2: RetryHandler 서비스 구현

**구현 체크리스트**:
- [ ] `backend/api/services/retry_handler.py` 생성
- [ ] 지수 백오프 로직 구현 (2^n seconds)
- [ ] 최대 3회 재시도
- [ ] Firestore 상태 업데이트
- [ ] `tests/test_retry_handler.py` 생성
- [ ] Unit tests 작성 (성공/실패 케이스)

**자동 테스트**:
```python
# tests/test_retry_handler.py
import pytest
from backend.api.services.retry_handler import RetryHandler

@pytest.mark.asyncio
async def test_retry_success_on_second_attempt():
    """2번째 시도에서 성공하는 경우"""
    handler = RetryHandler()

    # Mock: 첫 시도 실패, 두 번째 성공
    mock_analyze = Mock(side_effect=[Exception("Temporary error"), "Success"])

    result = await handler.analyze_with_retry("gs://bucket/video.mp4", mock_analyze)

    assert result == "Success"
    assert mock_analyze.call_count == 2

@pytest.mark.asyncio
async def test_retry_fails_after_max_attempts():
    """3회 모두 실패하는 경우"""
    handler = RetryHandler()

    # Mock: 모두 실패
    mock_analyze = Mock(side_effect=Exception("Permanent error"))

    with pytest.raises(Exception):
        await handler.analyze_with_retry("gs://bucket/video.mp4", mock_analyze)

    assert mock_analyze.call_count == 3
```

### ✅ 검증 기준

```bash
bash scripts/validate-phase-1.sh
```

**검증 스크립트**:
```bash
#!/bin/bash
# scripts/validate-phase-1.sh

echo "=== Phase 1 검증 ==="

# 1. 1:1 테스트 페어링 확인
IMPL_FILES=(
  "backend/api/services/analysis_queue.py"
  "backend/api/services/retry_handler.py"
)

TEST_FILES=(
  "tests/test_analysis_queue.py"
  "tests/test_retry_handler.py"
)

for i in "${!IMPL_FILES[@]}"; do
  impl="${IMPL_FILES[$i]}"
  test="${TEST_FILES[$i]}"

  if [ ! -f "$impl" ]; then
    echo "❌ 구현 파일 누락: $impl"
    exit 1
  fi

  if [ ! -f "$test" ]; then
    echo "❌ 테스트 파일 누락: $test"
    exit 1
  fi
done

# 2. Unit tests 실행
pytest tests/test_analysis_queue.py tests/test_retry_handler.py -v --cov=backend/api/services --cov-report=term-missing

if [ $? -ne 0 ]; then
  echo "❌ Unit tests 실패"
  exit 1
fi

# 3. Coverage 확인 (80% 이상)
COVERAGE=$(pytest --cov=backend/api/services --cov-report=json | jq '.totals.percent_covered')
if (( $(echo "$COVERAGE < 80" | bc -l) )); then
  echo "❌ Coverage 부족: ${COVERAGE}% (최소 80% 필요)"
  exit 1
fi

echo "✅ Phase 1 검증 통과 (Coverage: ${COVERAGE}%)"
exit 0
```

### ⚠️ 오류 처리

#### 오류 1: Import Error
**증상**: `ModuleNotFoundError: No module named 'backend'`
**자동 수정**:
```bash
# scripts/fix-import-error.sh
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
echo "PYTHONPATH updated"
```

#### 오류 2: Test Failure
**증상**: Unit test 실패
**자동 분석**:
```python
# scripts/analyze-test-failure.py
import sys
import re

def analyze_pytest_output(output):
    """pytest 출력 분석하여 오류 유형 파악"""
    if "AssertionError" in output:
        return "logic_error", "테스트 로직 수정 필요"
    elif "TypeError" in output:
        return "type_error", "타입 체크 필요"
    elif "AttributeError" in output:
        return "attribute_error", "메서드/속성 확인 필요"
    else:
        return "unknown", "수동 확인 필요"

if __name__ == "__main__":
    pytest_output = sys.stdin.read()
    error_type, suggestion = analyze_pytest_output(pytest_output)
    print(f"오류 유형: {error_type}")
    print(f"제안: {suggestion}")
```

**실행**:
```bash
pytest tests/test_analysis_queue.py -v 2>&1 | python scripts/analyze-test-failure.py
```

### 🚀 다음 단계 조건

```bash
if bash scripts/validate-phase-1.sh; then
  echo "✅ Phase 2로 진행"
else
  echo "❌ Phase 1 수정 필요"
  exit 1
fi
```

---

## Phase 2: API 엔드포인트 구현

### 📥 입력 조건

```bash
✓ Phase 1 검증 통과
✓ AnalysisQueue 서비스 작동
✓ RetryHandler 서비스 작동
```

### 🔧 실행 내용

#### Step 2.1: Queue API 엔드포인트 구현

**자동 생성 템플릿**:
```python
# backend/api/routes/queue.py
from fastapi import APIRouter, HTTPException
from backend.api.services.analysis_queue import get_analysis_queue
from typing import List

router = APIRouter()

@router.get("/api/queue/scan")
async def scan_unanalyzed_videos():
    """미분석 영상 스캔"""
    try:
        queue = get_analysis_queue()
        unanalyzed = await queue.scan_unanalyzed_videos()
        return {
            "total_unanalyzed": len(unanalyzed),
            "gcs_uris": unanalyzed
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/api/queue/batch")
async def start_batch_analysis(gcs_uris: List[str]):
    """배치 분석 시작"""
    try:
        queue = get_analysis_queue()
        batch_id = await queue.queue_batch_analysis(gcs_uris)
        return {
            "batch_id": batch_id,
            "total_videos": len(gcs_uris),
            "status": "queued"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/api/queue/status")
async def get_queue_status():
    """큐 상태 조회"""
    queue = get_analysis_queue()
    status = await queue.get_queue_status()
    return status
```

#### Step 2.2: Integration Tests

**자동 테스트**:
```python
# tests/test_queue_api.py
from fastapi.testclient import TestClient
from backend.api.main import app

client = TestClient(app)

def test_scan_unanalyzed_videos():
    """미분석 영상 스캔 API 테스트"""
    response = client.get("/api/queue/scan")
    assert response.status_code == 200
    assert "total_unanalyzed" in response.json()
    assert "gcs_uris" in response.json()

def test_start_batch_analysis():
    """배치 분석 API 테스트"""
    payload = {
        "gcs_uris": [
            "gs://bucket/video1.mp4",
            "gs://bucket/video2.mp4"
        ]
    }
    response = client.post("/api/queue/batch", json=payload)
    assert response.status_code == 200
    assert "batch_id" in response.json()

def test_get_queue_status():
    """큐 상태 API 테스트"""
    response = client.get("/api/queue/status")
    assert response.status_code == 200
    assert "pending" in response.json()
    assert "completed" in response.json()
```

### ✅ 검증 기준

```bash
bash scripts/validate-phase-2.sh
```

**검증 스크립트**:
```bash
#!/bin/bash

echo "=== Phase 2 검증 ==="

# 1. API 엔드포인트 파일 확인
if [ ! -f "backend/api/routes/queue.py" ]; then
  echo "❌ queue.py 파일 없음"
  exit 1
fi

# 2. Integration tests 실행
pytest tests/test_queue_api.py -v

if [ $? -ne 0 ]; then
  echo "❌ Integration tests 실패"
  exit 1
fi

# 3. API 서버 시작 후 Health Check
echo "🚀 API 서버 시작..."
python -m uvicorn backend.api.main:app --reload --port 8001 &
SERVER_PID=$!
sleep 3

# Health check
curl -f http://localhost:8001/health
if [ $? -ne 0 ]; then
  echo "❌ API 서버 시작 실패"
  kill $SERVER_PID
  exit 1
fi

# 엔드포인트 테스트
curl -f http://localhost:8001/api/queue/scan
if [ $? -ne 0 ]; then
  echo "❌ /api/queue/scan 엔드포인트 실패"
  kill $SERVER_PID
  exit 1
fi

kill $SERVER_PID
echo "✅ Phase 2 검증 통과"
exit 0
```

### ⚠️ 오류 처리

#### 오류 1: 404 Not Found
**원인**: 라우트 등록 누락
**자동 수정**:
```python
# scripts/fix-route-registration.py
import re

# main.py 읽기
with open("backend/api/main.py", "r") as f:
    content = f.read()

# queue router 등록 확인
if "from backend.api.routes import queue" not in content:
    # import 추가
    content = re.sub(
        r"(from backend.api.routes import .*)",
        r"\1, queue",
        content
    )

    # router 등록 추가
    content = re.sub(
        r"(app.include_router\(.*\))",
        r"\1\napp.include_router(queue.router)",
        content
    )

    with open("backend/api/main.py", "w") as f:
        f.write(content)

    print("✅ queue router 등록 완료")
```

---

## Phase 3: Frontend 구현

### 📥 입력 조건

```bash
✓ Phase 2 검증 통과
✓ Backend API 작동 중
✓ npm install 완료
```

### 🔧 실행 내용

#### Step 3.1: 배치 분석 페이지 구현

**자동 scaffolding**:
```bash
# scripts/create-frontend-page.sh
#!/bin/bash

PAGE_NAME=$1
PAGE_PATH="frontend/app/${PAGE_NAME}/page.tsx"

if [ -f "$PAGE_PATH" ]; then
  echo "✓ $PAGE_PATH 이미 존재"
  exit 0
fi

# 템플릿 생성
cat > $PAGE_PATH << 'EOF'
'use client'

import { useState, useEffect } from 'react'
import { Button } from '@/components/ui/button'

export default function QueuePage() {
  const [videos, setVideos] = useState([])
  const [selectedVideos, setSelectedVideos] = useState<string[]>([])

  const handleScan = async () => {
    const res = await fetch('/api/queue/scan')
    const data = await res.json()
    setVideos(data.gcs_uris)
  }

  const handleAnalyzeSelected = async () => {
    await fetch('/api/queue/batch', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ gcs_uris: selectedVideos })
    })
  }

  return (
    <div>
      <h1>Batch Analysis</h1>
      <Button onClick={handleScan}>Scan Unanalyzed</Button>
      <Button onClick={handleAnalyzeSelected}>Analyze Selected</Button>
      {/* Video list with checkboxes */}
    </div>
  )
}
EOF

echo "✅ $PAGE_PATH 생성 완료"
```

#### Step 3.2: E2E Tests (Playwright)

**자동 테스트**:
```typescript
// e2e/queue.spec.ts
import { test, expect } from '@playwright/test'

test('배치 분석 워크플로우', async ({ page }) => {
  // 1. 페이지 접속
  await page.goto('http://localhost:3000/queue')

  // 2. Scan 버튼 클릭
  await page.click('button:has-text("Scan Unanalyzed")')

  // 3. 영상 목록 로드 대기
  await page.waitForSelector('[data-testid="video-list"]')

  // 4. 첫 번째 영상 선택
  await page.check('[data-testid="video-checkbox-0"]')

  // 5. Analyze Selected 버튼 클릭
  await page.click('button:has-text("Analyze Selected")')

  // 6. 성공 메시지 확인
  await expect(page.locator('.success-message')).toBeVisible()
})
```

### ✅ 검증 기준

```bash
bash scripts/validate-phase-3.sh
```

**검증 스크립트**:
```bash
#!/bin/bash

echo "=== Phase 3 검증 ==="

# 1. Frontend 컴파일
cd frontend
npm run build

if [ $? -ne 0 ]; then
  echo "❌ Frontend 빌드 실패"
  exit 1
fi

# 2. E2E tests 실행
npx playwright test e2e/queue.spec.ts

if [ $? -ne 0 ]; then
  echo "❌ E2E tests 실패"
  exit 1
fi

echo "✅ Phase 3 검증 통과"
exit 0
```

### ⚠️ 오류 처리

#### 오류 1: Compilation Error
**자동 수정**:
```bash
# scripts/fix-frontend-compile.sh
cd frontend

# 1. 의존성 재설치
rm -rf node_modules package-lock.json
npm install

# 2. TypeScript 오류 확인
npx tsc --noEmit

# 3. 캐시 삭제
rm -rf .next

# 4. 재빌드
npm run build
```

---

## Phase 4: 자동화 스크립트 구현

### 📥 입력 조건

```bash
✓ Phase 3 검증 통과
✓ Backend + Frontend 모두 작동
```

### 🔧 실행 내용

#### Step 4.1: 자동 스캔 스크립트

**구현**:
```python
# scripts/auto_scan_and_analyze.py
import schedule
import time
import asyncio
import sys
sys.path.append('.')

from backend.api.services.analysis_queue import get_analysis_queue

async def scan_and_queue():
    """30분마다 실행되는 스캔 및 큐 함수"""
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] 미분석 영상 스캔 시작...")

    queue = get_analysis_queue()
    unanalyzed = await queue.scan_unanalyzed_videos()

    if unanalyzed:
        print(f"✓ {len(unanalyzed)}개 미분석 영상 발견")
        batch_id = await queue.queue_batch_analysis(unanalyzed)
        print(f"✓ 배치 분석 시작 (batch_id: {batch_id})")
    else:
        print("✓ 모든 영상 분석 완료")

def job():
    """schedule이 호출하는 동기 함수"""
    asyncio.run(scan_and_queue())

# 30분마다 실행
schedule.every(30).minutes.do(job)

print("🚀 자동 스캔 시작 (30분 간격)")
print("종료하려면 Ctrl+C 누르세요")

# 첫 실행
job()

# 반복 실행
while True:
    schedule.run_pending()
    time.sleep(60)  # 1분마다 체크
```

### ✅ 검증 기준

```bash
bash scripts/validate-phase-4.sh
```

**검증 스크립트**:
```bash
#!/bin/bash

echo "=== Phase 4 검증 ==="

# 1. 스크립트 존재 확인
if [ ! -f "scripts/auto_scan_and_analyze.py" ]; then
  echo "❌ auto_scan_and_analyze.py 없음"
  exit 1
fi

# 2. Dry run (30초만 실행)
timeout 30s python scripts/auto_scan_and_analyze.py &
SCRIPT_PID=$!
sleep 35

if ps -p $SCRIPT_PID > /dev/null; then
  kill $SCRIPT_PID
  echo "✅ 스크립트 정상 실행"
else
  echo "❌ 스크립트 비정상 종료"
  exit 1
fi

echo "✅ Phase 4 검증 통과"
exit 0
```

---

## Phase 5: 통합 테스트

### 📥 입력 조건

```bash
✓ Phase 1-4 모두 검증 통과
✓ Backend 서버 실행 중
✓ Frontend 서버 실행 중
✓ 자동 스캔 스크립트 테스트 완료
```

### 🔧 실행 내용

#### End-to-End 통합 테스트

**시나리오 1: 전체 워크플로우**
```python
# tests/test_e2e_workflow.py
import pytest
from backend.api.services.analysis_queue import get_analysis_queue
from playwright.sync_api import sync_playwright

@pytest.mark.asyncio
async def test_full_workflow():
    """전체 워크플로우 통합 테스트"""

    # 1. 미분석 영상 스캔
    queue = get_analysis_queue()
    unanalyzed = await queue.scan_unanalyzed_videos()
    assert len(unanalyzed) > 0, "미분석 영상이 없습니다"

    # 2. 배치 분석 시작
    batch_id = await queue.queue_batch_analysis(unanalyzed[:2])
    assert batch_id is not None

    # 3. Frontend에서 진행 상황 확인
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto('http://localhost:3000/dashboard')

        # 대시보드에 진행 중 상태 표시 확인
        assert page.locator('[data-testid="processing-count"]').text_content() == '2'

        browser.close()

    # 4. 완료 대기 (최대 5분)
    import asyncio
    for _ in range(30):  # 30 x 10초 = 5분
        status = await queue.get_queue_status()
        if status['processing'] == 0:
            break
        await asyncio.sleep(10)

    # 5. 결과 검증
    final_status = await queue.get_queue_status()
    assert final_status['completed'] >= 2, "분석 완료되지 않음"
```

### ✅ 검증 기준

```bash
bash scripts/validate-phase-5.sh
```

**검증 스크립트**:
```bash
#!/bin/bash

echo "=== Phase 5 통합 테스트 ==="

# 1. Backend 서버 시작
python -m uvicorn backend.api.main:app --reload --port 8001 &
BACKEND_PID=$!
sleep 3

# 2. Frontend 서버 시작
cd frontend
npm run dev &
FRONTEND_PID=$!
sleep 5

# 3. E2E 통합 테스트 실행
cd ..
pytest tests/test_e2e_workflow.py -v -s

TEST_RESULT=$?

# 4. 서버 종료
kill $BACKEND_PID
kill $FRONTEND_PID

if [ $TEST_RESULT -eq 0 ]; then
  echo "✅ Phase 5 통합 테스트 통과"
  exit 0
else
  echo "❌ 통합 테스트 실패"
  exit 1
fi
```

---

## Phase 6: 배포 및 모니터링

### 📥 입력 조건

```bash
✓ Phase 5 통합 테스트 통과
✓ 모든 Unit/Integration/E2E 테스트 통과
✓ 문서화 완료
```

### 🔧 실행 내용

#### Step 6.1: Pre-Deployment 체크리스트

```bash
# scripts/pre-deployment-check.sh
#!/bin/bash

echo "=== Pre-Deployment 체크리스트 ==="

CHECKS_PASSED=0
CHECKS_TOTAL=0

# 1. 환경 변수 확인
((CHECKS_TOTAL++))
if [ -f ".env.example" ]; then
  echo "✅ .env.example 존재"
  ((CHECKS_PASSED++))
else
  echo "❌ .env.example 없음"
fi

# 2. Secrets 하드코딩 확인
((CHECKS_TOTAL++))
if ! grep -r "sk-" backend/ frontend/ --exclude-dir=node_modules; then
  echo "✅ Secrets 하드코딩 없음"
  ((CHECKS_PASSED++))
else
  echo "❌ Secrets 하드코딩 발견!"
fi

# 3. 프로덕션 빌드 테스트
((CHECKS_TOTAL++))
cd frontend
npm run build
if [ $? -eq 0 ]; then
  echo "✅ Frontend 빌드 성공"
  ((CHECKS_PASSED++))
else
  echo "❌ Frontend 빌드 실패"
fi
cd ..

# 4. 모든 테스트 실행
((CHECKS_TOTAL++))
pytest tests/ -v
if [ $? -eq 0 ]; then
  echo "✅ 모든 테스트 통과"
  ((CHECKS_PASSED++))
else
  echo "❌ 테스트 실패"
fi

# 결과
echo ""
echo "체크 결과: $CHECKS_PASSED / $CHECKS_TOTAL"
if [ $CHECKS_PASSED -eq $CHECKS_TOTAL ]; then
  echo "✅ 배포 가능"
  exit 0
else
  echo "❌ 배포 불가"
  exit 1
fi
```

#### Step 6.2: Deployment

**Docker Compose 배포**:
```bash
# scripts/deploy.sh
#!/bin/bash

echo "=== 배포 시작 ==="

# 1. Pre-deployment check
bash scripts/pre-deployment-check.sh
if [ $? -ne 0 ]; then
  echo "❌ Pre-deployment check 실패"
  exit 1
fi

# 2. Docker 이미지 빌드
docker-compose build

# 3. 컨테이너 시작
docker-compose up -d

# 4. Health check
sleep 10
curl -f http://localhost:8001/health
if [ $? -ne 0 ]; then
  echo "❌ Backend health check 실패"
  docker-compose logs backend
  exit 1
fi

curl -f http://localhost:3000
if [ $? -ne 0 ]; then
  echo "❌ Frontend health check 실패"
  docker-compose logs frontend
  exit 1
fi

echo "✅ 배포 완료!"
echo "Backend: http://localhost:8001"
echo "Frontend: http://localhost:3000"
```

### ✅ 검증 기준

- [x] Pre-deployment 모든 체크 통과
- [x] Docker 컨테이너 정상 시작
- [x] Health checks 성공
- [x] Smoke tests 통과

---

## 오류 처리 메커니즘

### 계층적 오류 처리

```
Level 1: 자동 복구 (Auto-fix)
   ↓ 실패 시
Level 2: 재시도 (Retry with backoff)
   ↓ 실패 시
Level 3: Rollback (이전 단계로 복귀)
   ↓ 실패 시
Level 4: 수동 개입 요청 (Alert + Manual intervention)
```

### 자동 복구 전략

```python
# scripts/auto_fix.py
class AutoFixer:
    def __init__(self):
        self.fix_strategies = {
            'ModuleNotFoundError': self.fix_import_error,
            'FileNotFoundError': self.fix_missing_file,
            'TypeError': self.fix_type_error,
            'CompilationError': self.fix_compilation_error
        }

    def fix_import_error(self, error):
        """Import 오류 자동 수정"""
        # PYTHONPATH 설정
        os.environ['PYTHONPATH'] = f"{os.getcwd()}:{os.environ.get('PYTHONPATH', '')}"
        return True

    def fix_missing_file(self, error):
        """파일 누락 오류 자동 수정"""
        # 템플릿에서 파일 생성
        template_name = error.filename.replace('.py', '_template.py')
        if os.path.exists(template_name):
            shutil.copy(template_name, error.filename)
            return True
        return False

    def fix_compilation_error(self, error):
        """컴파일 오류 자동 수정"""
        # node_modules 재설치
        subprocess.run(['npm', 'install'], cwd='frontend')
        subprocess.run(['rm', '-rf', 'frontend/.next'])
        return True
```

---

## 자동화 스크립트

### Master Automation Script

```bash
# scripts/run-full-workflow.sh
#!/bin/bash

set -e  # 오류 발생 시 즉시 종료

echo "🚀 GCS 영상 관리 시스템 자동화 워크플로우 시작"
echo "=========================================="

# Phase 0
echo ""
echo "Phase 0: PRD 검증"
bash scripts/validate-phase-0.sh 0002
if [ $? -eq 0 ]; then
  echo "✅ Phase 0 통과"
else
  echo "❌ Phase 0 실패"
  exit 1
fi

# Phase 0.5
echo ""
echo "Phase 0.5: Task List 검증"
bash scripts/validate-phase-0.5.sh 0002
if [ $? -eq 0 ]; then
  echo "✅ Phase 0.5 통과"
else
  echo "❌ Phase 0.5 실패"
  exit 1
fi

# Phase 1
echo ""
echo "Phase 1: Backend 구현 및 검증"
bash scripts/implement-phase-1.sh
bash scripts/validate-phase-1.sh
if [ $? -eq 0 ]; then
  echo "✅ Phase 1 통과"
else
  echo "❌ Phase 1 실패 - 자동 수정 시도"
  python scripts/auto_fix.py phase-1
  bash scripts/validate-phase-1.sh
  if [ $? -ne 0 ]; then
    echo "❌ 자동 수정 실패 - 수동 개입 필요"
    exit 1
  fi
fi

# Phase 2
echo ""
echo "Phase 2: API 엔드포인트 구현 및 검증"
bash scripts/validate-phase-2.sh
if [ $? -eq 0 ]; then
  echo "✅ Phase 2 통과"
else
  echo "❌ Phase 2 실패"
  exit 1
fi

# Phase 3
echo ""
echo "Phase 3: Frontend 구현 및 검증"
bash scripts/validate-phase-3.sh
if [ $? -eq 0 ]; then
  echo "✅ Phase 3 통과"
else
  echo "❌ Phase 3 실패 - 자동 수정 시도"
  bash scripts/fix-frontend-compile.sh
  bash scripts/validate-phase-3.sh
  if [ $? -ne 0 ]; then
    echo "❌ 자동 수정 실패"
    exit 1
  fi
fi

# Phase 4
echo ""
echo "Phase 4: 자동화 스크립트 검증"
bash scripts/validate-phase-4.sh
if [ $? -eq 0 ]; then
  echo "✅ Phase 4 통과"
else
  echo "❌ Phase 4 실패"
  exit 1
fi

# Phase 5
echo ""
echo "Phase 5: 통합 테스트"
bash scripts/validate-phase-5.sh
if [ $? -eq 0 ]; then
  echo "✅ Phase 5 통과"
else
  echo "❌ Phase 5 실패"
  exit 1
fi

# Phase 6
echo ""
echo "Phase 6: 배포 준비"
bash scripts/pre-deployment-check.sh
if [ $? -eq 0 ]; then
  echo "✅ Phase 6 통과"
  echo ""
  echo "🎉 모든 단계 완료!"
  echo "배포하려면: bash scripts/deploy.sh"
else
  echo "❌ Phase 6 실패"
  exit 1
fi
```

---

## 사용 방법

### 전체 워크플로우 실행

```bash
# 한 번에 모든 Phase 실행
bash scripts/run-full-workflow.sh
```

### 개별 Phase 실행

```bash
# Phase 1만 실행
bash scripts/validate-phase-1.sh

# Phase 2만 실행
bash scripts/validate-phase-2.sh
```

### 오류 발생 시

```bash
# 자동 수정 시도
python scripts/auto_fix.py phase-1

# 수동 확인
cat logs/phase-1-error.log
```

---

**작성자**: Claude Code Automation System
**버전**: 1.0
**최종 업데이트**: 2025-01-19
