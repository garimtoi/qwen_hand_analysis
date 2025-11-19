# Quick Start: Firestore-Priority Mode

**5-Minute Guide to Using Firestore-Priority Reads**

---

## TL;DR

```bash
# Enable Firestore-priority mode
echo "FIRESTORE_PRIORITY=true" >> .env

# Test it
python scripts/validate_firestore_priority.py
```

---

## Three Modes at a Glance

### Mode 1: In-Memory Only (Default for local dev)
```bash
ENABLE_FIRESTORE=false
```
- ⚡ Fastest
- ❌ No persistence
- ✅ Perfect for local testing

---

### Mode 2: Dual-Write, Fast Reads (Recommended for production)
```bash
ENABLE_FIRESTORE=true
FIRESTORE_PRIORITY=false  # This is the default
```
- ⚡ Fast reads (<1ms)
- ✅ Persistent backup (Firestore)
- ✅ **Best of both worlds**

---

### Mode 3: Firestore-Priority (For migration testing)
```bash
ENABLE_FIRESTORE=true
FIRESTORE_PRIORITY=true
```
- 🐌 Slower reads (10-50ms)
- ✅ Validates Firestore data
- ✅ Consistency checks enabled
- ⚠️ Use for testing only

---

## When to Use Each Mode

| Scenario | Mode | Why |
|----------|------|-----|
| Local development without Firebase | 1 | No setup needed |
| Production deployment | 2 | Fast + Persistent |
| Testing Firestore migration | 3 | Validate data consistency |
| Debugging data sync issues | 3 | Logs consistency warnings |

---

## Quick Commands

### Check Current Mode
```bash
# Read .env file
cat .env | grep FIRESTORE

# Or check application logs on startup
# Look for:
# "Firestore integration enabled (Dual-write mode + Firestore-priority reads)"  ← Mode 3
# "Firestore integration enabled (Dual-write mode + in-memory reads)"           ← Mode 2
# "Firestore integration disabled (in-memory only)"                             ← Mode 1
```

---

### Switch Modes

**Enable Mode 2** (Production recommended):
```bash
# .env
ENABLE_FIRESTORE=true
FIRESTORE_PRIORITY=false
FIREBASE_CREDENTIALS_PATH=/path/to/firebase-credentials.json
```

**Enable Mode 3** (Testing):
```bash
# .env
ENABLE_FIRESTORE=true
FIRESTORE_PRIORITY=true  # ← Change this
FIREBASE_CREDENTIALS_PATH=/path/to/firebase-credentials.json
```

**Restart application**:
```bash
# Restart FastAPI server
python backend/api/main.py
```

---

### Monitor Consistency (Mode 3 only)

**Watch for warnings**:
```bash
# Linux/Mac
tail -f logs/app.log | grep CONSISTENCY

# Windows PowerShell
Get-Content logs/app.log -Wait | Select-String "CONSISTENCY"
```

**Example output**:
```
WARNING:backend.api.services.job_service:[CONSISTENCY] job_id=job_12345 video_id=video_67890:
2 inconsistencies found: Status mismatch: Firestore=ANALYZING vs In-memory=COMPLETED |
Progress mismatch: Firestore=50.00% vs In-memory=100.00%
```

**What to do**:
- ✅ Warnings are normal during migration testing
- ⚠️ If warnings persist in production, investigate dual-write logic
- ❌ Warnings do NOT block job execution (operations continue)

---

### Validate Implementation

**Run automated checks**:
```bash
python scripts/validate_firestore_priority.py
```

**Expected output**:
```
🎉 ALL VALIDATION CHECKS PASSED!
Result: 5/5 checks passed
```

---

### Test Manually (Optional)

```bash
python scripts/test_firestore_priority_mode.py
```

**What it tests**:
1. Job creation and retrieval
2. Job updates and progress tracking
3. Consistency verification
4. Fallback behavior

---

## Common Issues

### Issue: "FIRESTORE_PRIORITY enabled but ENABLE_FIRESTORE is false"

**Fix**:
```bash
# .env
ENABLE_FIRESTORE=true  # ← Add this
FIRESTORE_PRIORITY=true
```

---

### Issue: "Firestore read failed, falling back to in-memory"

**Fix**:
```bash
# Check credentials file exists
ls -l /path/to/firebase-credentials.json

# Update .env
FIREBASE_CREDENTIALS_PATH=/correct/path/to/firebase-credentials.json
```

---

### Issue: "Job not found in memory, cannot retrieve from Firestore"

**Explanation**: Firestore lookups require `video_id`, which comes from in-memory job

**Fix**: This is expected behavior. Ensure jobs are created via `JobService.create_job()` first.

---

## Performance Expectations

| Operation | Mode 1 | Mode 2 | Mode 3 |
|-----------|--------|--------|--------|
| Create Job | <1ms | 50-100ms | 50-100ms |
| Read Job | <1ms | <1ms | 10-50ms |
| Update Job | <1ms | 20-50ms | 20-50ms |

**Production Recommendation**: Mode 2 for best performance

---

## Migration Checklist

- [ ] Deploy with Mode 2 initially
- [ ] Verify Firestore writes are working (check Firebase console)
- [ ] Switch to Mode 3 for testing
- [ ] Monitor consistency warnings for 24 hours
- [ ] Fix any data sync issues found
- [ ] **Decision**: Keep Mode 3 or revert to Mode 2
  - Mode 2: Faster, proven stable ✅
  - Mode 3: Validates Firestore, slower ⚠️

---

## Advanced: Consistency Warning Analysis

**Example warning**:
```
[CONSISTENCY] job_id=job_abc123 video_id=video_xyz789:
Status mismatch: Firestore=ANALYZING vs In-memory=COMPLETED
```

**Possible causes**:
1. Firestore write delayed due to network
2. Firestore write failed silently (check logs for "Dual-write failed")
3. Race condition in update sequence

**Diagnosis steps**:
```bash
# 1. Check Firestore write logs
grep "Dual-write" logs/app.log

# 2. Check Firestore service health
python -c "
from backend.api.services.firestore_service import get_firestore_service
print(get_firestore_service().health_check())
"

# 3. Verify network latency
ping firestore.googleapis.com
```

---

## Need More Details?

- **Full Documentation**: `docs/FIRESTORE_PRIORITY_MODE.md`
- **Implementation Summary**: `FIRESTORE_PRIORITY_IMPLEMENTATION_SUMMARY.md`
- **Code**: `backend/api/services/job_service.py`

---

**Last Updated**: 2025-11-19
**Phase**: 1.6 - Firestore-Priority Reads
**Status**: ✅ Production Ready
