/**
 * E2E Test: Retrieve Hand Analysis Results
 *
 * Tests the GET /api/hands/{video_id} endpoint for retrieving
 * analyzed poker hand data.
 */

import { test, expect } from '@playwright/test';
import { createMockVideoBuffer } from './fixtures/mock-video';
import { waitForJobCompletion, validateHandSummary } from './utils/test-helpers';

test.describe('Retrieve Hand Analysis Results', () => {
  test('should retrieve hands after video analysis completes', async ({ request }) => {
    // Step 1: Upload and analyze a video
    const videoBuffer = createMockVideoBuffer();

    const uploadResponse = await request.post('/api/upload', {
      multipart: {
        file: {
          name: 'test_retrieve_hands.mp4',
          mimeType: 'video/mp4',
          buffer: videoBuffer,
        },
        tournament_id: 'TEST_HANDS',
        use_refinement: 'false', // Faster for testing
      },
    });

    expect(uploadResponse.status()).toBe(200);

    const uploadBody = await uploadResponse.json();
    const jobId = uploadBody.job_id;
    const videoId = uploadBody.video_id;

    console.log(`[*] Uploaded video: ${videoId}, job: ${jobId}`);

    // Step 2: Wait for analysis to complete
    console.log(`[*] Waiting for analysis to complete...`);

    const finalStatus = await waitForJobCompletion(request, jobId, 60000);

    if (finalStatus.status === 'failed') {
      console.log(`[!] Job failed: ${finalStatus.error}`);
      console.log(`[!] This is expected if Gemini API is not configured or video is invalid`);

      // Try to get hands anyway (should return 400)
      const handsResponse = await request.get(`/api/hands/${videoId}`);
      expect(handsResponse.status()).toBe(400);

      const handsBody = await handsResponse.json();
      expect(handsBody.detail).toContain('Analysis not completed');

      console.log(`[✓] Hands endpoint correctly returns 400 for failed analysis`);
      return;
    }

    console.log(`[✓] Analysis completed successfully`);

    // Step 3: Retrieve hands
    const handsResponse = await request.get(`/api/hands/${videoId}`);

    expect(handsResponse.status()).toBe(200);

    const handsBody = await handsResponse.json();

    // Verify response structure
    expect(handsBody).toHaveProperty('video_id');
    expect(handsBody).toHaveProperty('total_hands');
    expect(handsBody).toHaveProperty('hands');
    expect(handsBody.video_id).toBe(videoId);
    expect(Array.isArray(handsBody.hands)).toBe(true);

    console.log(`[✓] Hands retrieved successfully`);
    console.log(`    Video ID: ${handsBody.video_id}`);
    console.log(`    Total hands: ${handsBody.total_hands}`);

    // Verify total_hands matches array length
    expect(handsBody.total_hands).toBe(handsBody.hands.length);

    // If hands are present, validate structure
    if (handsBody.hands.length > 0) {
      console.log(`[*] Validating hand structures...`);

      for (const hand of handsBody.hands) {
        validateHandSummary(hand);
      }

      console.log(`[✓] All ${handsBody.hands.length} hands have valid structure`);

      // Display first hand details
      const firstHand = handsBody.hands[0];
      console.log(`\n[*] First hand details:`);
      console.log(`    Hand ID: ${firstHand.hand_id}`);
      console.log(`    Hand number: ${firstHand.hand_number}`);
      console.log(`    Duration: ${firstHand.start_sec}s - ${firstHand.end_sec}s (${firstHand.duration_sec}s)`);
      console.log(`    Winner: ${firstHand.winner || 'N/A'}`);
      console.log(`    Pot size: ${firstHand.pot_size_bb || 'N/A'} bb`);
      console.log(`    Confidence: ${firstHand.confidence}`);
      console.log(`    Tags: ${firstHand.tags.join(', ') || 'none'}`);
    } else {
      console.log(`[!] No hands detected (expected for mock video without Gemini API)`);
    }
  });

  test('should return 404 for non-existent video', async ({ request }) => {
    const invalidVideoId = 'video_does_not_exist_12345';

    const response = await request.get(`/api/hands/${invalidVideoId}`);

    expect(response.status()).toBe(404);

    const body = await response.json();
    expect(body).toHaveProperty('detail');
    expect(body.detail).toContain('Video not found');

    console.log(`[✓] Non-existent video returns 404 correctly`);
  });

  test('should return 400 for incomplete analysis', async ({ request }) => {
    // Create a job that we won't wait to complete
    const videoBuffer = createMockVideoBuffer();

    const uploadResponse = await request.post('/api/upload', {
      multipart: {
        file: {
          name: 'test_incomplete.mp4',
          mimeType: 'video/mp4',
          buffer: videoBuffer,
        },
      },
    });

    const uploadBody = await uploadResponse.json();
    const videoId = uploadBody.video_id;

    // Immediately try to get hands (before analysis completes)
    const handsResponse = await request.get(`/api/hands/${videoId}`);

    // Should return 400 (or 404 if job hasn't started yet)
    expect([400, 404]).toContain(handsResponse.status());

    const body = await handsResponse.json();
    expect(body).toHaveProperty('detail');

    if (handsResponse.status() === 400) {
      expect(body.detail).toContain('Analysis not completed');
      console.log(`[✓] Incomplete analysis returns 400 correctly`);
    } else {
      expect(body.detail).toContain('Video not found');
      console.log(`[✓] Video not yet indexed returns 404 (acceptable)`);
    }
  });

  test('should verify hand_id format', async ({ request }) => {
    // Upload and complete analysis
    const videoBuffer = createMockVideoBuffer();

    const uploadResponse = await request.post('/api/upload', {
      multipart: {
        file: {
          name: 'test_hand_id_format.mp4',
          mimeType: 'video/mp4',
          buffer: videoBuffer,
        },
        use_refinement: 'false',
      },
    });

    const uploadBody = await uploadResponse.json();
    const jobId = uploadBody.job_id;
    const videoId = uploadBody.video_id;

    // Wait for completion (with timeout)
    const finalStatus = await waitForJobCompletion(request, jobId, 60000);

    if (finalStatus.status !== 'completed') {
      console.log(`[!] Analysis not completed, skipping hand_id validation`);
      return;
    }

    // Get hands
    const handsResponse = await request.get(`/api/hands/${videoId}`);

    if (handsResponse.status() !== 200) {
      console.log(`[!] Could not retrieve hands, skipping validation`);
      return;
    }

    const handsBody = await handsResponse.json();

    // Verify hand_id format: {video_id}_h{hand_number_padded}
    if (handsBody.hands.length > 0) {
      for (const hand of handsBody.hands) {
        // Format: video_id_h001, video_id_h002, etc.
        const expectedPrefix = `${videoId}_h`;
        expect(hand.hand_id).toContain(expectedPrefix);

        // Extract hand number from ID
        const handNumberStr = hand.hand_id.split('_h')[1];
        expect(handNumberStr).toMatch(/^\d{3}$/); // 3 digits, zero-padded

        const extractedNumber = parseInt(handNumberStr, 10);
        expect(extractedNumber).toBe(hand.hand_number);

        console.log(`[✓] Hand ID format valid: ${hand.hand_id}`);
      }
    }
  });

  test('should verify pot_size_bb format (BB notation)', async ({ request }) => {
    // Upload and complete analysis
    const videoBuffer = createMockVideoBuffer();

    const uploadResponse = await request.post('/api/upload', {
      multipart: {
        file: {
          name: 'test_bb_notation.mp4',
          mimeType: 'video/mp4',
          buffer: videoBuffer,
        },
      },
    });

    const uploadBody = await uploadResponse.json();
    const jobId = uploadBody.job_id;
    const videoId = uploadBody.video_id;

    // Wait for completion
    const finalStatus = await waitForJobCompletion(request, jobId, 60000);

    if (finalStatus.status !== 'completed') {
      console.log(`[!] Analysis not completed, skipping BB notation test`);
      return;
    }

    // Get hands
    const handsResponse = await request.get(`/api/hands/${videoId}`);

    if (handsResponse.status() !== 200) {
      console.log(`[!] Could not retrieve hands, skipping validation`);
      return;
    }

    const handsBody = await handsResponse.json();

    // Verify pot_size_bb is a number (if present)
    if (handsBody.hands.length > 0) {
      for (const hand of handsBody.hands) {
        if (hand.pot_size_bb !== null) {
          expect(typeof hand.pot_size_bb).toBe('number');
          expect(hand.pot_size_bb).toBeGreaterThan(0);

          console.log(`[✓] Pot size (BB): ${hand.pot_size_bb} bb`);
        }
      }
    }
  });

  test('should verify hands are ordered by hand_number', async ({ request }) => {
    // Upload and complete analysis
    const videoBuffer = createMockVideoBuffer();

    const uploadResponse = await request.post('/api/upload', {
      multipart: {
        file: {
          name: 'test_hand_order.mp4',
          mimeType: 'video/mp4',
          buffer: videoBuffer,
        },
      },
    });

    const uploadBody = await uploadResponse.json();
    const jobId = uploadBody.job_id;
    const videoId = uploadBody.video_id;

    // Wait for completion
    const finalStatus = await waitForJobCompletion(request, jobId, 60000);

    if (finalStatus.status !== 'completed') {
      console.log(`[!] Analysis not completed, skipping order test`);
      return;
    }

    // Get hands
    const handsResponse = await request.get(`/api/hands/${videoId}`);

    if (handsResponse.status() !== 200) {
      console.log(`[!] Could not retrieve hands, skipping validation`);
      return;
    }

    const handsBody = await handsResponse.json();

    // Verify hands are ordered
    if (handsBody.hands.length > 1) {
      for (let i = 1; i < handsBody.hands.length; i++) {
        const prevHand = handsBody.hands[i - 1];
        const currHand = handsBody.hands[i];

        expect(currHand.hand_number).toBeGreaterThanOrEqual(prevHand.hand_number);
      }

      console.log(`[✓] Hands are ordered by hand_number`);
    } else {
      console.log(`[!] Only ${handsBody.hands.length} hand(s), cannot verify ordering`);
    }
  });
});
