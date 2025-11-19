# Firestore Consistency Validation Guide

## Overview

The Firestore validation script ensures data consistency between in-memory job storage and Firestore database as part of the Phase 1.3 Dual-write Pattern implementation.

## Purpose

In the Dual-write pattern:
- **In-memory storage**: Primary data source for fast reads
- **Firestore**: Persistent backup for durability

This validation script detects inconsistencies between these two data stores.

## Validation Checks

The script performs 5 types of consistency checks:

### 1. Video Document Existence
- **Check**: Video document exists in Firestore for every in-memory job
- **Severity**: ERROR
- **Impact**: Critical - missing video means no data persistence

### 2. Status Matching
- **Check**: Job status in-memory matches Firestore processing status
- **Severity**: ERROR
- **Status Mapping**:
  ```
  PENDING/UPLOADING → UPLOADED (Firestore)
  ANALYZING/REFINING → ANALYZING (Firestore)
  COMPLETED → COMPLETED
  FAILED → FAILED
  ```

### 3. Progress Matching
- **Check**: Progress percentage matches between in-memory and Firestore
- **Tolerance**: 0.1% deviation allowed
- **Severity**: WARNING
- **Impact**: May indicate delayed Firestore write

### 4. Hands Count Matching
- **Check**: Number of hands in-memory equals hands in Firestore collection
- **Severity**: ERROR
- **Scope**: Only checked for COMPLETED jobs
- **Impact**: Critical - missing hands means incomplete data

### 5. Hand Data Integrity
- **Check**: Random sample of 3 hands validated for field-level consistency
- **Fields Validated**:
  - Timeline (start_sec, end_sec)
  - Board cards
  - Winner
  - Players count
- **Severity**: ERROR for data mismatches, WARNING for minor deviations
- **Sampling**: Random 3 hands (or all if < 3 total)

## Usage

### Validate All Jobs

```bash
python scripts/validate_firestore_consistency.py --all
```

**Output Example**:
```
===== Firestore Consistency Report =====
Total Jobs: 5
Checked: 5
Passed: 4
Failed: 1

[PASS] job_001: All data consistent
[PASS] job_002: All data consistent
[FAIL] job_003: 2 issue(s) found
       [ERROR] hands_count_mismatch: in-memory=10 vs Firestore=8
       [WARNING] progress_mismatch: in-memory=100.0% vs Firestore=95.0%
[PASS] job_004: All data consistent
[PASS] job_005: All data consistent

Consistency Rate: 80%
========================================
```

### Validate Specific Job

```bash
python scripts/validate_firestore_consistency.py --job job_abc123
```

### Generate JSON Report

```bash
python scripts/validate_firestore_consistency.py --all --output report.json
```

**JSON Structure**:
```json
{
  "total_jobs": 5,
  "checked": 5,
  "passed": 4,
  "failed": 1,
  "consistency_rate": 80.0,
  "results": [
    {
      "job_id": "job_abc123",
      "video_id": "video_xyz789",
      "passed": false,
      "issues": [
        {
          "severity": "ERROR",
          "category": "hands_count_mismatch",
          "message": "Hands count mismatch: in-memory=10 vs Firestore=8"
        }
      ]
    }
  ],
  "timestamp": "2025-11-19T10:30:00Z"
}
```

## CI/CD Integration

Use the bash wrapper for automated validation:

```bash
bash scripts/validate-phase-1.5.sh
```

**Features**:
- Environment validation (.env, credentials)
- Python dependency checks
- Color-coded output
- Exit codes for CI/CD integration

**Exit Codes**:
- `0`: All validations passed
- `1`: Validation failures detected
- `2`: Firestore not enabled
- `3`: Script execution error

### GitHub Actions Example

```yaml
name: Validate Firestore Consistency

on:
  pull_request:
    branches: [main]
  push:
    branches: [main]

jobs:
  validate-firestore:
    runs-on: ubuntu-latest

    steps:
      - uses: actions/checkout@v3

      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.12'

      - name: Install dependencies
        run: |
          pip install -r requirements.txt

      - name: Set up credentials
        env:
          FIREBASE_CREDENTIALS: ${{ secrets.FIREBASE_CREDENTIALS }}
        run: |
          echo "$FIREBASE_CREDENTIALS" > firebase-creds.json
          echo "FIREBASE_CREDENTIALS_PATH=firebase-creds.json" >> .env
          echo "ENABLE_FIRESTORE=true" >> .env

      - name: Validate Firestore consistency
        run: bash scripts/validate-phase-1.5.sh
```

## Testing

### 1. Create Test Data

```bash
python scripts/test_validation_script.py
```

This creates a test job with 3 sample hands and writes to both in-memory and Firestore.

### 2. Run Validation

```bash
python scripts/validate_firestore_consistency.py --all
```

### 3. Expected Output

If Firestore is properly configured and Dual-write is working:
```
[PASS] job_test123 (video_test456): All data consistent
```

## Troubleshooting

### Issue: "Firestore Not Enabled"

**Cause**: `ENABLE_FIRESTORE` not set to `true` or missing credentials

**Solution**:
1. Check `.env` file:
   ```bash
   ENABLE_FIRESTORE=true
   FIREBASE_CREDENTIALS_PATH=/path/to/firebase-creds.json
   ```

2. Verify credentials file exists:
   ```bash
   ls -la /path/to/firebase-creds.json
   ```

### Issue: "Video document missing in Firestore"

**Cause**: Dual-write failed during job creation

**Debug Steps**:
1. Check logs for Firestore errors:
   ```bash
   grep "Dual-write failed" backend.log
   ```

2. Verify Firebase credentials are valid

3. Check Firestore rules allow writes

4. Test Firestore connection:
   ```python
   from backend.api.services.firestore_service import get_firestore_service
   fs = get_firestore_service()
   print(fs.health_check())
   ```

### Issue: "Hands count mismatch"

**Cause**: Batch save operation failed partially

**Debug Steps**:
1. Check logs during job completion:
   ```bash
   grep "batch_save_hands" backend.log
   ```

2. Verify Firestore batch write limits (500 docs/batch)

3. Check for network interruptions during batch save

4. Manually query Firestore hands:
   ```python
   from backend.api.services.firestore_service import get_firestore_service
   fs = get_firestore_service()
   hands = fs.get_hands_by_video("video_xyz789")
   print(f"Firestore has {len(hands)} hands")
   ```

### Issue: "Status mismatch"

**Cause**: Race condition or delayed Firestore write

**Debug Steps**:
1. Check job status update logs

2. Verify status mapping is correct (see Status Matching section)

3. Re-run validation after a few seconds (Firestore may be eventually consistent)

## Performance

### Script Performance

- **Single job validation**: ~200ms (1 video + 3 hands sampled)
- **All jobs validation**: ~500ms per 10 jobs
- **Bottleneck**: Firestore read latency (~50-100ms per query)

### Optimization Tips

1. **Parallel validation** (future enhancement):
   ```python
   # Use asyncio for concurrent Firestore queries
   results = await asyncio.gather(*[validate_job(jid) for jid in job_ids])
   ```

2. **Caching** (for repeated runs):
   ```python
   # Cache Firestore video docs to avoid repeated reads
   video_cache = {}
   ```

3. **Sampling** (for large datasets):
   ```python
   # Validate random 10% of jobs instead of all
   sample_jobs = random.sample(all_jobs, k=len(all_jobs) // 10)
   ```

## Best Practices

1. **Run before PR merge**: Ensure Firestore consistency before deploying

2. **Monitor consistency rate**: Track trends over time
   ```bash
   # Log consistency rate to monitoring system
   python scripts/validate_firestore_consistency.py --all --output report.json
   cat report.json | jq '.consistency_rate'
   ```

3. **Alert on failures**: Set up alerts for consistency rate < 95%

4. **Automated fixes**: For common issues, implement auto-repair:
   ```python
   if issue.category == "hands_count_mismatch":
       # Re-sync hands from in-memory to Firestore
       firestore.batch_save_hands(video_id, job.hands)
   ```

## Related Documentation

- [Phase 1.3 Dual-write Implementation](../tasks/0001-tasks-poker-video-analyzer.md)
- [Firestore Service API](../backend/api/services/firestore_service.py)
- [Job Service API](../backend/api/services/job_service.py)
- [GitHub Workflow Setup](../.github/workflows/validate-phase.yml)

## Version History

- **v1.0.0** (2025-11-19): Initial implementation
  - 5 validation checks
  - CLI interface with --all and --job options
  - JSON report output
  - Bash wrapper for CI/CD
  - Test data generator
