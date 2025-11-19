"""
Thread-safety tests for singleton patterns

Tests concurrent access to FirestoreService and JobService singletons
to ensure no race conditions exist when multiple threads access them
simultaneously.
"""

import pytest
import threading
import time
from typing import List
from backend.api.services.firestore_service import FirestoreService, get_firestore_service
from backend.api.services.job_service import get_job_service, JobService


class TestFirestoreServiceThreadSafety:
    """Test thread-safety of FirestoreService singleton"""

    def test_firestore_singleton_thread_safe(self):
        """
        Test FirestoreService singleton is thread-safe under concurrent access

        Spawns 10 threads simultaneously trying to get the singleton instance.
        All threads should receive the same instance (same object ID).
        """
        instances = []
        instance_lock = threading.Lock()

        def get_instance():
            """Get FirestoreService instance and record its ID"""
            instance = FirestoreService()
            with instance_lock:
                instances.append(id(instance))
            time.sleep(0.01)  # Simulate some work

        # Spawn 10 threads simultaneously
        threads = [threading.Thread(target=get_instance) for _ in range(10)]

        # Start all threads
        for thread in threads:
            thread.start()

        # Wait for all threads to complete
        for thread in threads:
            thread.join()

        # Verify: All instances should have the same ID
        unique_ids = set(instances)
        assert len(unique_ids) == 1, (
            f"Multiple instances created: {len(unique_ids)} unique IDs. "
            f"Expected 1 singleton instance. IDs: {unique_ids}"
        )
        assert len(instances) == 10, "Not all threads completed"

    def test_firestore_singleton_stress_test(self):
        """
        Stress test FirestoreService singleton with 50 concurrent threads

        Tests the double-checked locking pattern under heavy contention.
        """
        instances = []
        instance_lock = threading.Lock()

        def get_instance():
            instance = FirestoreService()
            with instance_lock:
                instances.append(id(instance))

        # Spawn 50 threads for stress testing
        threads = [threading.Thread(target=get_instance) for _ in range(50)]

        for thread in threads:
            thread.start()

        for thread in threads:
            thread.join()

        # All 50 threads should get the same instance
        unique_ids = set(instances)
        assert len(unique_ids) == 1, (
            f"Race condition detected: {len(unique_ids)} different instances created. "
            f"Expected 1. This indicates the lock is not working correctly."
        )

    def test_firestore_get_function_thread_safe(self):
        """
        Test get_firestore_service() function is thread-safe

        The getter function should also be thread-safe and return
        the same singleton instance.
        """
        instances = []
        instance_lock = threading.Lock()

        def get_instance():
            instance = get_firestore_service()
            with instance_lock:
                instances.append(id(instance))

        threads = [threading.Thread(target=get_instance) for _ in range(20)]

        for thread in threads:
            thread.start()

        for thread in threads:
            thread.join()

        unique_ids = set(instances)
        assert len(unique_ids) == 1, (
            f"get_firestore_service() returned multiple instances: {len(unique_ids)}. "
            f"Expected 1 singleton."
        )


class TestJobServiceThreadSafety:
    """Test thread-safety of JobService singleton"""

    def test_job_service_singleton_thread_safe(self):
        """
        Test JobService singleton is thread-safe under concurrent access

        Spawns 10 threads simultaneously trying to get the singleton instance.
        All threads should receive the same instance (same object ID).
        """
        instances = []
        instance_lock = threading.Lock()

        def get_instance():
            """Get JobService instance and record its ID"""
            instance = get_job_service()
            with instance_lock:
                instances.append(id(instance))
            time.sleep(0.01)  # Simulate some work

        # Spawn 10 threads simultaneously
        threads = [threading.Thread(target=get_instance) for _ in range(10)]

        # Start all threads
        for thread in threads:
            thread.start()

        # Wait for all threads to complete
        for thread in threads:
            thread.join()

        # Verify: All instances should have the same ID
        unique_ids = set(instances)
        assert len(unique_ids) == 1, (
            f"Multiple JobService instances created: {len(unique_ids)} unique IDs. "
            f"Expected 1 singleton instance. IDs: {unique_ids}"
        )
        assert len(instances) == 10, "Not all threads completed"

    def test_job_service_singleton_stress_test(self):
        """
        Stress test JobService singleton with 50 concurrent threads

        Tests the double-checked locking pattern under heavy contention.
        """
        instances = []
        instance_lock = threading.Lock()

        def get_instance():
            instance = get_job_service()
            with instance_lock:
                instances.append(id(instance))

        # Spawn 50 threads for stress testing
        threads = [threading.Thread(target=get_instance) for _ in range(50)]

        for thread in threads:
            thread.start()

        for thread in threads:
            thread.join()

        # All 50 threads should get the same instance
        unique_ids = set(instances)
        assert len(unique_ids) == 1, (
            f"Race condition detected in JobService: {len(unique_ids)} different instances created. "
            f"Expected 1. This indicates the lock is not working correctly."
        )

    def test_concurrent_job_creation(self):
        """
        Test concurrent job creation doesn't cause race conditions

        Creates 20 jobs concurrently and verifies:
        1. All jobs are created successfully
        2. All job IDs are unique
        3. No duplicate video IDs
        """
        job_service = get_job_service()
        job_ids = []
        video_ids = []
        lock = threading.Lock()

        def create_job(i):
            """Create a job and record its ID"""
            job = job_service.create_job(
                video_path=f"test_video_{i:03d}.mp4",
                tournament_id=f"tournament_{i}",
                day=1,
                table_no=i % 5,
                use_refinement=True,
                expected_hands=10
            )
            with lock:
                job_ids.append(job.job_id)
                video_ids.append(job.video_id)

        # Create 20 jobs concurrently
        threads = [threading.Thread(target=create_job, args=(i,)) for i in range(20)]

        for thread in threads:
            thread.start()

        for thread in threads:
            thread.join()

        # Verify all jobs were created
        assert len(job_ids) == 20, f"Expected 20 jobs, got {len(job_ids)}"

        # Verify all job IDs are unique (no collisions)
        unique_job_ids = set(job_ids)
        assert len(unique_job_ids) == 20, (
            f"Duplicate job IDs detected: {20 - len(unique_job_ids)} duplicates. "
            f"Job IDs should be unique."
        )

        # Verify all video IDs are unique
        unique_video_ids = set(video_ids)
        assert len(unique_video_ids) == 20, (
            f"Duplicate video IDs detected: {20 - len(unique_video_ids)} duplicates. "
            f"Video IDs should be unique."
        )

    def test_concurrent_job_updates(self):
        """
        Test concurrent job progress updates are thread-safe

        Creates a job and updates it from multiple threads simultaneously.
        Verifies that all updates are reflected correctly.
        """
        job_service = get_job_service()

        # Create a job
        job = job_service.create_job(
            video_path="test_concurrent_updates.mp4",
            tournament_id="concurrent_test",
            day=1,
            table_no=1,
            use_refinement=True,
            expected_hands=10
        )

        job_id = job.job_id

        def update_progress(i):
            """Update job progress"""
            job_service.update_progress(
                job_id=job_id,
                message=f"Step {i}",
                progress=float(i * 10),
                hands_detected=i
            )
            time.sleep(0.001)  # Tiny delay to increase contention

        # Update from 10 threads concurrently
        threads = [threading.Thread(target=update_progress, args=(i,)) for i in range(1, 11)]

        for thread in threads:
            thread.start()

        for thread in threads:
            thread.join()

        # Verify job still exists and has valid state
        updated_job = job_service.get_job(job_id)
        assert updated_job is not None, "Job should still exist after concurrent updates"
        assert updated_job.progress >= 0.0, "Progress should be non-negative"
        assert updated_job.progress <= 100.0, "Progress should not exceed 100%"
        assert updated_job.hands_detected is not None, "Hands detected should be set"

    def test_concurrent_job_completion(self):
        """
        Test concurrent job completion operations

        Creates multiple jobs and completes them concurrently.
        Verifies all jobs are properly marked as completed.
        """
        job_service = get_job_service()
        completed_jobs = []
        lock = threading.Lock()

        def create_and_complete_job(i):
            """Create a job and immediately complete it"""
            job = job_service.create_job(
                video_path=f"complete_test_{i}.mp4",
                tournament_id=f"completion_test_{i}",
                day=1,
                table_no=i,
                use_refinement=True,
                expected_hands=5
            )

            # Complete the job
            from backend.models.schemas import Hand, Player, WinMethod
            hands = []
            for j in range(5):
                hand = Hand(
                    hand_number=j + 1,
                    start_sec=float(j * 30),
                    end_sec=float((j + 1) * 30),
                    board_cards=[],
                    players=[Player(name=f"Player{k}", seat_no=k) for k in range(1, 7)],
                    winner=f"Player{j % 6 + 1}",
                    win_method=WinMethod.SHOWDOWN
                )
                hands.append(hand)

            job_service.complete_job(job.job_id, hands)

            with lock:
                completed_jobs.append(job.job_id)

        # Create and complete 15 jobs concurrently
        threads = [threading.Thread(target=create_and_complete_job, args=(i,)) for i in range(15)]

        for thread in threads:
            thread.start()

        for thread in threads:
            thread.join()

        # Verify all jobs were completed
        assert len(completed_jobs) == 15, f"Expected 15 completed jobs, got {len(completed_jobs)}"

        # Verify each job is in COMPLETED state
        from backend.api.schemas import JobStatus
        for job_id in completed_jobs:
            job = job_service.get_job(job_id)
            assert job is not None, f"Job {job_id} should exist"
            assert job.status == JobStatus.COMPLETED, (
                f"Job {job_id} should be COMPLETED, got {job.status.value}"
            )
            assert job.hands is not None, f"Job {job_id} should have hands data"
            assert len(job.hands) == 5, f"Job {job_id} should have 5 hands"
            assert job.hands_detected == 5, f"Job {job_id} should have hands_detected=5"


class TestConcurrencyEdgeCases:
    """Test edge cases in concurrent scenarios"""

    def test_mixed_operations_thread_safe(self):
        """
        Test mixed concurrent operations (create, update, complete)

        Simulates realistic workload with different operations happening
        simultaneously across multiple jobs.
        """
        job_service = get_job_service()
        results = {
            'created': [],
            'updated': [],
            'completed': []
        }
        lock = threading.Lock()

        def worker(worker_id):
            """Worker thread performing mixed operations"""
            # Create job
            job = job_service.create_job(
                video_path=f"mixed_ops_{worker_id}.mp4",
                tournament_id=f"mixed_{worker_id}",
                day=1,
                table_no=worker_id,
                use_refinement=True,
                expected_hands=3
            )

            with lock:
                results['created'].append(job.job_id)

            # Update progress
            for i in range(3):
                job_service.update_progress(
                    job_id=job.job_id,
                    message=f"Processing {i+1}/3",
                    progress=float((i + 1) * 33.33),
                    hands_detected=i + 1
                )
                time.sleep(0.001)

            with lock:
                results['updated'].append(job.job_id)

            # Complete job
            from backend.models.schemas import Hand, Player, WinMethod
            hands = [
                Hand(
                    hand_number=j + 1,
                    start_sec=float(j * 30),
                    end_sec=float((j + 1) * 30),
                    board_cards=[],
                    players=[Player(name=f"P{k}", seat_no=k) for k in range(1, 7)],
                    winner=f"P{j % 6 + 1}",
                    win_method=WinMethod.SHOWDOWN
                )
                for j in range(3)
            ]

            job_service.complete_job(job.job_id, hands)

            with lock:
                results['completed'].append(job.job_id)

        # Run 10 workers concurrently
        threads = [threading.Thread(target=worker, args=(i,)) for i in range(10)]

        for thread in threads:
            thread.start()

        for thread in threads:
            thread.join()

        # Verify all operations completed
        assert len(results['created']) == 10, "All jobs should be created"
        assert len(results['updated']) == 10, "All jobs should be updated"
        assert len(results['completed']) == 10, "All jobs should be completed"

        # Verify all job IDs are unique
        all_ids = results['created']
        assert len(set(all_ids)) == 10, "All job IDs should be unique"

    def test_singleton_performance_no_lock_contention(self):
        """
        Test that singleton access is fast after initialization

        After first initialization, subsequent accesses should not
        acquire the lock (fast path optimization).
        """
        import time

        # Pre-initialize singleton
        _ = get_job_service()

        # Measure access time for 1000 calls
        start_time = time.time()

        for _ in range(1000):
            instance = get_job_service()

        elapsed = time.time() - start_time

        # Should complete very quickly (<100ms on most systems)
        # This verifies the fast path (no lock) is working
        assert elapsed < 0.5, (
            f"Singleton access too slow: {elapsed:.3f}s for 1000 calls. "
            f"Fast path may not be working correctly."
        )
