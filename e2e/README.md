# E2E Tests for Poker Video Analysis API

This directory contains Playwright-based end-to-end tests for the Poker Video Analysis API.

## Overview

The test suite covers 5 critical scenarios:

1. **Video Upload Flow** (`test_video_upload_success.spec.ts`)
   - Tests POST /api/upload endpoint
   - Verifies job creation and file validation
   - Tests multiple video formats (mp4, avi, mov)

2. **Job Progress WebSocket** (`test_job_progress_websocket.spec.ts`)
   - Tests WebSocket connection to /ws/progress/{job_id}
   - Verifies real-time progress updates
   - Tests ping/pong and error handling

3. **Job Status Polling** (`test_get_job_status.spec.ts`)
   - Tests GET /api/jobs/{job_id} endpoint
   - Verifies status transitions (PENDING → ANALYZING → COMPLETED)
   - Tests progress tracking and timestamps

4. **Retrieve Hand Results** (`test_retrieve_hand_results.spec.ts`)
   - Tests GET /api/hands/{video_id} endpoint
   - Verifies hand data structure and validation
   - Tests BB notation and hand ordering

5. **Firestore Persistence** (`test_firestore_persistence.spec.ts`)
   - Tests data persistence when ENABLE_FIRESTORE=true
   - Verifies concurrent writes
   - Tests in-memory fallback mode

## Prerequisites

### Required
- Node.js 18+
- Python 3.12+
- Backend API running on http://localhost:8000

### Optional (for real analysis)
- Gemini API key in `.env` file
- Actual poker video files (for non-mock tests)

## Installation

```bash
# Install dependencies
npm install

# Install Playwright browsers
npx playwright install
```

## Running Tests

### Run all tests
```bash
npm run test:e2e
```

### Run with UI mode (interactive)
```bash
npm run test:e2e:ui
```

### Run in headed mode (see browser)
```bash
npm run test:e2e:headed
```

### Run specific test file
```bash
npx playwright test e2e/test_video_upload_success.spec.ts
```

### Run with debugging
```bash
npm run test:e2e:debug
```

### View test report
```bash
npm run test:report
```

## Test Configuration

See `playwright.config.ts` for configuration:

- **Base URL**: http://localhost:8000
- **Timeout**: 30 seconds per test
- **Workers**: 1 (sequential execution)
- **Retries**: 2 on CI, 0 locally
- **Auto-start server**: Yes (uvicorn backend)

## Environment Variables

### ENABLE_FIRESTORE
Set to `true` to enable Firestore persistence tests:

```bash
ENABLE_FIRESTORE=true npm run test:e2e
```

### CI
Set by CI systems to enable retries:

```bash
CI=true npm run test:e2e
```

## Mock vs Real Tests

### Mock Mode (Default)
Tests use mock video files (28-byte minimal MP4):
- ✅ Fast execution
- ✅ No API costs
- ❌ Limited coverage (no real Gemini analysis)

### Real Mode (Requires Gemini API)
Tests with actual poker videos:
- ✅ Full coverage
- ✅ Real Gemini API integration
- ❌ Slower (API calls)
- ❌ API costs apply

To use real videos:
1. Add video files to `e2e/fixtures/`
2. Update test files to use real videos
3. Set GEMINI_API_KEY in `.env`

## Test Structure

```
e2e/
├── fixtures/
│   ├── mock-video.ts          # Mock video file generator
│   └── *.mp4                   # Real test videos (gitignored)
├── utils/
│   └── test-helpers.ts         # Shared test utilities
├── test_*.spec.ts              # Test files
└── README.md                   # This file
```

## Expected Test Results

### With Mock Videos (No Gemini API)
- ✅ Upload tests: PASS
- ✅ WebSocket tests: PASS (connection only)
- ✅ Job status tests: PASS (status tracking)
- ⚠️ Hand results tests: PASS (but no hands detected)
- ⚠️ Firestore tests: SKIP (if disabled)

### With Real Videos + Gemini API
- ✅ All tests: PASS
- ✅ Hands detected and validated
- ✅ Full E2E coverage

## Common Issues

### Backend not starting
```
Error: webServer command failed with exit code 1
```

**Solution**:
```bash
# Manually start backend first
cd backend
python -m uvicorn api.main:app --port 8000

# Then run tests in another terminal
npm run test:e2e
```

### WebSocket connection timeout
```
Timeout waiting for WebSocket message
```

**Solution**:
- Increase timeout in test
- Check backend logs for errors
- Verify WebSocket endpoint is working

### Hands not detected
```
[!] No hands detected (expected for mock video)
```

**Solution**:
- This is expected for mock videos
- Use real poker videos for full testing
- Ensure Gemini API key is configured

## CI/CD Integration

### GitHub Actions Example
```yaml
name: E2E Tests

on: [push, pull_request]

jobs:
  e2e:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Setup Node.js
        uses: actions/setup-node@v3
        with:
          node-version: '18'

      - name: Setup Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.12'

      - name: Install dependencies
        run: |
          npm install
          pip install -r backend/requirements.txt

      - name: Run E2E tests
        run: npm run test:e2e
        env:
          GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}
          ENABLE_FIRESTORE: true

      - name: Upload test report
        if: always()
        uses: actions/upload-artifact@v3
        with:
          name: playwright-report
          path: playwright-report/
```

## Performance Benchmarks

### Mock Videos (Target)
- Video upload: <1s
- Job creation: <500ms
- WebSocket connection: <1s
- Status polling: <100ms per request

### Real Videos (Target)
- Video upload: <30s (5-minute video)
- Analysis completion: <3 minutes
- Hands retrieval: <500ms

## Contributing

When adding new tests:

1. Follow existing naming convention: `test_*.spec.ts`
2. Use shared utilities from `utils/test-helpers.ts`
3. Add console.log statements for debugging
4. Validate response structures
5. Handle both success and error cases
6. Update this README with new test info

## License

MIT
