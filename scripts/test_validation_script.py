"""
Test script for validate_firestore_consistency.py

Tests the validation script with mock data to ensure it works correctly.
"""

import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from backend.api.services.job_service import get_job_service
from backend.api.schemas import JobStatus
from backend.models.schemas import Hand, Player, WinMethod

def create_test_job():
    """Create a test job with sample data"""

    job_service = get_job_service()

    # Create a test job
    job = job_service.create_job(
        video_path="test_video.mp4",
        tournament_id="TEST_2025",
        day=1,
        table_no=1,
        use_refinement=True,
        expected_hands=3
    )

    print(f"Created test job: {job.job_id} (video: {job.video_id})")

    # Start the job
    job_service.start_job(job.job_id)
    print(f"Started job: {job.job_id}")

    # Update progress
    job_service.update_progress(
        job_id=job.job_id,
        message="Analyzing hand 1",
        progress=33.0,
        hands_detected=1
    )
    print(f"Updated progress: 33%")

    # Create sample hands
    hands = [
        Hand(
            hand_number=1,
            start_sec=10.0,
            end_sec=45.0,
            duration_sec=35.0,
            board_cards=["As", "Kh", "Qd", "Jc", "Ts"],
            players=[
                Player(
                    name="Alice",
                    seat_no=1,
                    hole_cards=["Ah", "Kd"],
                    is_winner=True,
                    final_hand="Royal Flush"
                ),
                Player(
                    name="Bob",
                    seat_no=2,
                    hole_cards=["9s", "8s"],
                    is_winner=False
                )
            ],
            pot_size_bb=25.5,
            winner="Alice",
            win_method=WinMethod.SHOWDOWN,
            confidence=0.95,
            tags=["showdown", "big-pot"]
        ),
        Hand(
            hand_number=2,
            start_sec=50.0,
            end_sec=80.0,
            duration_sec=30.0,
            board_cards=["2h", "3d", "4c"],
            players=[
                Player(
                    name="Alice",
                    seat_no=1,
                    is_winner=False
                ),
                Player(
                    name="Bob",
                    seat_no=2,
                    is_winner=True,
                    final_hand="Won by fold"
                )
            ],
            pot_size_bb=10.0,
            winner="Bob",
            win_method=WinMethod.FOLD,
            confidence=0.88,
            tags=["fold"]
        ),
        Hand(
            hand_number=3,
            start_sec=85.0,
            end_sec=120.0,
            duration_sec=35.0,
            board_cards=["Kc", "Ks", "7d", "7h", "2c"],
            players=[
                Player(
                    name="Alice",
                    seat_no=1,
                    hole_cards=["Kd", "Kh"],
                    is_winner=True,
                    final_hand="Four of a Kind, Kings"
                ),
                Player(
                    name="Bob",
                    seat_no=2,
                    hole_cards=["7c", "7s"],
                    is_winner=False,
                    final_hand="Four of a Kind, Sevens"
                )
            ],
            pot_size_bb=150.0,
            winner="Alice",
            win_method=WinMethod.SHOWDOWN,
            confidence=0.99,
            tags=["showdown", "big-pot", "cooler"]
        )
    ]

    # Complete the job with hands
    job_service.complete_job(job.job_id, hands)
    print(f"Completed job with {len(hands)} hands")

    return job.job_id, job.video_id


def main():
    """Main test function"""

    print("=" * 60)
    print("Testing Firestore Consistency Validation Script")
    print("=" * 60)
    print()

    # Check if Firestore is enabled
    firestore_enabled = os.getenv("ENABLE_FIRESTORE", "false").lower() == "true"

    if not firestore_enabled:
        print("WARNING: ENABLE_FIRESTORE is not set to 'true'")
        print("This test will create an in-memory job but won't test Firestore validation")
        print()
        print("To test Firestore validation:")
        print("1. Set ENABLE_FIRESTORE=true in .env")
        print("2. Set FIREBASE_CREDENTIALS_PATH in .env")
        print()

    # Create test job
    try:
        job_id, video_id = create_test_job()

        print()
        print("=" * 60)
        print("Test Job Created Successfully")
        print("=" * 60)
        print(f"Job ID: {job_id}")
        print(f"Video ID: {video_id}")
        print()

        if firestore_enabled:
            print("Now run the validation script:")
            print(f"  python scripts/validate_firestore_consistency.py --job {job_id}")
            print()
            print("Or validate all jobs:")
            print(f"  python scripts/validate_firestore_consistency.py --all")
        else:
            print("Firestore is disabled. To test validation:")
            print("1. Enable Firestore in .env")
            print("2. Re-run this test script")
            print(f"3. Run: python scripts/validate_firestore_consistency.py --job {job_id}")

        print()
        print("=" * 60)

    except Exception as e:
        print(f"ERROR: Failed to create test job: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
