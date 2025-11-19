# Firestore Validation Scripts

## Overview

This directory contains validation scripts for the Phase 1.3 Dual-write Firestore integration.

## Files

### 1. `validate_firestore_consistency.py`

Main validation script that checks data consistency between in-memory and Firestore storage.

**Features**:
- Validates 5 types of data consistency
- CLI interface with --all and --job options
- JSON report export
- Detailed error reporting with severity levels

**Usage**:
```bash
# Validate all jobs
python scripts/validate_firestore_consistency.py --all

# Validate specific job
python scripts/validate_firestore_consistency.py --job job_abc123

# Export JSON report
python scripts/validate_firestore_consistency.py --all --output report.json
```

### 2. `validate-phase-1.5.sh`

Bash wrapper for CI/CD integration.

**Features**:
- Environment validation
- Dependency checks
- Color-coded output
- Proper exit codes

**Usage**:
```bash
bash scripts/validate-phase-1.5.sh
```

### 3. `test_validation_script.py`

Test data generator for validation script.

**Features**:
- Creates sample job with 3 hands
- Writes to both in-memory and Firestore
- Provides test job ID for validation

**Usage**:
```bash
python scripts/test_validation_script.py
```

## Quick Start

### Setup

1. **Enable Firestore** in `.env`:
   ```bash
   ENABLE_FIRESTORE=true
   FIREBASE_CREDENTIALS_PATH=/path/to/firebase-creds.json
   ```

2. **Install dependencies**:
   ```bash
   pip install firebase-admin pydantic
   ```

### Testing

1. **Create test data**:
   ```bash
   python scripts/test_validation_script.py
   ```

2. **Run validation**:
   ```bash
   python scripts/validate_firestore_consistency.py --all
   ```

3. **Expected output**:
   ```
   ===== Firestore Consistency Report =====
   Total Jobs: 1
   Checked: 1
   Passed: 1
   Failed: 0

   [PASS] job_xyz123: All data consistent

   Consistency Rate: 100%
   ========================================
   ```

## Validation Checks

| Check | Severity | Description |
|-------|----------|-------------|
| Video document exists | ERROR | Video doc must exist in Firestore |
| Status matches | ERROR | Job status must match Firestore status |
| Progress matches | WARNING | Progress % must be within 0.1% tolerance |
| Hands count matches | ERROR | Number of hands must be identical |
| Hand data integrity | ERROR/WARNING | Sample of 3 hands validated for field-level consistency |

## Exit Codes

| Code | Meaning | Action |
|------|---------|--------|
| 0 | All validations passed | Continue with deployment |
| 1 | Validation failures detected | Fix data inconsistencies |
| 2 | Firestore not enabled | Enable Firestore or skip validation |
| 3 | Script execution error | Check environment and dependencies |

## Integration

### GitHub Actions

```yaml
- name: Validate Firestore consistency
  run: bash scripts/validate-phase-1.5.sh
```

### Pre-commit Hook

```bash
#!/bin/bash
# .git/hooks/pre-commit

if [ "$ENABLE_FIRESTORE" = "true" ]; then
    python scripts/validate_firestore_consistency.py --all || {
        echo "Firestore validation failed. Aborting commit."
        exit 1
    }
fi
```

## Troubleshooting

See [FIRESTORE_VALIDATION_GUIDE.md](../docs/FIRESTORE_VALIDATION_GUIDE.md) for detailed troubleshooting steps.

### Common Issues

1. **"Firestore Not Enabled"** → Check `.env` file
2. **"Video document missing"** → Check Firestore write logs
3. **"Hands count mismatch"** → Check batch save operation logs
4. **"Status mismatch"** → Verify status mapping

## Performance

- Single job: ~200ms
- 10 jobs: ~500ms
- 100 jobs: ~5s

## Documentation

- [Firestore Validation Guide](../docs/FIRESTORE_VALIDATION_GUIDE.md) - Comprehensive documentation
- [Job Service API](../backend/api/services/job_service.py) - In-memory storage
- [Firestore Service API](../backend/api/services/firestore_service.py) - Firestore operations

## Version

**v1.0.0** (2025-11-19)
- Initial implementation
- Phase 1.3 Dual-write validation
