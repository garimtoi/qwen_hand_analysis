# Troubleshooting Guide 🔧

**Purpose**: Common issues and solutions for qwen_hand_analysis project
**Last Updated**: 2025-01-20

---

## 📋 Quick Navigation

1. [Firestore Permission Issues](#1-firestore-permission-issues-403-forbidden)
2. [Frontend Routing Warnings](#2-frontend-routing-warnings-react-router)
3. [Schema Architecture Mismatch](#3-schema-architecture-mismatch)

---

## 1. Firestore Permission Issues (403 Forbidden)

### Problem

```
google.api_core.exceptions.PermissionDenied: 403 Missing or insufficient permissions
```

### Root Cause

Service account lacks proper Firestore permissions in GCP IAM.

### Quick Fix (7 Steps)

1. **GCP Console → IAM & Admin → IAM**
   ```
   https://console.cloud.google.com/iam-admin/iam?project={PROJECT_ID}
   ```

2. **Find your service account**
   ```
   Format: {SERVICE_ACCOUNT_NAME}@{PROJECT_ID}.iam.gserviceaccount.com
   Example: firebase-adminsdk-xyz@my-project.iam.gserviceaccount.com
   ```

3. **Click Edit (pencil icon)**

4. **Add Role**:
   - **Primary**: `Cloud Datastore User` (read/write access)
   - **Alternative**: `Cloud Datastore Owner` (full access)
   - **Minimal**: `Cloud Datastore Viewer` (read-only)

5. **Save**

6. **Wait 2-3 minutes** (IAM propagation delay)

7. **Verify**:
   ```bash
   python scripts/check_firestore_setup.py
   ```

### Verification Methods

**Method 1: Environment Check Script**
```bash
python scripts/check_firestore_setup.py
# Expected: ✅ All checks pass
```

**Method 2: Direct Python Test**
```python
from google.cloud import firestore
from google.oauth2 import service_account

credentials = service_account.Credentials.from_service_account_file('credentials.json')
db = firestore.Client(credentials=credentials, project='your-project-id')

# Try read
doc_ref = db.collection('test').document('test')
doc_ref.get()  # Should NOT raise PermissionDenied
```

**Method 3: GCP Console Verification**
```
Firestore Console:
https://console.cloud.google.com/firestore/databases/-default-/data/panel?project={PROJECT_ID}

If you can see data → Permissions OK
```

### Common Mistakes

❌ **Mistake 1: Firebase Rules vs IAM**
```
Firebase Security Rules ≠ IAM Permissions

Firebase Rules = Client SDK (web/mobile)
IAM Permissions = Server SDK (Python)

You need BOTH for full access
```

❌ **Mistake 2: Wrong Service Account**
```bash
# Check which account is being used
cat credentials.json | grep "client_email"

# Ensure it matches the account in GCP IAM
```

❌ **Mistake 3: Editor Role Only**
```
"Editor" role does NOT include Firestore permissions!
Must explicitly add "Cloud Datastore User"
```

### Prevention

**Add to README.md**:
```markdown
## Firestore Setup

1. Enable Firestore API
2. Create service account
3. **Grant "Cloud Datastore User" role** ⚠️
4. Download credentials.json
```

**Quick Check Checklist**:
- [ ] GCP_PROJECT_ID environment variable set
- [ ] credentials.json file exists
- [ ] Service account has Cloud Datastore User role
- [ ] IAM changes propagated (wait 2-3 min)

---

## 2. Frontend Routing Warnings (React Router)

### Problem

```
console: "No routes matched location '/search'"
console: "React Router Future Flag Warning: v7_startTransition"
```

### Root Cause

**NOT a code issue** - Build/Browser cache pollution:
- `.next` folder caches old bundles
- Browser caches old JavaScript files
- Next.js 15 uses App Router (NOT React Router)

### Quick Fix (2-5 minutes)

#### Option A: Automated Script (Recommended ⭐)

**Windows**:
```bash
cd frontend
clear-cache.bat
```

**Linux/Mac**:
```bash
cd frontend
chmod +x clear-cache.sh
./clear-cache.sh
```

**What it does**:
1. ✅ Deletes `.next` build cache
2. ⏸️ Optional: Deletes `node_modules` (5s timeout, press Ctrl+C to skip)
3. ✅ Checks for `react-router-dom` (should be empty)
4. ✅ Shows next steps

#### Option B: Manual Steps

**Step 1: Clear Next.js Cache**
```bash
cd frontend

# Windows
rmdir /s /q .next

# Linux/Mac
rm -rf .next
```

**Step 2: Clear Browser Cache**
- **Chrome/Edge**: Ctrl+Shift+Delete → "Cached images and files" → "All time"
- **Firefox**: Ctrl+Shift+Delete → "Cache"

**Step 3: Restart Dev Server**
```bash
npm run dev
```

**Step 4: Hard Refresh Browser**
- **Chrome/Edge**: Ctrl+Shift+R
- **Firefox**: Ctrl+F5

### Verification Checklist

- [ ] Console has NO React Router warnings
- [ ] Visiting `/search` shows custom 404 page
- [ ] Visiting `/nonexistent` shows custom 404 page
- [ ] All valid routes work: `/`, `/videos`, `/dashboard`, `/queue`

### If Issue Persists

#### Nuclear Reset (99% success rate)
```bash
cd frontend
rm -rf .next node_modules package-lock.json
npm install
npm run dev
```

#### Check for Hidden react-router-dom
```bash
cd frontend
npm ls | grep router
# Expected: (empty)
```

### Why This Happens

**Root Cause Analysis**:
1. **Build Cache Pollution**: `.next` folder caches build artifacts
2. **Browser Cache Mismatch**: Old JavaScript bundles served from cache
3. **Development Mode Quirks**: Next.js dev mode aggressive caching

**Why react-router-dom warnings appear**:
- Some bundlers scan ALL node_modules (including transitive deps)
- Vite/Webpack may pre-bundle optional peer dependencies
- Browser console shows warnings from cached bundles

**Solution**: Clear caches to force fresh build

### Prevention Tips

**1. Add npm script**:
```json
{
  "scripts": {
    "dev": "next dev",
    "clean": "rm -rf .next",
    "fresh": "rm -rf .next && npm run dev"
  }
}
```

**Usage**: `npm run fresh`

**2. Use Turbopack** (Next.js 14+):
```bash
npm run dev -- --turbo
```

**3. Browser Extension**: Install "Clear Cache" extension

---

## 3. Schema Architecture Mismatch

### Problem

FirestoreWriter has TWO conflicting save methods causing future project inconsistencies.

**Full Analysis**: See [SCHEMA_ARCHITECTURE_MISMATCH_ANALYSIS.md](./SCHEMA_ARCHITECTURE_MISMATCH_ANALYSIS.md)
**GitHub Issue**: [#4](https://github.com/garimto81/qwen_hand_analysis/issues/4)

### Quick Summary

**File**: `backend/storage/firestore_writer.py`

```python
# ✅ Current method (working)
def save_hand_dict(self, hand_dict: Dict, ...):
    # Dict-based, no validation
    # Uses: pot_bb, pot_chips
    # Status: Phase 6 implementation

# ❌ Legacy method (broken)
def save_hand(self, hand: Hand, ...):
    # Pydantic-based
    # References undefined fields: flop_timestamp, players_count
    # Uses: pot_size_bb, pot_size_chips (inconsistent naming)
    # Status: Phase 1-5 legacy, NOT USED
```

### Critical Bugs

**AttributeError Risks** (lines 217-231):
```python
'timestamps': {
    'flop': hand.flop_timestamp,    # ❌ Field doesn't exist in Hand schema!
    'turn': hand.turn_timestamp,    # ❌ AttributeError!
    'river': hand.river_timestamp   # ❌ AttributeError!
},
'players_count': hand.players_count,  # ❌ Should be len(hand.players)
'pot_size_bb': hand.pot_size_bb,      # ⚠️ Inconsistent with save_hand_dict (pot_bb)
```

### Actual Hand Schema

**File**: `backend/models/schemas.py`

```python
class Hand(BaseModel):
    # ✅ What exists
    flop: Optional[StreetCards] = None   # NOT flop_timestamp!
    players: List[Player] = []           # NOT players_count!
    pot_size_bb: Optional[float] = None  # Inconsistent naming

    # ❌ What's missing (referenced by save_hand)
    # flop_timestamp: ???  (doesn't exist)
    # turn_timestamp: ???  (doesn't exist)
    # river_timestamp: ??? (doesn't exist)
    # players_count: ???   (doesn't exist)
```

### Recommended Solution

**Remove Legacy Method** (Issue #4):
```python
# backend/storage/firestore_writer.py

# ❌ DELETE lines 174-244 (save_hand method)
# ✅ KEEP only save_hand_dict() (lines 77-172)
```

**Why**:
- ✅ Not used in current codebase (API uses `save_hand_dict()`)
- ✅ Contains bugs (undefined field references)
- ✅ Single source of truth
- ✅ Prevents future confusion

### Next Steps

1. **Document deprecation** in CLAUDE.md
2. **Update tests** to use `save_hand_dict()` only
3. **Search codebase** for `save_hand(` calls (should be 0)
4. **Consider PHH adoption** - See [SCHEMA_REDESIGN_PHH_STANDARD.md](./SCHEMA_REDESIGN_PHH_STANDARD.md)

---

## 🆘 Getting Help

### Check These Resources First

1. **QUICKSTART.md** - 5-minute setup guide
2. **CLAUDE.md** - Project architecture and workflow
3. **docs/README.md** - Documentation index
4. **GitHub Issues** - Known issues and discussions

### Create GitHub Issue

If problems persist, create issue with:
```markdown
## Environment
- OS: Windows 10 / macOS / Ubuntu 22.04
- Node: 20.x (run `node --version`)
- Python: 3.11 (run `python --version`)
- Browser: Chrome 120 / Firefox 115

## Problem Description
[Clear description of the issue]

## Steps to Reproduce
1. ...
2. ...

## Error Output
```
[Full console/terminal output]
```

## What I've Tried
- [ ] Cleared cache
- [ ] Reinstalled dependencies
- [ ] Checked environment variables
```

### Common Commands

**Check Environment**:
```bash
# Python dependencies
pip list | grep google

# Node dependencies
npm ls

# Environment variables
printenv | grep -E "GEMINI|GCP"
```

**Verify Setup**:
```bash
# Firestore connection
python scripts/check_firestore_setup.py

# API server
curl http://localhost:8000/health

# Frontend dev server
curl http://localhost:3000
```

---

**Last Updated**: 2025-01-20
**Version**: 0.6.1
**Related**: Issue #4 (Schema Mismatch), PR #3 (Frontend Integration)
