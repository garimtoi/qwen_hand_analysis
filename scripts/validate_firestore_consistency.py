"""
Firestore Consistency Validation Script

Validates data consistency between in-memory job storage and Firestore database.
Part of Phase 1.3 Dual-write Pattern Implementation.

Usage:
    python scripts/validate_firestore_consistency.py --all
    python scripts/validate_firestore_consistency.py --job job_123abc
    python scripts/validate_firestore_consistency.py --all --output report.json

Exit Codes:
    0 - All validations passed
    1 - One or more validations failed
    2 - Firestore not enabled or connection error
"""

import sys
import os
import json
import argparse
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
import random

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from backend.api.services.job_service import get_job_service
from backend.api.services.firestore_service import get_firestore_service
from backend.models.schemas import Hand

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ValidationIssue:
    """Represents a data consistency issue"""

    def __init__(self, severity: str, category: str, message: str):
        self.severity = severity  # ERROR, WARNING
        self.category = category  # video_missing, status_mismatch, etc.
        self.message = message

    def __repr__(self):
        return f"[{self.severity}] {self.category}: {self.message}"


class ConsistencyValidator:
    """Validates consistency between in-memory and Firestore data"""

    def __init__(self):
        self.job_service = get_job_service()
        self.firestore = None
        self.firestore_enabled = False

        # Initialize Firestore if enabled
        try:
            self.firestore = get_firestore_service()
            self.firestore_enabled = self.firestore.is_enabled()

            if not self.firestore_enabled:
                logger.warning("Firestore is not enabled (ENABLE_FIRESTORE=false or missing credentials)")

        except Exception as e:
            logger.error(f"Failed to initialize Firestore service: {e}")
            self.firestore_enabled = False

    def validate_job_consistency(self, job_id: str) -> Dict[str, Any]:
        """
        Validate consistency for a single job

        Args:
            job_id: Job identifier

        Returns:
            Validation result dictionary with issues list
        """
        issues: List[ValidationIssue] = []

        # Get in-memory job
        job = self.job_service.get_job(job_id)

        if not job:
            return {
                "job_id": job_id,
                "passed": False,
                "issues": [ValidationIssue("ERROR", "job_not_found", f"Job {job_id} not found in memory")],
                "skipped": False
            }

        video_id = job.video_id

        # Check 1: Video document exists in Firestore
        firestore_video = self.firestore.get_video(video_id)

        if not firestore_video:
            issues.append(
                ValidationIssue("ERROR", "video_missing", f"Video document {video_id} missing in Firestore")
            )
            # Can't proceed with other checks if video doesn't exist
            return {
                "job_id": job_id,
                "video_id": video_id,
                "passed": False,
                "issues": issues,
                "skipped": False
            }

        # Check 2: Status matches
        firestore_status = firestore_video.get("processing", {}).get("status", "UNKNOWN")
        job_status = job.status.value.upper()

        # Map job statuses to Firestore statuses
        status_mapping = {
            "PENDING": "UPLOADED",
            "UPLOADING": "UPLOADED",
            "ANALYZING": "ANALYZING",
            "REFINING": "ANALYZING",
            "COMPLETED": "COMPLETED",
            "FAILED": "FAILED"
        }

        expected_firestore_status = status_mapping.get(job_status, job_status)

        if firestore_status != expected_firestore_status:
            issues.append(
                ValidationIssue(
                    "ERROR",
                    "status_mismatch",
                    f"Status mismatch: in-memory={job_status} vs Firestore={firestore_status}"
                )
            )

        # Check 3: Progress matches (tolerance: 0.1%)
        firestore_progress = firestore_video.get("processing", {}).get("progress", 0.0)
        job_progress = job.progress

        if abs(firestore_progress - job_progress) > 0.1:
            issues.append(
                ValidationIssue(
                    "WARNING",
                    "progress_mismatch",
                    f"Progress mismatch: in-memory={job_progress:.1f}% vs Firestore={firestore_progress:.1f}%"
                )
            )

        # Check 4: Hands count matches (only for completed jobs)
        if job.status.value.upper() == "COMPLETED" and job.hands:
            in_memory_hands_count = len(job.hands)
            firestore_hands = self.firestore.get_hands_by_video(video_id)
            firestore_hands_count = len(firestore_hands)

            if in_memory_hands_count != firestore_hands_count:
                issues.append(
                    ValidationIssue(
                        "ERROR",
                        "hands_count_mismatch",
                        f"Hands count mismatch: in-memory={in_memory_hands_count} vs Firestore={firestore_hands_count}"
                    )
                )

            # Check 5: Hand data integrity (sample 3 random hands or all if < 3)
            if firestore_hands_count > 0 and in_memory_hands_count > 0:
                sample_size = min(3, in_memory_hands_count)
                sampled_indices = random.sample(range(in_memory_hands_count), sample_size)

                for idx in sampled_indices:
                    hand = job.hands[idx]
                    hand_number = hand.hand_number

                    # Find corresponding Firestore hand
                    firestore_hand = next(
                        (h for h in firestore_hands if h.get("hand_number") == hand_number),
                        None
                    )

                    if not firestore_hand:
                        issues.append(
                            ValidationIssue(
                                "ERROR",
                                "hand_missing",
                                f"Hand #{hand_number} exists in-memory but missing in Firestore"
                            )
                        )
                        continue

                    # Validate hand fields
                    hand_issues = self._validate_hand_data(hand, firestore_hand, hand_number)
                    issues.extend(hand_issues)

        return {
            "job_id": job_id,
            "video_id": video_id,
            "passed": len([i for i in issues if i.severity == "ERROR"]) == 0,
            "issues": issues,
            "skipped": False
        }

    def _validate_hand_data(
        self,
        in_memory_hand: Hand,
        firestore_hand: Dict,
        hand_number: int
    ) -> List[ValidationIssue]:
        """
        Validate individual hand data consistency

        Args:
            in_memory_hand: Hand object from in-memory storage
            firestore_hand: Hand document from Firestore
            hand_number: Hand number for error messages

        Returns:
            List of validation issues
        """
        issues = []

        # Timeline validation
        firestore_timeline = firestore_hand.get("timeline", {})

        if abs(in_memory_hand.start_sec - firestore_timeline.get("start_sec", 0)) > 0.1:
            issues.append(
                ValidationIssue(
                    "WARNING",
                    "hand_timeline_mismatch",
                    f"Hand #{hand_number} start_sec mismatch: "
                    f"{in_memory_hand.start_sec:.1f}s vs {firestore_timeline.get('start_sec', 0):.1f}s"
                )
            )

        if abs(in_memory_hand.end_sec - firestore_timeline.get("end_sec", 0)) > 0.1:
            issues.append(
                ValidationIssue(
                    "WARNING",
                    "hand_timeline_mismatch",
                    f"Hand #{hand_number} end_sec mismatch: "
                    f"{in_memory_hand.end_sec:.1f}s vs {firestore_timeline.get('end_sec', 0):.1f}s"
                )
            )

        # Board cards validation
        firestore_board = firestore_hand.get("board", {}).get("full_board", [])
        if set(in_memory_hand.board_cards) != set(firestore_board):
            issues.append(
                ValidationIssue(
                    "ERROR",
                    "hand_board_mismatch",
                    f"Hand #{hand_number} board cards mismatch: "
                    f"in-memory={in_memory_hand.board_cards} vs Firestore={firestore_board}"
                )
            )

        # Winner validation
        firestore_winner = firestore_hand.get("result", {}).get("winner")
        if in_memory_hand.winner != firestore_winner:
            issues.append(
                ValidationIssue(
                    "WARNING",
                    "hand_winner_mismatch",
                    f"Hand #{hand_number} winner mismatch: "
                    f"in-memory={in_memory_hand.winner} vs Firestore={firestore_winner}"
                )
            )

        # Players count validation
        firestore_players = firestore_hand.get("players", [])
        if len(in_memory_hand.players) != len(firestore_players):
            issues.append(
                ValidationIssue(
                    "ERROR",
                    "hand_players_count_mismatch",
                    f"Hand #{hand_number} players count mismatch: "
                    f"in-memory={len(in_memory_hand.players)} vs Firestore={len(firestore_players)}"
                )
            )

        return issues

    def validate_all_jobs(self) -> Dict[str, Any]:
        """
        Validate all jobs in the system

        Returns:
            Summary report with all validation results
        """
        all_jobs = self.job_service.get_all_jobs()

        if not all_jobs:
            logger.warning("No jobs found in memory")
            return {
                "total_jobs": 0,
                "checked": 0,
                "passed": 0,
                "failed": 0,
                "skipped": 0,
                "consistency_rate": 0.0,
                "results": []
            }

        results = []
        passed_count = 0
        failed_count = 0
        skipped_count = 0

        for job in all_jobs:
            result = self.validate_job_consistency(job.job_id)
            results.append(result)

            if result["skipped"]:
                skipped_count += 1
            elif result["passed"]:
                passed_count += 1
            else:
                failed_count += 1

        total_checked = len(all_jobs) - skipped_count
        consistency_rate = (passed_count / total_checked * 100) if total_checked > 0 else 0.0

        return {
            "total_jobs": len(all_jobs),
            "checked": total_checked,
            "passed": passed_count,
            "failed": failed_count,
            "skipped": skipped_count,
            "consistency_rate": consistency_rate,
            "results": results,
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }


def print_report(report: Dict[str, Any], output_file: Optional[str] = None):
    """
    Print validation report to console and optionally to file

    Args:
        report: Validation report dictionary
        output_file: Optional JSON output file path
    """
    # Print to console
    print("\n" + "=" * 50)
    print("  Firestore Consistency Validation Report")
    print("=" * 50)
    print(f"Total Jobs: {report['total_jobs']}")
    print(f"Checked: {report['checked']}")
    print(f"Passed: {report['passed']}")
    print(f"Failed: {report['failed']}")
    print(f"Skipped: {report['skipped']}")
    print(f"\nConsistency Rate: {report['consistency_rate']:.1f}%")
    print("=" * 50)

    # Print individual results
    for result in report.get("results", []):
        job_id = result["job_id"]
        video_id = result.get("video_id", "N/A")

        if result["skipped"]:
            print(f"[SKIP] {job_id}: Validation skipped")
        elif result["passed"]:
            print(f"[PASS] {job_id} ({video_id}): All data consistent")
        else:
            print(f"[FAIL] {job_id} ({video_id}): {len(result['issues'])} issue(s) found")

            # Print issues
            for issue in result["issues"]:
                print(f"       {issue}")

    print("=" * 50 + "\n")

    # Save to JSON if requested
    if output_file:
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(report, f, indent=2, default=str, ensure_ascii=False)

            print(f"Report saved to: {output_file}")

        except Exception as e:
            logger.error(f"Failed to save report to {output_file}: {e}")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="Validate Firestore data consistency with in-memory storage"
    )

    parser.add_argument(
        '--all',
        action='store_true',
        help='Validate all jobs in the system'
    )

    parser.add_argument(
        '--job',
        type=str,
        help='Validate specific job by ID'
    )

    parser.add_argument(
        '--output',
        type=str,
        help='Save report to JSON file'
    )

    args = parser.parse_args()

    # Validate arguments
    if not args.all and not args.job:
        parser.error("Either --all or --job must be specified")

    # Create validator
    validator = ConsistencyValidator()

    # Check Firestore availability
    if not validator.firestore_enabled:
        print("\n" + "=" * 50)
        print("  ERROR: Firestore Not Enabled")
        print("=" * 50)
        print("Firestore integration is disabled.")
        print("\nTo enable Firestore:")
        print("1. Set ENABLE_FIRESTORE=true in .env")
        print("2. Set FIREBASE_CREDENTIALS_PATH to your credentials JSON file")
        print("3. Ensure credentials file exists and is valid")
        print("=" * 50 + "\n")
        sys.exit(2)

    # Run validation
    if args.all:
        logger.info("Validating all jobs...")
        report = validator.validate_all_jobs()
    else:
        logger.info(f"Validating job: {args.job}")
        result = validator.validate_job_consistency(args.job)

        # Wrap single result in report format
        report = {
            "total_jobs": 1,
            "checked": 0 if result["skipped"] else 1,
            "passed": 1 if result["passed"] else 0,
            "failed": 0 if result["passed"] or result["skipped"] else 1,
            "skipped": 1 if result["skipped"] else 0,
            "consistency_rate": 100.0 if result["passed"] else 0.0,
            "results": [result],
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }

    # Print report
    print_report(report, args.output)

    # Exit with appropriate code
    if report["failed"] > 0:
        sys.exit(1)
    else:
        sys.exit(0)


if __name__ == "__main__":
    main()
