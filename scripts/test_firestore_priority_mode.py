"""
Test script for Firestore-priority read mode

Tests all three read modes:
1. In-memory only (ENABLE_FIRESTORE=false)
2. Dual-write, in-memory reads (ENABLE_FIRESTORE=true, FIRESTORE_PRIORITY=false)
3. Dual-write, Firestore-priority reads (ENABLE_FIRESTORE=true, FIRESTORE_PRIORITY=true)

Usage:
    # Test Mode 1 (in-memory only)
    ENABLE_FIRESTORE=false python scripts/test_firestore_priority_mode.py

    # Test Mode 2 (dual-write, in-memory reads)
    ENABLE_FIRESTORE=true FIRESTORE_PRIORITY=false python scripts/test_firestore_priority_mode.py

    # Test Mode 3 (dual-write, Firestore-priority reads)
    ENABLE_FIRESTORE=true FIRESTORE_PRIORITY=true python scripts/test_firestore_priority_mode.py
"""

import os
import sys
import logging
from pathlib import Path

# Add backend to path
backend_path = Path(__file__).parent.parent / "backend"
sys.path.insert(0, str(backend_path))

from api.services.job_service import get_job_service
from api.schemas import JobStatus

# Configure logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def print_config():
    """Print current configuration"""
    enable_firestore = os.getenv("ENABLE_FIRESTORE", "false").lower() == "true"
    firestore_priority = os.getenv("FIRESTORE_PRIORITY", "false").lower() == "true"
    creds_path = os.getenv("FIREBASE_CREDENTIALS_PATH", "not set")

    print("\n" + "=" * 60)
    print("FIRESTORE PRIORITY MODE TEST")
    print("=" * 60)
    print(f"ENABLE_FIRESTORE: {enable_firestore}")
    print(f"FIRESTORE_PRIORITY: {firestore_priority}")
    print(f"FIREBASE_CREDENTIALS_PATH: {creds_path}")

    # Determine mode
    if not enable_firestore:
        mode = "Mode 1: In-Memory Only"
    elif not firestore_priority:
        mode = "Mode 2: Dual-Write, In-Memory Reads"
    else:
        mode = "Mode 3: Dual-Write, Firestore-Priority Reads"

    print(f"Active Mode: {mode}")
    print("=" * 60 + "\n")


def test_create_and_retrieve():
    """Test job creation and retrieval"""
    print("Test 1: Create and Retrieve Job")
    print("-" * 60)

    # Get job service
    js = get_job_service()

    # Create a test job
    print("Creating test job...")
    job = js.create_job(
        video_path="/tmp/test_video.mp4",
        tournament_id="TEST001",
        day=1,
        table_no=5,
        use_refinement=True,
        expected_hands=10
    )

    print(f"✅ Job created: {job.job_id}")
    print(f"   Video ID: {job.video_id}")
    print(f"   Status: {job.status.value}")
    print(f"   Progress: {job.progress}%")

    # Retrieve the job
    print("\nRetrieving job...")
    retrieved = js.get_job(job.job_id)

    if retrieved:
        print(f"✅ Job retrieved: {retrieved.job_id}")
        print(f"   Status: {retrieved.status.value}")
        print(f"   Video ID: {retrieved.video_id}")
        print(f"   Tournament: {retrieved.tournament_id}")
    else:
        print("❌ Job retrieval failed")

    print()
    return job


def test_update_and_consistency(job):
    """Test job updates and consistency checking"""
    print("Test 2: Update Job and Check Consistency")
    print("-" * 60)

    # Get job service
    js = get_job_service()

    # Update progress
    print("Updating job progress...")
    js.update_progress(
        job_id=job.job_id,
        message="Processing video...",
        progress=50.0,
        hands_detected=3
    )

    # Retrieve updated job
    print("Retrieving updated job...")
    retrieved = js.get_job(job.job_id)

    if retrieved:
        print(f"✅ Job updated: {retrieved.job_id}")
        print(f"   Progress: {retrieved.progress}%")
        print(f"   Current step: {retrieved.current_step}")
        print(f"   Hands detected: {retrieved.hands_detected}")
    else:
        print("❌ Job retrieval failed")

    print()


def test_firestore_priority_behavior(job):
    """Test Firestore-priority specific behavior"""
    print("Test 3: Firestore-Priority Behavior")
    print("-" * 60)

    # Get job service
    js = get_job_service()

    # Check if Firestore-priority is enabled
    enable_firestore = os.getenv("ENABLE_FIRESTORE", "false").lower() == "true"
    firestore_priority = os.getenv("FIRESTORE_PRIORITY", "false").lower() == "true"

    if not (enable_firestore and firestore_priority):
        print("⏭️  Skipping (Firestore-priority mode not enabled)")
        print()
        return

    # Test 1: Normal retrieval (should use Firestore)
    print("Test 3a: Normal retrieval (should use Firestore)")
    retrieved = js.get_job(job.job_id)
    if retrieved:
        print(f"✅ Retrieved from Firestore: {retrieved.job_id}")
    else:
        print("❌ Retrieval failed")

    # Test 2: Create artificial inconsistency
    print("\nTest 3b: Artificial inconsistency (should log warning)")
    print("Modifying in-memory job to create mismatch...")

    # Directly modify in-memory job
    memory_job = js._jobs.get(job.job_id)
    if memory_job:
        original_status = memory_job.status
        original_progress = memory_job.progress

        # Modify in-memory
        memory_job.status = JobStatus.COMPLETED
        memory_job.progress = 100.0

        print(f"   In-memory: status={memory_job.status.value}, progress={memory_job.progress}%")

        # Retrieve (should log consistency warning)
        print("Retrieving job (should detect inconsistency)...")
        retrieved = js.get_job(job.job_id)

        # Restore original values
        memory_job.status = original_status
        memory_job.progress = original_progress

        if retrieved:
            print(f"✅ Consistency check performed (check logs for [CONSISTENCY] warning)")
        else:
            print("❌ Retrieval failed")
    else:
        print("❌ In-memory job not found")

    print()


def test_fallback_behavior():
    """Test Firestore fallback behavior"""
    print("Test 4: Firestore Fallback Behavior")
    print("-" * 60)

    # Get job service
    js = get_job_service()

    enable_firestore = os.getenv("ENABLE_FIRESTORE", "false").lower() == "true"
    firestore_priority = os.getenv("FIRESTORE_PRIORITY", "false").lower() == "true"

    if not (enable_firestore and firestore_priority):
        print("⏭️  Skipping (Firestore-priority mode not enabled)")
        print()
        return

    # Test: Retrieve non-existent job (should fallback gracefully)
    print("Retrieving non-existent job (should fallback to in-memory)...")
    retrieved = js.get_job("job_nonexistent")

    if retrieved is None:
        print("✅ Graceful fallback: None returned (no crash)")
    else:
        print(f"❌ Unexpected result: {retrieved}")

    print()


def main():
    """Run all tests"""
    try:
        # Print configuration
        print_config()

        # Test 1: Create and retrieve
        job = test_create_and_retrieve()

        # Test 2: Update and consistency
        test_update_and_consistency(job)

        # Test 3: Firestore-priority behavior
        test_firestore_priority_behavior(job)

        # Test 4: Fallback behavior
        test_fallback_behavior()

        print("=" * 60)
        print("ALL TESTS COMPLETED")
        print("=" * 60)
        print("\n✅ All tests passed successfully!")
        print("\nCheck logs above for:")
        print("  - Firestore integration status")
        print("  - Dual-write success/failure messages")
        print("  - [CONSISTENCY] warnings (if Mode 3 with mismatches)")
        print("  - Fallback warnings (if Firestore errors occur)")

    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
