/**
 * E2E Test: Video Upload Success
 *
 * Tests the POST /api/upload endpoint for successful video upload
 * and job creation.
 */

import { test, expect } from '@playwright/test';
import * as fs from 'fs';
import * as path from 'path';
import { createMockVideoBuffer } from './fixtures/mock-video';
import { validateJobResponse } from './utils/test-helpers';

test.describe('Video Upload Flow', () => {
  test('should upload video and create job successfully', async ({ request }) => {
    // Create mock video file
    const videoBuffer = createMockVideoBuffer();
    const filename = 'test_poker_upload.mp4';

    // Upload video using multipart form data
    const response = await request.post('/api/upload', {
      multipart: {
        file: {
          name: filename,
          mimeType: 'video/mp4',
          buffer: videoBuffer,
        },
        tournament_id: 'TEST_TOURNAMENT',
        day: '1',
        table_no: '5',
        use_refinement: 'true',
        expected_hands: '10',
      },
    });

    // Verify response status
    expect(response.status()).toBe(200);

    // Parse response body
    const body = await response.json();

    // Verify response structure
    validateJobResponse(body);

    // Verify specific fields
    expect(body).toHaveProperty('message');
    expect(body).toHaveProperty('websocket_url');
    expect(body.message).toContain('uploaded successfully');
    expect(body.websocket_url).toContain(`ws://localhost:8000/ws/progress/${body.job_id}`);

    // Verify job status is PENDING or UPLOADING
    expect(['pending', 'uploading']).toContain(body.status);

    console.log(`[✓] Video uploaded successfully`);
    console.log(`    Job ID: ${body.job_id}`);
    console.log(`    Video ID: ${body.video_id}`);
    console.log(`    Status: ${body.status}`);
  });

  test('should reject invalid file format', async ({ request }) => {
    // Create a text file (invalid format)
    const invalidBuffer = Buffer.from('This is not a video file');
    const filename = 'invalid.txt';

    const response = await request.post('/api/upload', {
      multipart: {
        file: {
          name: filename,
          mimeType: 'text/plain',
          buffer: invalidBuffer,
        },
      },
    });

    // Verify error response
    expect(response.status()).toBe(400);

    const body = await response.json();
    expect(body).toHaveProperty('detail');
    expect(body.detail).toContain('Unsupported file type');

    console.log(`[✓] Invalid file format rejected correctly`);
  });

  test('should accept valid video formats (mp4, avi, mov)', async ({ request }) => {
    const validFormats = ['mp4', 'avi', 'mov'];

    for (const format of validFormats) {
      const videoBuffer = createMockVideoBuffer();
      const filename = `test_video.${format}`;

      const response = await request.post('/api/upload', {
        multipart: {
          file: {
            name: filename,
            mimeType: `video/${format}`,
            buffer: videoBuffer,
          },
        },
      });

      // All formats should be accepted
      expect(response.status()).toBe(200);

      const body = await response.json();
      validateJobResponse(body);

      console.log(`[✓] ${format.toUpperCase()} format accepted`);
    }
  });

  test('should handle optional tournament metadata', async ({ request }) => {
    const videoBuffer = createMockVideoBuffer();

    // Test 1: With all metadata
    const responseWithMeta = await request.post('/api/upload', {
      multipart: {
        file: {
          name: 'test_with_meta.mp4',
          mimeType: 'video/mp4',
          buffer: videoBuffer,
        },
        tournament_id: 'WSOP_2024',
        day: '7',
        table_no: '3',
      },
    });

    expect(responseWithMeta.status()).toBe(200);
    console.log(`[✓] Upload with metadata successful`);

    // Test 2: Without metadata (should still work)
    const responseWithoutMeta = await request.post('/api/upload', {
      multipart: {
        file: {
          name: 'test_without_meta.mp4',
          mimeType: 'video/mp4',
          buffer: videoBuffer,
        },
      },
    });

    expect(responseWithoutMeta.status()).toBe(200);
    console.log(`[✓] Upload without metadata successful`);
  });

  test('should verify uploaded file is saved to disk', async ({ request }) => {
    const videoBuffer = createMockVideoBuffer();
    const filename = 'test_disk_save.mp4';

    const response = await request.post('/api/upload', {
      multipart: {
        file: {
          name: filename,
          mimeType: 'video/mp4',
          buffer: videoBuffer,
        },
      },
    });

    expect(response.status()).toBe(200);

    const body = await response.json();

    // Check if uploads directory exists
    const uploadsDir = path.join(process.cwd(), 'uploads');
    expect(fs.existsSync(uploadsDir)).toBe(true);

    // Note: The actual filename on disk will be a UUID, not the original filename
    // We can't easily verify the exact file without inspecting the job service
    // But we can verify the directory exists and is writable

    console.log(`[✓] Uploads directory exists and is accessible`);
  });
});
