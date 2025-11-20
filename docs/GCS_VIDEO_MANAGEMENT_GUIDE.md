# GCS Video Management System - Complete Guide

**Version**: 1.0.0
**Date**: 2025-01-18
**PRD**: PRD-0002

---

## Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Backend Services](#backend-services)
4. [Frontend UI](#frontend-ui)
5. [API Reference](#api-reference)
6. [Automation](#automation)
7. [Usage Examples](#usage-examples)
8. [Troubleshooting](#troubleshooting)
9. [Performance](#performance)

---

## Overview

GCS Video Management System은 Google Cloud Storage에 저장된 포커 토너먼트 영상을 자동으로 스캔하고 배치 분석하는 시스템입니다.

### Key Features

✅ **Smart Scanning**: GCS 버킷 자동 스캔으로 미분석 영상 탐지
✅ **Batch Processing**: 다중 영상 동시 분석 (우선순위 지원)
✅ **Auto-Retry**: 실패한 영상 자동 재시도 (지수 백오프, 최대 3회)
✅ **Dashboard**: 실시간 통계 및 진행 상황 모니터링
✅ **Automation**: 30분 주기 자동 스캔 & 분석 (optional)

### Components

```
┌─────────────────────────────────────────────────────────────┐
│                     Frontend (React)                        │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │ Queue Page   │  │ Dashboard    │  │ Auto-Refresh │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
└─────────────────────────────────────────────────────────────┘
                           ↓ REST API
┌─────────────────────────────────────────────────────────────┐
│                     Backend (FastAPI)                       │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │AnalysisQueue │  │RetryHandler  │  │ Queue Routes │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│              Google Cloud Infrastructure                    │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │     GCS      │  │  Firestore   │  │ Gemini API   │     │
│  │  (Videos)    │  │  (Metadata)  │  │  (Analysis)  │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
└─────────────────────────────────────────────────────────────┘
```

---

## Architecture

### Data Flow

```
1. User uploads videos to GCS → wsop-archive-raw/
2. Auto-Scan (every 30m) OR Manual Scan → AnalysisQueue.scan_unanalyzed_videos()
3. Found unanalyzed videos → Create batch in Firestore
4. For each video:
   ├─ Status: pending → processing
   ├─ Gemini API analyzes video
   ├─ RetryHandler (if fails) → Max 3 retries with exponential backoff
   └─ Status: completed OR failed
5. Dashboard displays real-time statistics
```

### Firestore Schema

```typescript
// Collection: analysis_batches
{
  batch_id: "batch_20250118_143000",
  status: "pending" | "processing" | "completed",
  total_videos: 10,
  completed_videos: 0,
  tournament_id: "wsop_archive",
  created_at: Timestamp,
  updated_at: Timestamp
}

// Collection: videos
{
  video_id: "wsop_2024_day1_table1",
  gcs_uri: "gs://wsop-archive-raw/video.mp4",
  filename: "wsop_2024_day1_table1.mp4",
  status: "pending" | "processing" | "completed" | "failed",
  analysis_info: {
    retry_count: 0,
    last_error: null,
    started_at: Timestamp,
    completed_at: Timestamp | null
  },
  batch_id: "batch_20250118_143000",
  priority: 0,
  created_at: Timestamp,
  updated_at: Timestamp
}
```

---

## Backend Services

### 1. AnalysisQueue Service

**File**: `backend/api/services/analysis_queue.py`

**Responsibility**: GCS 스캔 및 배치 분석 작업 관리

**Key Methods**:

```python
async def scan_unanalyzed_videos(prefix: str = "") -> List[str]:
    """
    GCS 버킷 스캔 → Firestore 비교 → 미분석 영상 목록 반환

    Args:
        prefix: GCS 접두사 필터 (예: "wsop_2024/")

    Returns:
        List[str]: GCS URI 목록
    """
    pass

async def queue_batch_analysis(
    gcs_uris: List[str],
    tournament_id: Optional[str] = None,
    priority: int = 0
) -> str:
    """
    배치 분석 작업 생성

    Args:
        gcs_uris: GCS URI 리스트
        tournament_id: 토너먼트 ID (optional)
        priority: 우선순위 (default: 0)

    Returns:
        str: batch_id
    """
    pass

async def get_queue_status() -> Dict[str, int]:
    """
    큐 상태 조회

    Returns:
        {
            'pending': 10,
            'processing': 2,
            'completed': 50,
            'failed': 3,
            'total': 65
        }
    """
    pass

async def retry_failed_video(video_id: str) -> bool:
    """
    실패한 영상 재시도 (status를 pending으로 변경)

    Args:
        video_id: 영상 ID

    Returns:
        bool: 재시도 성공 여부
    """
    pass
```

**Usage Example**:

```python
from backend.api.services.analysis_queue import get_analysis_queue

queue = get_analysis_queue()

# Scan unanalyzed
unanalyzed = await queue.scan_unanalyzed_videos()
print(f"Found {len(unanalyzed)} unanalyzed videos")

# Queue batch
batch_id = await queue.queue_batch_analysis(
    gcs_uris=unanalyzed,
    tournament_id='wsop_2024',
    priority=5
)
print(f"Batch created: {batch_id}")
```

---

### 2. RetryHandler Service

**File**: `backend/api/services/retry_handler.py`

**Responsibility**: 분석 실패 시 자동 재시도 (지수 백오프)

**Configuration**:
- MAX_RETRIES = 3
- BASE_DELAY = 2 (seconds)
- Backoff: 2^n seconds (2s, 4s, 8s)

**Key Methods**:

```python
async def execute_with_retry(
    video_id: str,
    operation: Callable,
    operation_name: str = "operation"
) -> Dict[str, Any]:
    """
    작업을 최대 3회까지 재시도

    Args:
        video_id: 영상 ID
        operation: 실행할 비동기 작업
        operation_name: 작업 이름 (로깅용)

    Returns:
        {
            'success': True/False,
            'result': Any,
            'retry_count': int,
            'error': str | None
        }
    """
    pass
```

**Usage Example**:

```python
from backend.api.services.retry_handler import get_retry_handler

handler = get_retry_handler(db)

async def analyze_video():
    # Gemini API call
    pass

result = await handler.execute_with_retry(
    video_id='video_123',
    operation=analyze_video,
    operation_name='gemini_analysis'
)

if result['success']:
    print(f"Succeeded after {result['retry_count']} retries")
else:
    print(f"Failed: {result['error']}")
```

---

## Frontend UI

### 1. Batch Analysis Queue Page

**Route**: `/queue`

**File**: `frontend/app/queue/page.tsx`

**Features**:
- ✅ GCS 영상 목록 표시
- ✅ 다중 선택 체크박스
- ✅ 상태 필터 (All/Pending/Processing/Completed/Failed)
- ✅ "미분석 영상 스캔" 버튼
- ✅ "선택 영상 분석" 버튼

**Screenshot** (Mockup):
```
┌─────────────────────────────────────────────────────┐
│ 배치 분석 큐                                         │
│                                                     │
│ [미분석 영상 스캔]  [선택 영상 분석 (3)]            │
│                                                     │
│ [All] [Pending] [Processing] [Completed] [Failed]   │
│                                                     │
│ ┌─────────────────────────────────────────────┐   │
│ │ ☑ video1.mp4              [Pending] 2.5GB   │   │
│ │ ☑ video2.mp4              [Processing] 1.8GB│   │
│ │ ☐ video3.mp4              [Completed] 3.1GB │   │
│ └─────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────┘
```

---

### 2. Dashboard Page

**Route**: `/dashboard`

**File**: `frontend/app/dashboard/page.tsx`

**Features**:
- ✅ 통계 카드 (Total/Completed/Pending/Failed)
- ✅ 완료율 Progress Bar
- ✅ 최근 활동 타임라인
- ✅ 실패 영상 재시도 버튼
- ✅ 10초 자동 새로고침

**Screenshot** (Mockup):
```
┌─────────────────────────────────────────────────────┐
│ 대시보드                          [새로고침]        │
│                                                     │
│ ┌───────┐ ┌───────┐ ┌───────┐ ┌───────┐          │
│ │ 전체  │ │ 완료  │ │ 대기  │ │ 실패  │          │
│ │  100  │ │  75   │ │  20   │ │   5   │          │
│ └───────┘ └───────┘ └───────┘ └───────┘          │
│                                                     │
│ 완료율: 75%                                        │
│ ████████████████░░░░ 75/100                       │
│                                                     │
│ 최근 활동:                                         │
│ ✓ 75개 영상 분석 완료   2025-01-18 14:30         │
│ ⚠ 5개 영상 분석 실패    2025-01-18 14:25         │
│                                                     │
│ 실패한 영상:                                       │
│ video_failed.mp4   [재시도]                       │
└─────────────────────────────────────────────────────┘
```

---

## API Reference

### Queue Management Endpoints

#### 1. Scan Unanalyzed Videos

```http
GET /api/queue/scan?prefix=wsop_2024/
```

**Response**:
```json
{
  "unanalyzed_count": 10,
  "unanalyzed_videos": [
    "gs://wsop-archive-raw/video1.mp4",
    "gs://wsop-archive-raw/video2.mp4"
  ],
  "message": "Found 10 unanalyzed videos"
}
```

---

#### 2. Queue Batch Analysis

```http
POST /api/queue/batch
Content-Type: application/json

{
  "gcs_uris": [
    "gs://wsop-archive-raw/video1.mp4",
    "gs://wsop-archive-raw/video2.mp4"
  ],
  "tournament_id": "wsop_2024",
  "priority": 0
}
```

**Response**:
```json
{
  "batch_id": "batch_20250118_143000",
  "total_videos": 2,
  "message": "Batch analysis created: batch_20250118_143000"
}
```

---

#### 3. Get Queue Status

```http
GET /api/queue/status
```

**Response**:
```json
{
  "pending": 10,
  "processing": 2,
  "completed": 50,
  "failed": 3,
  "total": 65
}
```

---

#### 4. Retry Failed Video

```http
POST /api/queue/retry/{video_id}
```

**Response**:
```json
{
  "success": true,
  "video_id": "video_abc123",
  "message": "Video video_abc123 reset to pending for retry"
}
```

---

#### 5. Get Queue Statistics

```http
GET /api/queue/stats
```

**Response**:
```json
{
  "total_videos": 100,
  "completed_videos": 75,
  "pending_videos": 20,
  "failed_videos": 5,
  "completion_rate": 75.0,
  "retry_stats": {}
}
```

---

## Automation

### Auto-Scan Script

**File**: `scripts/auto_scan_and_analyze.py`

**Purpose**: 30분마다 GCS 스캔 → 미분석 영상 자동 배치 분석

**Usage**:

```bash
# Run with default 30-minute interval
python scripts/auto_scan_and_analyze.py

# Custom interval (e.g., 10 minutes)
python scripts/auto_scan_and_analyze.py --interval 10

# Run once and exit (for testing)
python scripts/auto_scan_and_analyze.py --once
```

**Output**:
```
2025-01-18 14:30:00 - [AutoScan] Starting auto-scan service (interval: 30 minutes)
2025-01-18 14:30:01 - [Scan #1] Starting auto-scan...
2025-01-18 14:30:05 - [Scan] Found 10 unanalyzed videos. Queueing batch analysis...
2025-01-18 14:30:10 - [Scan] Batch created: batch_20250118_143000 (10 videos)
2025-01-18 14:30:10 - [Stats] Total scans: 1, Total videos queued: 10
```

**Logging**:
- Console output (INFO level)
- File output (`auto_scan.log`)

---

## Usage Examples

### Example 1: Manual Batch Analysis

```bash
# 1. Start backend API server
python -m uvicorn backend.api.main:app --reload --port 8000

# 2. Open browser → http://localhost:3006/queue

# 3. Click "미분석 영상 스캔" button

# 4. Select videos with checkboxes

# 5. Click "선택 영상 분석 (N)" button

# 6. Navigate to /dashboard to monitor progress
```

---

### Example 2: Auto-Scan Automation

```bash
# 1. Start backend API server (Terminal 1)
python -m uvicorn backend.api.main:app --reload --port 8000

# 2. Start auto-scan service (Terminal 2)
python scripts/auto_scan_and_analyze.py --interval 30

# 3. Open dashboard → http://localhost:3006/dashboard

# 4. Watch real-time statistics update every 10 seconds
```

---

### Example 3: Retry Failed Videos

```bash
# 1. Go to Dashboard → http://localhost:3006/dashboard

# 2. Scroll to "실패한 영상" section

# 3. Click [재시도] button for failed video

# 4. Video status changes: failed → pending

# 5. Backend RetryHandler automatically retries with exponential backoff
```

---

## Troubleshooting

### Issue 1: "GCS에 영상이 없습니다"

**Cause**: GCS 버킷이 비어있거나 GCP 인증 실패

**Solution**:
```bash
# Check GCP credentials
echo $GOOGLE_APPLICATION_CREDENTIALS

# Verify bucket access
gsutil ls gs://wsop-archive-raw/

# Upload test video
gsutil cp test_video.mp4 gs://wsop-archive-raw/
```

---

### Issue 2: "Batch analysis failed"

**Cause**: Firestore 연결 실패 or Gemini API 오류

**Solution**:
```bash
# Check Firestore connection
python scripts/check_firestore_setup.py

# Check Gemini API key
echo $GEMINI_API_KEY

# Check backend logs
tail -f logs/uvicorn.log
```

---

### Issue 3: Auto-Scan 실행 안 됨

**Cause**: schedule 라이브러리 미설치

**Solution**:
```bash
# Install schedule
pip install schedule==1.2.2

# Verify installation
python -c "import schedule; print('OK')"

# Run with --once to test
python scripts/auto_scan_and_analyze.py --once
```

---

## Performance

### Benchmarks

| Metric | Value |
|--------|-------|
| Scan 100 videos | ~5 seconds |
| Create batch (10 videos) | ~2 seconds |
| Retry logic overhead | ~10ms per retry |
| Dashboard load time | ~120ms |
| Queue page load time | ~150ms |

### Optimization Tips

1. **Batch Size**: 10-50 영상 권장 (너무 크면 timeout)
2. **Priority**: 중요한 영상은 `priority: 10` 설정
3. **Retry Count**: MAX_RETRIES = 3 (변경 시 `retry_handler.py` 수정)
4. **Auto-Scan Interval**: 30분 권장 (비용 vs 실시간성 trade-off)

---

## Conclusion

GCS Video Management System provides a complete workflow for automatic video scanning, batch processing, and retry handling. Use the dashboard for real-time monitoring and the auto-scan service for hands-off automation.

**Next Steps**:
- Enable auto-scan in production (`systemd` or `supervisord`)
- Set up Firestore indexes for query performance
- Configure GCS lifecycle policies (archive after 30 days)
- Integrate with alerting system (email/Slack notifications)

---

**Version History**:
- v1.0.0 (2025-01-18): Initial release (PRD-0002 Week 3)
