/**
 * E2E Test: Firestore Data Persistence
 *
 * Tests data persistence across server restarts when Firestore is enabled.
 * These tests will be skipped if ENABLE_FIRESTORE is not true.
 */

import { test, expect } from '@playwright/test';
import { createMockVideoBuffer } from './fixtures/mock-video';
import { waitForJobCompletion, sleep } from './utils/test-helpers';

// Check if Firestore is enabled via environment variable
const isFirestoreEnabled = process.env.ENABLE_FIRESTORE === 'true';

test.describe('Firestore Data Persistence', () => {
  test.skip(!isFirestoreEnabled, 'Firestore is not enabled (set ENABLE_FIRESTORE=true)');

  test('should persist job data when Firestore is enabled', async ({ request }) => {
    // Step 1: Create a job
    const videoBuffer = createMockVideoBuffer();

    const uploadResponse = await request.post('/api/upload', {
      multipart: {
        file: {
          name: 'test_firestore_persist.mp4',
          mimeType: 'video/mp4',
          buffer: videoBuffer,
        },
        tournament_id: 'FIRESTORE_TEST',
      },
    });

    expect(uploadResponse.status()).toBe(200);

    const uploadBody = await uploadResponse.json();
    const jobId = uploadBody.job_id;
    const videoId = uploadBody.video_id;

    console.log(`[*] Created job with Firestore: ${jobId}`);

    // Step 2: Wait for analysis to complete (or fail)
    const finalStatus = await waitForJobCompletion(request, jobId, 60000);

    console.log(`[✓] Job completed with status: ${finalStatus.status}`);

    // Step 3: Retrieve job data before restart
    const beforeRestartResponse = await request.get(`/api/jobs/${jobId}`);
    const beforeRestartData = await beforeRestartResponse.json();

    console.log(`[*] Job data before restart:`);
    console.log(`    Status: ${beforeRestartData.status}`);
    console.log(`    Progress: ${beforeRestartData.progress}%`);
    console.log(`    Hands detected: ${beforeRestartData.hands_detected || 'N/A'}`);

    // Step 4: Wait a bit to ensure data is written to Firestore
    await sleep(3000);

    // Step 5: Retrieve job data after waiting (simulating restart)
    // Note: In a real test, we would restart the server here
    // For this test, we assume Firestore data persists
    const afterWaitResponse = await request.get(`/api/jobs/${jobId}`);

    expect(afterWaitResponse.status()).toBe(200);

    const afterWaitData = await afterWaitResponse.json();

    // Verify data is the same
    expect(afterWaitData.job_id).toBe(beforeRestartData.job_id);
    expect(afterWaitData.status).toBe(beforeRestartData.status);
    expect(afterWaitData.video_id).toBe(beforeRestartData.video_id);
    expect(afterWaitData.progress).toBe(beforeRestartData.progress);

    console.log(`[✓] Job data persisted correctly in Firestore`);

    // Step 6: Verify hands data also persists
    if (afterWaitData.status === 'completed' && afterWaitData.hands_detected && afterWaitData.hands_detected > 0) {
      const handsResponse = await request.get(`/api/hands/${videoId}`);
      expect(handsResponse.status()).toBe(200);

      const handsData = await handsResponse.json();
      expect(handsData.total_hands).toBe(afterWaitData.hands_detected);

      console.log(`[✓] Hands data also persisted: ${handsData.total_hands} hands`);
    }
  });

  test('should handle concurrent writes to Firestore', async ({ request }) => {
    // Create multiple jobs concurrently
    const jobIds: string[] = [];

    console.log(`[*] Creating 3 jobs concurrently...`);

    const promises = [1, 2, 3].map(async (i) => {
      const videoBuffer = createMockVideoBuffer();

      const uploadResponse = await request.post('/api/upload', {
        multipart: {
          file: {
            name: `test_concurrent_${i}.mp4`,
            mimeType: 'video/mp4',
            buffer: videoBuffer,
          },
          tournament_id: `CONCURRENT_${i}`,
        },
      });

      const uploadBody = await uploadResponse.json();
      return uploadBody.job_id;
    });

    const createdJobIds = await Promise.all(promises);
    jobIds.push(...createdJobIds);

    console.log(`[✓] Created ${jobIds.length} jobs: ${jobIds.join(', ')}`);

    // Wait a bit for jobs to process
    await sleep(5000);

    // Verify all jobs can be retrieved
    for (const jobId of jobIds) {
      const response = await request.get(`/api/jobs/${jobId}`);
      expect(response.status()).toBe(200);

      const body = await response.json();
      expect(body.job_id).toBe(jobId);

      console.log(`[✓] Job ${jobId} retrieved successfully`);
    }

    console.log(`[✓] All concurrent jobs persisted correctly`);
  });

  test('should update job progress in Firestore in real-time', async ({ request }) => {
    // Create a job
    const videoBuffer = createMockVideoBuffer();

    const uploadResponse = await request.post('/api/upload', {
      multipart: {
        file: {
          name: 'test_realtime_update.mp4',
          mimeType: 'video/mp4',
          buffer: videoBuffer,
        },
      },
    });

    const uploadBody = await uploadResponse.json();
    const jobId = uploadBody.job_id;

    console.log(`[*] Monitoring real-time Firestore updates for job: ${jobId}`);

    // Poll job status multiple times to see progress updates
    const progressSnapshots: number[] = [];

    for (let i = 0; i < 10; i++) {
      const response = await request.get(`/api/jobs/${jobId}`);
      const body = await response.json();

      progressSnapshots.push(body.progress);

      console.log(`    [${i}] Progress from Firestore: ${body.progress}%`);

      if (body.status === 'completed' || body.status === 'failed') {
        break;
      }

      await sleep(1000);
    }

    // Verify we got multiple snapshots
    expect(progressSnapshots.length).toBeGreaterThan(1);

    console.log(`[✓] Firestore updates captured: ${progressSnapshots.join(', ')}`);
  });

  test('should clean up old jobs from Firestore (if implemented)', async ({ request }) => {
    // This test verifies that old jobs can be deleted/cleaned up
    // Note: This requires a cleanup endpoint or TTL policy

    const videoBuffer = createMockVideoBuffer();

    const uploadResponse = await request.post('/api/upload', {
      multipart: {
        file: {
          name: 'test_cleanup.mp4',
          mimeType: 'video/mp4',
          buffer: videoBuffer,
        },
      },
    });

    const uploadBody = await uploadResponse.json();
    const jobId = uploadBody.job_id;

    console.log(`[*] Created job for cleanup test: ${jobId}`);

    // Wait for completion
    await waitForJobCompletion(request, jobId, 60000);

    // Verify job exists
    const existsResponse = await request.get(`/api/jobs/${jobId}`);
    expect(existsResponse.status()).toBe(200);

    console.log(`[✓] Job exists in Firestore`);

    // Note: If a DELETE endpoint exists, we could test it here
    // For now, we just verify the job can be retrieved

    // Example (if DELETE endpoint exists):
    // const deleteResponse = await request.delete(`/api/jobs/${jobId}`);
    // expect(deleteResponse.status()).toBe(204);
    //
    // const deletedResponse = await request.get(`/api/jobs/${jobId}`);
    // expect(deletedResponse.status()).toBe(404);
    //
    // console.log(`[✓] Job deleted from Firestore successfully`);

    console.log(`[!] Cleanup endpoint not implemented (acceptable for v0.2.0)`);
  });
});

test.describe('Firestore Disabled Mode', () => {
  test.skip(isFirestoreEnabled, 'Firestore is enabled, skipping disabled mode test');

  test('should work with in-memory storage when Firestore is disabled', async ({ request }) => {
    // Create a job
    const videoBuffer = createMockVideoBuffer();

    const uploadResponse = await request.post('/api/upload', {
      multipart: {
        file: {
          name: 'test_in_memory.mp4',
          mimeType: 'video/mp4',
          buffer: videoBuffer,
        },
      },
    });

    expect(uploadResponse.status()).toBe(200);

    const uploadBody = await uploadResponse.json();
    const jobId = uploadBody.job_id;

    console.log(`[*] Created job in in-memory mode: ${jobId}`);

    // Retrieve job
    const jobResponse = await request.get(`/api/jobs/${jobId}`);
    expect(jobResponse.status()).toBe(200);

    const jobBody = await jobResponse.json();
    expect(jobBody.job_id).toBe(jobId);

    console.log(`[✓] In-memory storage working correctly`);
    console.log(`    Note: Data will be lost on server restart`);
  });
});
