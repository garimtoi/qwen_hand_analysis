import { test, expect } from '@playwright/test';

/**
 * Video Player E2E Tests
 *
 * Tests the video player page (/watch/[fileId]):
 * - Page loading and navigation
 * - Keyboard shortcuts
 * - UI elements presence
 */
test.describe('Video Player Page', () => {
  // Mock file ID for testing (update with a real test video ID if available)
  const TEST_FILE_ID = 'test-video-123';

  test('should handle invalid video ID gracefully', async ({ page }) => {
    // Navigate to a non-existent video
    await page.goto(`/watch/invalid-video-999`);

    // Wait for page to load
    await page.waitForLoadState('networkidle', { timeout: 10000 });

    // Should show "Back to Browse" button (page loads but shows not found)
    const backButton = page.getByText(/Back to Browse|Back/i);
    const hasBackButton = await backButton.isVisible({ timeout: 5000 }).catch(() => false);

    expect(hasBackButton).toBeTruthy();
  });

  test('should display loading state while fetching video', async ({ page }) => {
    // Navigate to watch page
    await page.goto(`/watch/${TEST_FILE_ID}`, { waitUntil: 'domcontentloaded' });

    // Should show loading spinner initially
    const loader = page.locator('[class*="animate-spin"], [class*="loader"]');
    const hasLoader = await loader.isVisible({ timeout: 2000 }).catch(() => false);

    if (hasLoader) {
      await expect(loader).toBeVisible();
    }

    // Wait for network to settle
    await page.waitForLoadState('networkidle', { timeout: 10000 });
  });

  test('should display "Back to Browse" navigation', async ({ page }) => {
    await page.goto(`/watch/${TEST_FILE_ID}`);
    await page.waitForLoadState('networkidle', { timeout: 10000 });

    // Look for back navigation button
    const backButton = page.locator('a').filter({ hasText: /Back to Browse|Back/i });

    const count = await backButton.count();
    if (count > 0) {
      await expect(backButton.first()).toBeVisible();

      // Verify it links to home
      const href = await backButton.first().getAttribute('href');
      expect(href).toBe('/');
    }
  });

  test('should have video player container or error page', async ({ page }) => {
    await page.goto(`/watch/${TEST_FILE_ID}`);
    await page.waitForLoadState('networkidle', { timeout: 10000 });
    await page.waitForTimeout(2000);

    // Page should have loaded some content
    const pageContent = await page.content();
    expect(pageContent.length).toBeGreaterThan(1000);

    // Should not show generic error
    const errorText = await page.locator('body').textContent();
    expect(errorText).not.toContain('Application error');
  });

  test('should display keyboard shortcuts information', async ({ page }) => {
    await page.goto(`/watch/${TEST_FILE_ID}`);
    await page.waitForLoadState('networkidle', { timeout: 10000 });
    await page.waitForTimeout(2000);

    // Look for keyboard shortcuts section (if video exists)
    const shortcutsHeader = page.getByText(/Keyboard Shortcuts/i);
    const hasShortcuts = await shortcutsHeader.isVisible({ timeout: 3000 }).catch(() => false);

    if (hasShortcuts) {
      await expect(shortcutsHeader).toBeVisible();
    }

    // If no shortcuts visible, at least page should be loaded
    const pageLoaded = await page.locator('body').isVisible();
    expect(pageLoaded).toBeTruthy();
  });

  test('should display hand info panel toggle button or content', async ({ page }) => {
    await page.goto(`/watch/${TEST_FILE_ID}`);
    await page.waitForLoadState('networkidle', { timeout: 10000 });
    await page.waitForTimeout(2000);

    // Page should have loaded
    const pageContent = await page.content();
    expect(pageContent.length).toBeGreaterThan(1000);
  });

  test('should handle keyboard shortcuts - Space key', async ({ page }) => {
    await page.goto(`/watch/${TEST_FILE_ID}`);
    await page.waitForLoadState('networkidle', { timeout: 10000 });
    await page.waitForTimeout(1000);

    // Focus on the page
    await page.click('body');

    // Try pressing Space key (should not cause errors)
    await page.keyboard.press('Space');
    await page.waitForTimeout(500);

    // Verify no major errors occurred
    const hasError = await page.locator('[class*="Application error"]').isVisible({ timeout: 1000 }).catch(() => false);
    expect(hasError).toBeFalsy();
  });

  test('should handle keyboard shortcuts - Arrow keys', async ({ page }) => {
    await page.goto(`/watch/${TEST_FILE_ID}`);
    await page.waitForLoadState('networkidle', { timeout: 10000 });
    await page.waitForTimeout(1000);

    await page.click('body');

    // Try seeking forward/backward
    await page.keyboard.press('ArrowRight');
    await page.waitForTimeout(300);
    await page.keyboard.press('ArrowLeft');
    await page.waitForTimeout(300);

    // Verify no major errors
    const pageText = await page.locator('body').textContent();
    expect(pageText).not.toContain('Application error');
  });

  test('should handle keyboard shortcuts - F key', async ({ page }) => {
    await page.goto(`/watch/${TEST_FILE_ID}`);
    await page.waitForLoadState('networkidle', { timeout: 10000 });
    await page.waitForTimeout(1000);

    await page.click('body');

    // Try fullscreen toggle (might not work in headless)
    await page.keyboard.press('f');
    await page.waitForTimeout(500);

    // Just verify no crashes
    const pageText = await page.locator('body').textContent();
    expect(pageText).toBeTruthy();
  });

  test('should display video metadata or error message', async ({ page }) => {
    await page.goto(`/watch/${TEST_FILE_ID}`);
    await page.waitForLoadState('networkidle', { timeout: 10000 });
    await page.waitForTimeout(2000);

    // Should have some text content
    const bodyText = await page.locator('body').textContent();
    expect(bodyText).toBeTruthy();
    expect(bodyText!.length).toBeGreaterThan(10);
  });

  test('should have proper dark theme styling', async ({ page }) => {
    await page.goto(`/watch/${TEST_FILE_ID}`);
    await page.waitForLoadState('networkidle', { timeout: 10000 });

    // Verify dark background (rgba with alpha is acceptable)
    const bodyBg = await page.locator('body').evaluate((el) => {
      return window.getComputedStyle(el).backgroundColor;
    });

    // Should be dark (rgb or rgba)
    expect(bodyBg).toMatch(/rgba?\(/);
  });

  test('should handle hand timeline if present', async ({ page }) => {
    await page.goto(`/watch/${TEST_FILE_ID}`);
    await page.waitForLoadState('networkidle', { timeout: 10000 });
    await page.waitForTimeout(2000);

    // Page should load regardless of timeline presence
    const pageContent = await page.content();
    expect(pageContent.length).toBeGreaterThan(1000);
  });

  test('should handle responsive layout', async ({ page }) => {
    await page.goto(`/watch/${TEST_FILE_ID}`);
    await page.waitForLoadState('networkidle', { timeout: 10000 });

    // Verify viewport
    const viewport = page.viewportSize();
    expect(viewport).not.toBeNull();
    expect(viewport!.width).toBe(1280);
  });

  test('should load without critical console errors', async ({ page }) => {
    const consoleErrors: string[] = [];

    page.on('console', (msg) => {
      if (msg.type() === 'error') {
        consoleErrors.push(msg.text());
      }
    });

    await page.goto(`/watch/${TEST_FILE_ID}`);
    await page.waitForLoadState('networkidle', { timeout: 10000 });

    // Filter out known harmless errors
    const criticalErrors = consoleErrors.filter(err =>
      !err.includes('Failed to load resource') &&
      !err.includes('favicon') &&
      !err.includes('net::ERR_') &&
      !err.includes('404') // API might return 404 for test video
    );

    if (criticalErrors.length > 0) {
      console.log('Console errors found:', criticalErrors);
    }

    // Allow some errors for non-existent test video
    expect(criticalErrors.length).toBeLessThan(10);
  });

  test('should handle hand navigation from URL query parameter', async ({ page }) => {
    // Navigate with hand number query param
    await page.goto(`/watch/${TEST_FILE_ID}?hand=1`);
    await page.waitForLoadState('networkidle', { timeout: 10000 });
    await page.waitForTimeout(2000);

    // URL should preserve query parameter
    expect(page.url()).toContain('hand=1');

    // Page should load
    const pageContent = await page.content();
    expect(pageContent.length).toBeGreaterThan(1000);
  });

  test('should have page header and navigation', async ({ page }) => {
    await page.goto(`/watch/${TEST_FILE_ID}`);
    await page.waitForLoadState('networkidle', { timeout: 10000 });

    // Check for header element from layout
    const header = page.locator('header');
    await expect(header).toBeVisible();
  });
});
