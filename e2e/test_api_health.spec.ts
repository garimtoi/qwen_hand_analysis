/**
 * E2E Test: API Health Check
 *
 * Simple test to verify the API server is running and responding.
 */

import { test, expect } from '@playwright/test';

test.describe('API Health Check', () => {
  test('should return healthy status', async ({ request }) => {
    const response = await request.get('/health');

    expect(response.status()).toBe(200);

    const body = await response.json();

    expect(body).toHaveProperty('status');
    expect(body.status).toBe('healthy');

    console.log(`[✓] API health check passed`);
    console.log(`    Status: ${body.status}`);
    console.log(`    Gemini API: ${body.gemini_api || 'N/A'}`);
  });

  test('should return API information from root endpoint', async ({ request }) => {
    const response = await request.get('/');

    expect(response.status()).toBe(200);

    const body = await response.json();

    expect(body).toHaveProperty('service');
    expect(body).toHaveProperty('version');
    expect(body).toHaveProperty('status');
    expect(body).toHaveProperty('endpoints');

    expect(body.service).toContain('Poker Video Analysis');
    expect(body.status).toBe('running');

    console.log(`[✓] API root endpoint check passed`);
    console.log(`    Service: ${body.service}`);
    console.log(`    Version: ${body.version}`);
    console.log(`    Endpoints: ${Object.keys(body.endpoints).join(', ')}`);
  });
});
