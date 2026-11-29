/**
 * Area 3a — usability & accessibility: Playwright task tests for W1 (purchase) and W2 (consume).
 *
 * Run from tests/team:
 *   npx playwright test -c usability/playwright.config.ts
 *
 * Environment:
 *   UX_BASE_URL    Grocy base URL (default http://127.0.0.1:18083 — the "ux" instance)
 *   UX_INSTANCE    grocyctl instance name used for the golden-DB reset (default "ux")
 *   UX_SKIP_RESET  "1" = do not reset the database before each test (e.g. when CI manages it)
 *   PYTHON         Python interpreter for grocyctl.py (default "python" on Windows, "python3" elsewhere)
 */
import { defineConfig, devices } from '@playwright/test';
import path from 'node:path';

const EVIDENCE = path.resolve(__dirname, '../../../docs/sqe/evidence/area3/usability/playwright');

export default defineConfig({
  testDir: __dirname,
  testMatch: /.*\.spec\.ts$/,
  fullyParallel: false,
  workers: 1, // one Grocy instance, golden DB reset before every test
  retries: 0,
  timeout: 90_000,
  expect: { timeout: 10_000 },
  outputDir: path.join(EVIDENCE, 'test-results'),
  reporter: [
    ['list'],
    ['html', { outputFolder: path.join(EVIDENCE, 'html-report'), open: 'never' }],
    ['junit', { outputFile: path.join(EVIDENCE, 'junit.xml') }],
    ['json', { outputFile: path.join(EVIDENCE, 'results.json') }],
  ],
  use: {
    ...devices['Desktop Chrome'],
    baseURL: process.env.UX_BASE_URL ?? 'http://127.0.0.1:18083',
    viewport: { width: 1366, height: 900 },
    locale: 'en-US',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  projects: [{ name: 'chromium' }],
});
