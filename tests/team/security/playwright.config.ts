/**
 * Playwright config for the Area 3b security suite.
 *
 *   cd tests/team
 *   npx playwright test -c security/playwright.config.ts --project=access-matrix
 *   ZAP_PROXY=http://127.0.0.1:8090 npx playwright test -c security/playwright.config.ts --project=zap-workflows
 *
 * Env: SEC_BASE_URL (default http://127.0.0.1:18084), ZAP_PROXY (optional HTTP proxy, e.g. OWASP ZAP),
 *      SEC_EVIDENCE_DIR, SEC_SKIP_RESET=1, SEC_INSTANCE, PYTHON_BIN.
 */
import { defineConfig, devices } from '@playwright/test';
import * as path from 'path';
import { BASE_URL, EVIDENCE_DIR } from './support/common';

const proxy = process.env.ZAP_PROXY;

export default defineConfig({
  testDir: __dirname,
  outputDir: path.join(__dirname, '.test-results'),
  fullyParallel: false,
  workers: 1, // the checks share one Grocy instance and compare stock before/after
  retries: 0,
  timeout: 60_000,
  globalSetup: path.join(__dirname, 'global-setup.ts'),
  globalTeardown: path.join(__dirname, 'global-teardown.ts'),
  reporter: [
    ['list'],
    ['json', { outputFile: path.join(EVIDENCE_DIR, proxy ? 'zap' : 'access-matrix', 'playwright-report.json') }],
  ],
  use: {
    ...devices['Desktop Chrome'],
    baseURL: BASE_URL,
    locale: 'en-GB',
    trace: 'off',
    screenshot: 'off',
    // Chromium never sends loopback traffic to a proxy unless "<-loopback>" is in the bypass list.
    proxy: proxy ? { server: proxy, bypass: '<-loopback>' } : undefined,
    ignoreHTTPSErrors: true,
    launchOptions: proxy ? { args: ['--proxy-bypass-list=<-loopback>'] } : {},
  },
  projects: [
    { name: 'access-matrix', testMatch: /(access-matrix|controls)\.spec\.ts/ },
    { name: 'zap-workflows', testMatch: /zap-workflows\.spec\.ts/ },
  ],
});
