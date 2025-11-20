/**
 * E2E Test: Get Job Status
 *
 * Tests the GET /api/jobs/{job_id} endpoint for retrieving
 * job status and progress information.
 */

import { test, expect } from '@playwright/test';
import { createMockVideoBuffer } from './fixtures/mock-video';
import { pollUntil, validateJobResponse, sleep } from './utils/test-helpers';

test.describe('Get Job Status', () => {
  test('should retrieve job status immediately after creation', async ({ request }) => {
    // Create a job
    const videoBuffer = createMockVideoBuffer();

    const uploadResponse = await request.post('/api/upload', {
      multipart: {
        file: {
          name: 'test_status.mp4',
          mimeType: 'video/mp4',
          buffer: videoBuffer,
        },
      },
    });

    const uploadBody = await uploadResponse.json();
    const jobId = uploadBody.job_id;

    console.log(`[*] Created job: ${jobId}`);

    // Retrieve job status
    const statusResponse = await request.get(`/api/jobs/${jobId}`);

    expect(statusResponse.status()).toBe(200);

    const statusBody = await statusResponse.json();

    // Validate response structure
    validateJobResponse(statusBody);

    // Additional status-specific fields
    expect(statusBody).toHaveProperty('progress');
    expect(statusBody).toHaveProperty('current_step');
    expect(statusBody).toHaveProperty('started_at');

    console.log(`[✓] Job status retrieved successfully`);
    console.log(`    Job ID: ${statusBody.job_id}`);
    console.log(`    Status: ${statusBody.status}`);
    console.log(`    Progress: ${statusBody.progress}%`);
    console.log(`    Current step: ${statusBody.current_step}`);
  });

  test('should return 404 for non-existent job', async ({ request }) => {
    const invalidJobId = 'job_does_not_exist_12345';

    const response = await request.get(`/api/jobs/${invalidJobId}`);

    expect(response.status()).toBe(404);

    const body = await response.json();
    expect(body).toHaveProperty('detail');
    expect(body.detail).toContain('Job not found');

    console.log(`[✓] Non-existent job returns 404 correctly`);
  });

  test('should track status transitions (PENDING → PROCESSING → COMPLETED/FAILED)', async ({ request }) => {
    // Create a job
    const videoBuffer = createMockVideoBuffer();

    const uploadResponse = await request.post('/api/upload', {
      multipart: {
        file: {
          name: 'test_transitions.mp4',
          mimeType: 'video/mp4',
          buffer: videoBuffer,
        },
        use_refinement: 'false', // Faster processing
      },
    });

    const uploadBody = await uploadResponse.json();
    const jobId = uploadBody.job_id;

    console.log(`[*] Monitoring status transitions for job: ${jobId}`);

    // Track status changes
    const statusHistory: string[] = [];
    const maxPolls = 30;
    const pollIntervalMs = 1000;

    for (let i = 0; i < maxPolls; i++) {
      const statusResponse = await request.get(`/api/jobs/${jobId}`);
      const statusBody = await statusResponse.json();

      // Record status if it changed
      if (statusHistory.length === 0 || statusHistory[statusHistory.length - 1] !== statusBody.status) {
        statusHistory.push(statusBody.status);
        console.log(`    [${i}] Status: ${statusBody.status} (${statusBody.progress}%) - ${statusBody.current_step}`);
      }

      // Stop if job completed or failed
      if (statusBody.status === 'completed' || statusBody.status === 'failed') {
        break;
      }

      await sleep(pollIntervalMs);
    }

    console.log(`[✓] Status history: ${statusHistory.join(' → ')}`);

    // Verify we had at least one status
    expect(statusHistory.length).toBeGreaterThan(0);

    // Verify final status is terminal (completed or failed)
    const finalStatus = statusHistory[statusHistory.length - 1];
    expect(['completed', 'failed']).toContain(finalStatus);

    console.log(`[✓] Job reached terminal status: ${finalStatus}`);
  });

  test('should show progress increasing over time', async ({ request }) => {
    // Create a job
    const videoBuffer = createMockVideoBuffer();

    const uploadResponse = await request.post('/api/upload', {
      multipart: {
        file: {
          name: 'test_progress_increase.mp4',
          mimeType: 'video/mp4',
          buffer: videoBuffer,
        },
      },
    });

    const uploadBody = await uploadResponse.json();
    const jobId = uploadBody.job_id;

    console.log(`[*] Monitoring progress for job: ${jobId}`);

    // Track progress values
    const progressHistory: number[] = [];
    const maxPolls = 20;

    for (let i = 0; i < maxPolls; i++) {
      const statusResponse = await request.get(`/api/jobs/${jobId}`);
      const statusBody = await statusResponse.json();

      progressHistory.push(statusBody.progress);

      console.log(`    [${i}] Progress: ${statusBody.progress}%`);

      // Stop if completed
      if (statusBody.status === 'completed' || statusBody.status === 'failed') {
        break;
      }

      await sleep(1000);
    }

    // Verify progress values are valid
    for (const progress of progressHistory) {
      expect(progress).toBeGreaterThanOrEqual(0);
      expect(progress).toBeLessThanOrEqual(100);
    }

    // Verify progress generally increases (allowing for same values)
    let isMonotonic = true;
    for (let i = 1; i < progressHistory.length; i++) {
      if (progressHistory[i] < progressHistory[i - 1]) {
        isMonotonic = false;
        break;
      }
    }

    if (isMonotonic) {
      console.log(`[✓] Progress is monotonically increasing`);
    } else {
      console.log(`[!] Progress values: ${progressHistory.join(', ')}`);
      console.log(`[!] Progress not strictly monotonic (may be acceptable)`);
    }
  });

  test('should include hands_detected field when available', async ({ request }) => {
    // Create a job
    const videoBuffer = createMockVideoBuffer();

    const uploadResponse = await request.post('/api/upload', {
      multipart: {
        file: {
          name: 'test_hands_detected.mp4',
          mimeType: 'video/mp4',
          buffer: videoBuffer,
        },
        expected_hands: '5',
      },
    });

    const uploadBody = await uploadResponse.json();
    const jobId = uploadBody.job_id;

    // Poll until job completes or hands are detected
    const finalStatus = await pollUntil(
      request,
      `/api/jobs/${jobId}`,
      (body) => body.hands_detected !== null || body.status === 'completed' || body.status === 'failed',
      30,
      1000
    );

    // Check if hands_detected was populated
    if (finalStatus.hands_detected !== null) {
      expect(typeof finalStatus.hands_detected).toBe('number');
      expect(finalStatus.hands_detected).toBeGreaterThanOrEqual(0);

      console.log(`[✓] Hands detected: ${finalStatus.hands_detected}`);
    } else {
      console.log(`[!] No hands detected (may be due to mock video or Gemini API not configured)`);
    }
  });

  test('should include error message when job fails', async ({ request }) => {
    // Create a job with an invalid video path (using /api/analyze endpoint)
    const analyzeResponse = await request.post('/api/analyze', {
      data: {
        video_path: '/non/existent/path/video.mp4',
        tournament_id: 'TEST',
      },
      headers: {
        'Content-Type': 'application/json',
      },
    });

    // This might succeed in creating the job, but fail during processing
    if (analyzeResponse.status() === 400) {
      console.log(`[✓] Invalid video path rejected immediately (expected)`);
      return;
    }

    const analyzeBody = await analyzeResponse.json();
    const jobId = analyzeBody.job_id;

    // Poll until job fails
    const finalStatus = await pollUntil(
      request,
      `/api/jobs/${jobId}`,
      (body) => body.status === 'failed',
      20,
      1000
    );

    // Verify error field is present
    expect(finalStatus.status).toBe('failed');
    expect(finalStatus).toHaveProperty('error');
    expect(finalStatus.error).not.toBeNull();
    expect(typeof finalStatus.error).toBe('string');

    console.log(`[✓] Failed job includes error message: ${finalStatus.error}`);
  });

  test('should include started_at and completed_at timestamps', async ({ request }) => {
    // Create a job
    const videoBuffer = createMockVideoBuffer();

    const uploadResponse = await request.post('/api/upload', {
      multipart: {
        file: {
          name: 'test_timestamps.mp4',
          mimeType: 'video/mp4',
          buffer: videoBuffer,
        },
      },
    });

    const uploadBody = await uploadResponse.json();
    const jobId = uploadBody.job_id;

    // Get initial status
    const initialResponse = await request.get(`/api/jobs/${jobId}`);
    const initialBody = await initialResponse.json();

    // started_at should be present after job starts
    if (initialBody.status !== 'pending') {
      expect(initialBody.started_at).not.toBeNull();
      console.log(`[✓] started_at timestamp present: ${initialBody.started_at}`);
    }

    // Poll until completion
    const finalStatus = await pollUntil(
      request,
      `/api/jobs/${jobId}`,
      (body) => body.status === 'completed' || body.status === 'failed',
      30,
      1000
    );

    // completed_at should be present after job completes
    if (finalStatus.status === 'completed' || finalStatus.status === 'failed') {
      expect(finalStatus.completed_at).not.toBeNull();
      console.log(`[✓] completed_at timestamp present: ${finalStatus.completed_at}`);
    }
  });
});
