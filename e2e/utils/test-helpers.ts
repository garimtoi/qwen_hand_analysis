/**
 * E2E Test Helper Utilities
 */

import { APIRequestContext, expect } from '@playwright/test';

/**
 * Poll an endpoint until a condition is met or timeout
 *
 * @param request - Playwright request context
 * @param url - URL to poll
 * @param condition - Function that returns true when condition is met
 * @param maxAttempts - Maximum number of attempts (default: 20)
 * @param intervalMs - Interval between attempts in ms (default: 1000)
 * @returns Response when condition is met
 */
export async function pollUntil(
  request: APIRequestContext,
  url: string,
  condition: (response: any) => boolean,
  maxAttempts: number = 20,
  intervalMs: number = 1000
): Promise<any> {
  for (let attempt = 1; attempt <= maxAttempts; attempt++) {
    const response = await request.get(url);
    const body = await response.json();

    if (condition(body)) {
      return body;
    }

    if (attempt < maxAttempts) {
      await sleep(intervalMs);
    }
  }

  throw new Error(`Polling timeout: condition not met after ${maxAttempts} attempts`);
}

/**
 * Sleep for specified milliseconds
 */
export function sleep(ms: number): Promise<void> {
  return new Promise(resolve => setTimeout(resolve, ms));
}

/**
 * Wait for job to complete (COMPLETED or FAILED status)
 *
 * @param request - Playwright request context
 * @param jobId - Job ID to monitor
 * @param timeoutMs - Maximum wait time in ms (default: 60000 = 1 minute)
 * @returns Final job status response
 */
export async function waitForJobCompletion(
  request: APIRequestContext,
  jobId: string,
  timeoutMs: number = 60000
): Promise<any> {
  const maxAttempts = Math.floor(timeoutMs / 2000); // Poll every 2 seconds

  return await pollUntil(
    request,
    `/api/jobs/${jobId}`,
    (body) => body.status === 'completed' || body.status === 'failed',
    maxAttempts,
    2000
  );
}

/**
 * Validate job response structure
 */
export function validateJobResponse(job: any) {
  expect(job).toHaveProperty('job_id');
  expect(job).toHaveProperty('status');
  expect(job).toHaveProperty('video_id');
  expect(job.status).toMatch(/pending|uploading|analyzing|refining|completed|failed/);
}

/**
 * Validate progress message structure
 */
export function validateProgressMessage(message: any) {
  expect(message).toHaveProperty('type');
  expect(message).toHaveProperty('job_id');
  expect(message).toHaveProperty('status');
  expect(message).toHaveProperty('progress');
  expect(message).toHaveProperty('message');
  expect(message.progress).toBeGreaterThanOrEqual(0);
  expect(message.progress).toBeLessThanOrEqual(100);
}

/**
 * Validate hand summary structure
 */
export function validateHandSummary(hand: any) {
  expect(hand).toHaveProperty('hand_id');
  expect(hand).toHaveProperty('hand_number');
  expect(hand).toHaveProperty('start_sec');
  expect(hand).toHaveProperty('end_sec');
  expect(hand).toHaveProperty('duration_sec');
  expect(hand).toHaveProperty('confidence');
  expect(hand.hand_number).toBeGreaterThan(0);
  expect(hand.confidence).toBeGreaterThanOrEqual(0);
  expect(hand.confidence).toBeLessThanOrEqual(1);
}
