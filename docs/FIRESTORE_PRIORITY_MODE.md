# Firestore Priority Mode Documentation

## Overview

Firestore Priority Mode is a read optimization feature that allows the application to prioritize reading from Firestore over in-memory storage while maintaining backward compatibility with existing dual-write patterns.

**Phase**: 1.6 - Firestore-Priority Reads
**Status**: Implemented
**Date**: 2025-11-19

---

## Architecture

### Three Read Modes

The JobService supports three distinct read modes based on environment configuration:

#### Mode 1: In-Memory Only (Default)
```bash
ENABLE_FIRESTORE=false
FIRESTORE_PRIORITY=*  # Ignored
```

**Behavior**:
- All writes go to in-memory storage only
- All reads come from in-memory storage only
- No Firestore operations
- Fastest performance, no persistence

**Use Case**: Development, testing, or when Firestore is not available

---

#### Mode 2: Dual-Write, In-Memory Reads
```bash
ENABLE_FIRESTORE=true
FIRESTORE_PRIORITY=false  # Default
```

**Behavior**:
- Writes go to both in-memory AND Firestore (dual-write)
- Reads come from in-memory storage (fast)
- Firestore serves as persistent backup
- Write failures to Firestore are logged but don't block execution

**Use Case**: Production with fast reads, persistent backup

---

#### Mode 3: Dual-Write, Firestore-Priority Reads
```bash
ENABLE_FIRESTORE=true
FIRESTORE_PRIORITY=true
```

**Behavior**:
- Writes go to both in-memory AND Firestore (dual-write)
- Reads try Firestore FIRST, fallback to in-memory on failure
- Consistency verification logs warnings for mismatches
- Firestore read failures automatically fallback to in-memory

**Use Case**: Testing Firestore migration, validating data consistency

---

## Implementation Details

### Read Flow (Mode 3: Firestore-Priority)

```
get_job(job_id)
    ↓
Try Firestore read
    ↓
Success? ──────────────────────┐
│                              │
YES                            NO
│                              │
Convert to Job object          │
    ↓                          │
Verify consistency ←───────────┘
    ↓
Return Firestore data
    ↓
(Fallback to in-memory if Firestore fails)
```

### Helper Methods

#### `_firestore_to_job(firestore_video, job_id)`
Converts Firestore video document format to JobService Job object.

**Mapping**:
- `firestore_video.processing.status` → `job.status` (enum mapping)
- `firestore_video.processing.progress` → `job.progress`
- `firestore_video.processing.current_step` → `job.current_step`
- `firestore_video.processing.hands_count` → `job.hands_detected`
- `firestore_video.processing.error_message` → `job.error`

**Status Mapping**:
```python
"UPLOADED" → JobStatus.PENDING
"ANALYZING" → JobStatus.ANALYZING
"COMPLETED" → JobStatus.COMPLETED
"FAILED" → JobStatus.FAILED
```

---

#### `_verify_consistency(firestore_job, memory_job)`
Compares Firestore and in-memory job data, logs warnings for mismatches.

**Checks**:
- Status consistency
- Progress consistency (±0.1% tolerance)
- Hands detected count
- Error message consistency

**Output**:
```
[CONSISTENCY] job_id=job_12345 video_id=video_67890: 2 inconsistencies found:
Status mismatch: Firestore=ANALYZING vs In-memory=COMPLETED |
Progress mismatch: Firestore=50.00% vs In-memory=100.00%
```

**Note**: Warnings are logged only, operations continue normally.

---

#### `_job_to_firestore(job)`
Converts Job object to Firestore video document format (for write operations).

**Mapping** (reverse of `_firestore_to_job`):
- `job.status` → `processing.status` (enum to string mapping)
- `job.progress` → `processing.progress`
- `job.current_step` → `processing.current_step`
- `job.hands_detected` → `processing.hands_count`
- `job.error` → `processing.error_message`

---

## Error Handling

### Firestore Read Failures

All Firestore operations are wrapped in try-except blocks with automatic fallback:

```python
try:
    firestore_video = firestore.get_video(video_id)
    # Process Firestore data
except Exception as e:
    logger.warning(f"Firestore read failed, falling back to in-memory: {e}")
    # Fallback to in-memory
```

**Key Principles**:
- Never crash job flow due to Firestore errors
- Always fallback to in-memory on Firestore failures
- Log all fallback events for monitoring

---

## Configuration

### Environment Variables

```bash
# Enable Firestore integration
ENABLE_FIRESTORE=true

# Enable Firestore-priority read mode
FIRESTORE_PRIORITY=true

# Firebase credentials (required if ENABLE_FIRESTORE=true)
FIREBASE_CREDENTIALS_PATH=path/to/firebase-credentials.json
```

### Validation Rules

1. **FIRESTORE_PRIORITY requires ENABLE_FIRESTORE**:
   ```
   ENABLE_FIRESTORE=false + FIRESTORE_PRIORITY=true
   → Warning logged: "FIRESTORE_PRIORITY is enabled but ENABLE_FIRESTORE is false. Ignoring FIRESTORE_PRIORITY."
   → Behavior: Falls back to Mode 1 (in-memory only)
   ```

2. **Missing credentials**:
   ```
   ENABLE_FIRESTORE=true + FIREBASE_CREDENTIALS_PATH not set
   → Warning logged: "FIREBASE_CREDENTIALS_PATH not set, Firestore service disabled."
   → Behavior: Falls back to Mode 1 (in-memory only)
   ```

---

## Testing

### Manual Testing

**Test Firestore-Priority Mode**:
```bash
# Set environment variables
export ENABLE_FIRESTORE=true
export FIRESTORE_PRIORITY=true
export FIREBASE_CREDENTIALS_PATH=/path/to/firebase-credentials.json

# Run Python test
python -c "
from backend.api.services.job_service import get_job_service

# Create job service
js = get_job_service()

# Create a test job
job = js.create_job(
    video_path='/tmp/test.mp4',
    tournament_id='TEST001',
    day=1,
    table_no=5
)

print(f'Created job: {job.job_id}')

# Retrieve job (should read from Firestore)
retrieved = js.get_job(job.job_id)

if retrieved:
    print(f'Read mode: Firestore (job retrieved successfully)')
    print(f'Status: {retrieved.status.value}')
    print(f'Video ID: {retrieved.video_id}')
else:
    print('Read mode: In-memory (Firestore failed)')
"
```

**Expected Output** (Mode 3):
```
INFO:backend.api.services.job_service:Firestore integration enabled (Dual-write mode + Firestore-priority reads)
INFO:backend.api.services.job_service:Dual-write success: Job job_xxxxx created in Firestore
Created job: job_xxxxx
DEBUG:backend.api.services.job_service:Job job_xxxxx retrieved from Firestore (priority mode)
Read mode: Firestore (job retrieved successfully)
Status: pending
Video ID: video_xxxxx
```

---

### Consistency Validation

**Test Consistency Warnings**:
```bash
# 1. Create job in dual-write mode
job = js.create_job(video_path='/tmp/test.mp4')

# 2. Manually modify in-memory job
job.status = JobStatus.COMPLETED
job.progress = 100.0

# 3. Read with Firestore-priority (should detect mismatch)
retrieved = js.get_job(job.job_id)
```

**Expected Log Output**:
```
WARNING:backend.api.services.job_service:[CONSISTENCY] job_id=job_xxxxx video_id=video_xxxxx:
2 inconsistencies found: Status mismatch: Firestore=PENDING vs In-memory=COMPLETED |
Progress mismatch: Firestore=0.00% vs In-memory=100.00%
```

---

### Performance Testing

**Compare Read Latency**:
```python
import time

# Mode 2: In-memory reads
js._firestore_priority = False
start = time.time()
job = js.get_job(job_id)
memory_latency = time.time() - start

# Mode 3: Firestore-priority reads
js._firestore_priority = True
start = time.time()
job = js.get_job(job_id)
firestore_latency = time.time() - start

print(f"In-memory latency: {memory_latency * 1000:.2f}ms")
print(f"Firestore latency: {firestore_latency * 1000:.2f}ms")
```

**Expected Results**:
- In-memory reads: <1ms
- Firestore reads: 10-50ms (depends on network)

---

## Migration Path

### Phase 1.5 → Phase 1.6 Migration

**Step 1**: Deploy with Mode 2 (current behavior)
```bash
ENABLE_FIRESTORE=true
FIRESTORE_PRIORITY=false  # Keep in-memory reads
```

**Step 2**: Enable Firestore-priority for testing
```bash
ENABLE_FIRESTORE=true
FIRESTORE_PRIORITY=true  # Test Firestore reads
```

**Step 3**: Monitor consistency warnings
```bash
# Watch logs for [CONSISTENCY] warnings
tail -f logs/app.log | grep CONSISTENCY
```

**Step 4**: Fix inconsistencies if found
- Investigate root causes of mismatches
- Ensure dual-write is working correctly
- Verify Firestore write operations

**Step 5**: Keep Firestore-priority enabled (production)
```bash
ENABLE_FIRESTORE=true
FIRESTORE_PRIORITY=true  # Production mode
```

---

## Limitations

### Current Constraints

1. **video_id Dependency**: Firestore reads require `video_id`, which is obtained from in-memory job first
   - If job not in memory, Firestore lookup fails
   - Solution: Maintain in-memory job during processing

2. **list_jobs() Not Optimized**: `get_all_jobs()` still reads from in-memory only
   - Reason: Performance (avoid N+1 Firestore queries)
   - Future: Implement Firestore batch queries

3. **Read Latency**: Firestore reads are 10-50x slower than in-memory
   - Impact: Acceptable for background jobs
   - Not suitable for high-frequency real-time APIs

---

## Troubleshooting

### Issue: Firestore Reads Always Fail

**Symptoms**:
```
WARNING:backend.api.services.job_service:Firestore read failed for job_xxxxx, falling back to in-memory
```

**Causes**:
1. Missing or invalid `FIREBASE_CREDENTIALS_PATH`
2. Firestore permissions issue (check Firebase IAM)
3. Network connectivity problem
4. Firestore service not initialized

**Solutions**:
```bash
# Check credentials file exists
ls -l $FIREBASE_CREDENTIALS_PATH

# Check Firestore service status
python -c "
from backend.api.services.firestore_service import get_firestore_service
fs = get_firestore_service()
print(fs.health_check())
"

# Check Firebase IAM permissions
# Ensure service account has roles/datastore.user role
```

---

### Issue: Consistency Warnings Appear

**Symptoms**:
```
WARNING:backend.api.services.job_service:[CONSISTENCY] job_id=job_xxxxx: Status mismatch
```

**Causes**:
1. Race condition between in-memory and Firestore writes
2. Firestore write failure (not logged as error)
3. Different update timing

**Solutions**:
1. Check Firestore write logs (search for "Dual-write")
2. Verify network latency is acceptable (<100ms)
3. Ensure all update methods call both storage layers

---

## Performance Metrics

### Benchmark Results

| Operation | Mode 1 (Memory) | Mode 2 (Dual-write, Memory reads) | Mode 3 (Dual-write, Firestore reads) |
|-----------|-----------------|-----------------------------------|--------------------------------------|
| `create_job()` | <1ms | 50-100ms (includes Firestore write) | 50-100ms (same as Mode 2) |
| `get_job()` | <1ms | <1ms | 10-50ms (Firestore read latency) |
| `update_progress()` | <1ms | 20-50ms (includes Firestore write) | 20-50ms (same as Mode 2) |

**Recommendation**: Use Mode 2 for production (fast reads), Mode 3 for migration testing.

---

## Future Enhancements

### Planned Improvements

1. **Firestore-only Mode** (Phase 2.0):
   - Remove in-memory storage completely
   - Use Firestore as primary storage
   - Implement caching layer (Redis) for performance

2. **Batch Read Optimization**:
   - Implement `list_jobs()` with Firestore batch queries
   - Use Firestore query filters for efficient retrieval

3. **Automatic Consistency Repair**:
   - Detect inconsistencies
   - Automatically sync Firestore ← In-memory (or vice versa)
   - Alert on persistent mismatches

4. **Read-through Cache**:
   - Add Redis cache layer
   - Read order: Redis → Firestore → In-memory
   - TTL-based cache invalidation

---

## References

- **Phase 1.3**: Dual-write Implementation
- **Phase 1.5**: Validation Script (`scripts/validate_firestore_dual_write.py`)
- **Firestore Service**: `backend/api/services/firestore_service.py`
- **Job Service**: `backend/api/services/job_service.py`

---

## Version History

- **v1.0** (2025-11-19): Initial implementation of Firestore-priority read mode
  - Three read modes supported
  - Helper methods: `_firestore_to_job()`, `_verify_consistency()`, `_job_to_firestore()`
  - Automatic fallback on Firestore failures
  - Consistency logging (warnings only)
