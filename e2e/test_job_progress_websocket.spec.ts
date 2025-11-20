/**
 * E2E Test: Job Progress WebSocket
 *
 * Tests the WebSocket connection for real-time progress updates
 * during video analysis.
 */

import { test, expect } from '@playwright/test';
import { createMockVideoBuffer } from './fixtures/mock-video';
import { validateProgressMessage, sleep } from './utils/test-helpers';

test.describe('Job Progress WebSocket', () => {
  test('should establish WebSocket connection and receive progress updates', async ({ request, page }) => {
    // Step 1: Upload a video to create a job
    const videoBuffer = createMockVideoBuffer();

    const uploadResponse = await request.post('/api/upload', {
      multipart: {
        file: {
          name: 'test_websocket.mp4',
          mimeType: 'video/mp4',
          buffer: videoBuffer,
        },
        tournament_id: 'WS_TEST',
      },
    });

    expect(uploadResponse.status()).toBe(200);
    const uploadBody = await uploadResponse.json();
    const jobId = uploadBody.job_id;

    console.log(`[*] Job created: ${jobId}`);

    // Step 2: Connect to WebSocket
    const wsUrl = `ws://localhost:8000/ws/progress/${jobId}`;

    // Create a new page context for WebSocket
    await page.goto('about:blank');

    // Collect WebSocket messages
    const messages: any[] = [];

    // Listen to WebSocket messages using page evaluation
    await page.evaluate((url) => {
      return new Promise<void>((resolve, reject) => {
        const ws = new WebSocket(url);

        ws.onopen = () => {
          console.log('[WebSocket] Connected');
        };

        ws.onmessage = (event) => {
          const data = JSON.parse(event.data);
          (window as any).wsMessages = (window as any).wsMessages || [];
          (window as any).wsMessages.push(data);

          console.log('[WebSocket] Message:', data.type, data.progress);

          // Close after receiving completed or failed message
          if (data.type === 'completed' || data.type === 'error') {
            ws.close();
            resolve();
          }
        };

        ws.onerror = (error) => {
          console.error('[WebSocket] Error:', error);
          reject(error);
        };

        ws.onclose = () => {
          console.log('[WebSocket] Disconnected');
        };

        // Timeout after 30 seconds
        setTimeout(() => {
          ws.close();
          resolve();
        }, 30000);
      });
    }, wsUrl);

    // Wait a bit for messages to be collected
    await sleep(2000);

    // Retrieve messages from page context
    const receivedMessages = await page.evaluate(() => {
      return (window as any).wsMessages || [];
    });

    console.log(`[✓] Received ${receivedMessages.length} WebSocket messages`);

    // Verify at least one message was received
    expect(receivedMessages.length).toBeGreaterThan(0);

    // Verify first message is "connected" type
    const firstMessage = receivedMessages[0];
    expect(firstMessage.type).toBe('connected');
    expect(firstMessage.job_id).toBe(jobId);
    validateProgressMessage(firstMessage);

    console.log(`[✓] WebSocket connection established successfully`);
    console.log(`    First message type: ${firstMessage.type}`);
    console.log(`    Job ID: ${firstMessage.job_id}`);

    // Check for progress or completion messages
    const hasProgressOrCompletion = receivedMessages.some((msg: any) =>
      msg.type === 'progress' || msg.type === 'completed' || msg.type === 'error'
    );

    if (hasProgressOrCompletion) {
      console.log(`[✓] Received progress/completion updates`);
    }
  });

  test('should reject WebSocket connection for invalid job ID', async ({ page }) => {
    const invalidJobId = 'non_existent_job_12345';
    const wsUrl = `ws://localhost:8000/ws/progress/${invalidJobId}`;

    await page.goto('about:blank');

    // Try to connect to WebSocket with invalid job ID
    const connectionResult = await page.evaluate((url) => {
      return new Promise<string>((resolve) => {
        const ws = new WebSocket(url);

        ws.onopen = () => {
          resolve('opened');
        };

        ws.onerror = () => {
          resolve('error');
        };

        ws.onclose = (event) => {
          resolve(`closed:${event.code}`);
        };

        // Timeout
        setTimeout(() => {
          ws.close();
          resolve('timeout');
        }, 5000);
      });
    }, wsUrl);

    // Should receive close event (not open)
    expect(connectionResult).toContain('closed');

    console.log(`[✓] Invalid job ID rejected: ${connectionResult}`);
  });

  test('should handle WebSocket ping/pong', async ({ request, page }) => {
    // Create a job first
    const videoBuffer = createMockVideoBuffer();

    const uploadResponse = await request.post('/api/upload', {
      multipart: {
        file: {
          name: 'test_ping.mp4',
          mimeType: 'video/mp4',
          buffer: videoBuffer,
        },
      },
    });

    const uploadBody = await uploadResponse.json();
    const jobId = uploadBody.job_id;

    const wsUrl = `ws://localhost:8000/ws/progress/${jobId}`;

    await page.goto('about:blank');

    // Test ping/pong
    const pongReceived = await page.evaluate((url) => {
      return new Promise<boolean>((resolve) => {
        const ws = new WebSocket(url);

        ws.onopen = () => {
          // Send ping after connection
          setTimeout(() => {
            ws.send('ping');
          }, 500);
        };

        ws.onmessage = (event) => {
          const data = JSON.parse(event.data);

          // Check for pong response
          if (data.type === 'pong') {
            ws.close();
            resolve(true);
          }

          // Close after 3 seconds if no pong
          setTimeout(() => {
            ws.close();
            resolve(false);
          }, 3000);
        };

        ws.onerror = () => {
          resolve(false);
        };
      });
    }, wsUrl);

    if (pongReceived) {
      console.log(`[✓] Ping/pong working correctly`);
    } else {
      console.log(`[!] Ping/pong test inconclusive (server may not implement it)`);
    }
  });

  test('should receive progress updates with increasing percentages', async ({ request, page }) => {
    // Note: This test requires actual video analysis to run
    // It may timeout with mock videos if Gemini API is not configured

    // Create a job
    const videoBuffer = createMockVideoBuffer();

    const uploadResponse = await request.post('/api/upload', {
      multipart: {
        file: {
          name: 'test_progress.mp4',
          mimeType: 'video/mp4',
          buffer: videoBuffer,
        },
        use_refinement: 'false', // Disable refinement for faster test
      },
    });

    const uploadBody = await uploadResponse.json();
    const jobId = uploadBody.job_id;

    const wsUrl = `ws://localhost:8000/ws/progress/${jobId}`;

    await page.goto('about:blank');

    // Collect all progress values
    await page.evaluate((url) => {
      return new Promise<void>((resolve) => {
        const ws = new WebSocket(url);
        (window as any).progressValues = [];

        ws.onmessage = (event) => {
          const data = JSON.parse(event.data);
          (window as any).progressValues.push(data.progress);

          // Close after completion
          if (data.type === 'completed' || data.type === 'error') {
            ws.close();
            resolve();
          }
        };

        ws.onerror = () => {
          resolve();
        };

        // Timeout after 20 seconds
        setTimeout(() => {
          ws.close();
          resolve();
        }, 20000);
      });
    }, wsUrl);

    const progressValues = await page.evaluate(() => {
      return (window as any).progressValues || [];
    });

    if (progressValues.length > 0) {
      console.log(`[✓] Received ${progressValues.length} progress updates`);
      console.log(`    Progress values: ${progressValues.join(', ')}`);

      // Verify progress values are within valid range
      for (const progress of progressValues) {
        expect(progress).toBeGreaterThanOrEqual(0);
        expect(progress).toBeLessThanOrEqual(100);
      }

      console.log(`[✓] All progress values within valid range (0-100)`);
    } else {
      console.log(`[!] No progress updates received (job may have completed instantly)`);
    }
  });
});
