# Firestore Permission Fix Guide

**Problem**: `403 Missing or insufficient permissions` when accessing Firestore
**Date**: 2025-01-20
**Project**: qwen_hand_analysis

---

## 📋 Problem Summary

### Error Message
```
google.api_core.exceptions.PermissionDenied: 403 Missing or insufficient permissions.
```

### Root Cause
Service account (`gg-poker-prod@appspot.gserviceaccount.com`) lacks Firestore read/write permissions.

### Context
- ✅ Firestore database exists in `gg-poker-prod` project
- ✅ Service account key file configured (`backend/config/gcp-service-account.json`)
- ✅ Application code implemented correctly
- ❌ Service account missing IAM roles for Firestore access

---

## 🔧 Solution

### Step 1: Open GCP Console

1. Go to https://console.cloud.google.com
2. Select project: **gg-poker-prod**
3. Navigate to **IAM & Admin** → **IAM**

### Step 2: Find Service Account

1. Search for: `gg-poker-prod@appspot.gserviceaccount.com`
2. Click the **Edit** (pencil) icon

### Step 3: Add Required Roles

Add one of the following roles:

**Option A: Cloud Datastore User (Recommended for Read/Write)**
```
Role: Cloud Datastore User
Permission: Read and Write access to Firestore
ID: roles/datastore.user
```

**Option B: Cloud Datastore Owner (Full Admin Access)**
```
Role: Cloud Datastore Owner
Permission: Full administrative access
ID: roles/datastore.owner
```

**Option C: Custom Role (Minimal Permissions)**
```
Permissions needed:
- datastore.entities.get
- datastore.entities.list
- datastore.entities.create
- datastore.entities.update
- datastore.entities.delete
```

### Step 4: Save Changes

1. Click **Add Another Role**
2. Select **Cloud Datastore User**
3. Click **Save**

### Step 5: Wait for Propagation

- IAM changes may take **1-2 minutes** to propagate
- No need to regenerate service account key
- No need to restart application

---

## ✅ Verification

### Test 1: Python Script

```bash
python scripts/check_firestore_setup.py
```

**Expected Output**:
```
✅ Firestore environment check passed
✅ Firestore database accessible
```

### Test 2: Simple Query

```python
from backend.storage.firestore_writer import FirestoreWriter

firestore_writer = FirestoreWriter()
videos_ref = firestore_writer.db.collection('videos')
print(f"✅ Firestore connected: {len(list(videos_ref.limit(1).stream()))} documents")
```

### Test 3: API Endpoint

```bash
curl http://localhost:8000/api/videos/gcs
```

**Expected**: 200 OK with video list

---

## 🚨 Common Mistakes

### ❌ Wrong: Adding Firebase Rules
```javascript
// firestore.rules - This is for CLIENT-SIDE access only!
allow read, write: if request.auth != null;
```
**Why wrong**: Service accounts use IAM, not Firebase Rules

### ❌ Wrong: Using API Key instead of Service Account
```python
# Wrong approach
genai.configure(api_key="...")
```
**Why wrong**: API keys don't have Firestore permissions

### ✅ Correct: Using Service Account with IAM Roles
```python
# Correct approach
from google.cloud import firestore
db = firestore.Client.from_service_account_json("path/to/key.json")
```

---

## 📊 Permission Comparison

| Role | Read | Write | Delete | Admin | Use Case |
|------|------|-------|--------|-------|----------|
| **Viewer** | ✅ | ❌ | ❌ | ❌ | Read-only analytics |
| **User** | ✅ | ✅ | ✅ | ❌ | **Application backend** |
| **Owner** | ✅ | ✅ | ✅ | ✅ | Full admin access |

**Recommended**: **Cloud Datastore User** for application backends

---

## 🔍 Debugging Steps

### 1. Check Current Permissions

```bash
gcloud projects get-iam-policy gg-poker-prod \
  --flatten="bindings[].members" \
  --filter="bindings.members:gg-poker-prod@appspot.gserviceaccount.com"
```

### 2. Check Service Account Key

```bash
# Verify key file exists
ls -la backend/config/gcp-service-account.json

# Check project_id in key file
cat backend/config/gcp-service-account.json | grep project_id
```

### 3. Check Environment Variable

```bash
echo $GOOGLE_APPLICATION_CREDENTIALS
# Should output: D:\AI\claude01\qwen_hand_analysis\backend\config\gcp-service-account.json
```

### 4. Test Firestore Access

```python
import os
from google.cloud import firestore

# Explicit credentials
credentials_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
print(f"Using credentials: {credentials_path}")

client = firestore.Client.from_service_account_json(credentials_path)
print(f"✅ Connected to project: {client.project}")

# Try to list collections
collections = list(client.collections())
print(f"✅ Found {len(collections)} collections")
```

---

## 🎯 Quick Fix Checklist

- [ ] Open GCP Console → IAM & Admin → IAM
- [ ] Find service account: `gg-poker-prod@appspot.gserviceaccount.com`
- [ ] Click Edit (pencil icon)
- [ ] Add role: **Cloud Datastore User**
- [ ] Click Save
- [ ] Wait 1-2 minutes for propagation
- [ ] Run `python scripts/check_firestore_setup.py`
- [ ] Verify ✅ output

---

## 📚 Reference Links

- [GCP IAM Roles for Firestore](https://cloud.google.com/firestore/docs/security/iam)
- [Service Account Best Practices](https://cloud.google.com/iam/docs/best-practices-service-accounts)
- [Troubleshooting Firestore Permissions](https://cloud.google.com/firestore/docs/troubleshooting)

---

## 💡 Prevention

### For New Projects

1. **Create Service Account with Firestore Role**:
   ```bash
   gcloud iam service-accounts create my-app \
     --display-name="My App Backend"

   gcloud projects add-iam-policy-binding PROJECT_ID \
     --member="serviceAccount:my-app@PROJECT_ID.iam.gserviceaccount.com" \
     --role="roles/datastore.user"
   ```

2. **Generate Key**:
   ```bash
   gcloud iam service-accounts keys create key.json \
     --iam-account=my-app@PROJECT_ID.iam.gserviceaccount.com
   ```

3. **Set Environment Variable**:
   ```bash
   export GOOGLE_APPLICATION_CREDENTIALS="/path/to/key.json"
   ```

### For Existing Projects

Add this check to your setup script:

```python
def check_firestore_permissions():
    """Check if service account has Firestore permissions"""
    try:
        from google.cloud import firestore
        client = firestore.Client()
        # Try to list collections
        list(client.collections())
        print("✅ Firestore permissions OK")
        return True
    except Exception as e:
        if "403" in str(e):
            print("❌ Missing Firestore permissions!")
            print("   Run: Add 'Cloud Datastore User' role in GCP Console")
            return False
        raise
```

---

## 🎓 Related Issues

### Issue 1: Firebase Rules vs IAM
**Problem**: Confusion between Firebase Rules (client-side) and IAM (server-side)

**Solution**:
- **Client SDKs** (Web/Mobile): Use Firebase Rules (`firestore.rules`)
- **Server SDKs** (Python/Node backend): Use IAM roles

### Issue 2: Permission Propagation Delay
**Problem**: Changes not taking effect immediately

**Solution**: Wait 1-2 minutes after IAM changes

### Issue 3: Multiple Service Accounts
**Problem**: Using wrong service account key file

**Solution**: Check `project_id` in key file matches your GCP project

---

**Last Updated**: 2025-01-20
**Status**: Verified Solution ✅
