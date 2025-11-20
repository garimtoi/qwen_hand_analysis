"""
Grant Storage Object Admin permission to service account on bucket
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).parent.parent))
load_dotenv()

from google.cloud import storage

def grant_bucket_permission():
    """Grant Storage Object Admin role to service account"""

    credentials_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    bucket_name = os.getenv("GCS_RESULTS_BUCKET", "wsop-archive-raw")
    service_account_email = "poker-video-analyzer@gg-poker-prod.iam.gserviceaccount.com"

    print(f"\n[*] Granting permissions...")
    print(f"    Bucket: gs://{bucket_name}/")
    print(f"    Service Account: {service_account_email}")
    print(f"    Role: roles/storage.objectAdmin")

    try:
        # Initialize client
        client = storage.Client.from_service_account_json(credentials_path)
        bucket = client.bucket(bucket_name)

        # Get current IAM policy
        policy = bucket.get_iam_policy(requested_policy_version=3)

        # Add binding
        role = "roles/storage.objectAdmin"
        member = f"serviceAccount:{service_account_email}"

        # Check if already exists
        for binding in policy.bindings:
            if binding["role"] == role and member in binding["members"]:
                print(f"\n    [OK] Permission already exists")
                return

        # Add new binding
        policy.bindings.append({
            "role": role,
            "members": {member}
        })

        # Update policy
        bucket.set_iam_policy(policy)

        print(f"\n    [OK] Permission granted successfully!")
        print(f"\n    Service account can now:")
        print(f"      - Read objects (storage.objects.get)")
        print(f"      - Write objects (storage.objects.create)")
        print(f"      - Delete objects (storage.objects.delete)")

    except Exception as e:
        print(f"\n    [ERROR] Failed to grant permission: {e}")
        print(f"\n    Manual grant:")
        print(f"      1. Go to: https://console.cloud.google.com/storage/browser/{bucket_name}")
        print(f"      2. Click 'Permissions' tab")
        print(f"      3. Click 'Grant Access'")
        print(f"      4. Add principal: {service_account_email}")
        print(f"      5. Select role: Storage Object Admin")
        print(f"      6. Click 'Save'")
        sys.exit(1)


if __name__ == "__main__":
    grant_bucket_permission()
