import { defineConfig, devices } from '@playwright/test';
import * as path from 'path';

/**
 * Use-case (E2E) suite for Grocy - SE3002 SQE project.
 * Start the instance first:   python -I tests/team/scripts/grocyctl.py up e2e 18082
 * Run (from tests/team):      npx playwright test -c e2e/playwright.config.ts
 * Every test restores the golden DB (fixture freshDb), so the suite must run serially (workers: 1).
 */
const evidence = path.resolve(__dirname, '..', '..', '..', 'docs', 'sqe', 'evidence', 'e2e');

export default defineConfig({
  testDir: __dirname,
  testMatch: /member\d-[^/\\]+[/\\]uc0\d\.spec\.ts$/,
  fullyParallel: false,
  workers: 1,
  retries: 0,
  forbidOnly: !!process.env.CI,
  timeout: 60_000,
  expect: { timeout: 10_000 },
  outputDir: path.join(evidence, 'test-results'),
  reporter: [
    ['list'],
    ['html', { outputFolder: path.join(evidence, 'html-report'), open: 'never' }],
    ['junit', { outputFile: path.join(evidence, 'junit-e2e.xml') }],
    ['json', { outputFile: path.join(evidence, 'results-e2e.json') }],
  ],
  use: {
    baseURL: process.env.GROCY_E2E_BASE_URL ?? 'http://127.0.0.1:18082',
    // Grocy's PHP side runs in UTC by default; the browser must use the same zone so that the
    // client-side due-date prefill and the server agree on "today".
    timezoneId: process.env.GROCY_E2E_TZ ?? 'UTC',
    locale: 'en-US',
    viewport: { width: 1280, height: 900 },
    screenshot: 'only-on-failure',
    trace: 'retain-on-failure',
    video: 'off',
    actionTimeout: 15_000,
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'], viewport: { width: 1280, height: 900 } } }],
});
