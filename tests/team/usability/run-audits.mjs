#!/usr/bin/env node
/**
 * Area 3a — produce ALL accessibility audit reports in one go:
 *   - axe-core full scan (WCAG 2.0/2.1 A + AA + best-practice) via @axe-core/playwright  -> <label>/axe/<screen>.json
 *   - Lighthouse (accessibility, best-practices, seo; desktop) while logged in             -> <label>/lighthouse/<screen>.report.{json,html}
 *   - <label>/summary.json with scores and violation counts, then merge-findings.mjs     -> <label>/merged-findings.{json,md}
 *
 * Usage (from tests/team):
 *   node usability/run-audits.mjs --label before
 *   node usability/run-audits.mjs --label after
 * Options / env:
 *   --label <name>     output sub-folder (default "before")
 *   --base <url>       Grocy base URL (env UX_BASE_URL, default http://127.0.0.1:18083)
 *   --out <dir>        evidence root (default <repo>/docs/sqe/evidence/area3/usability)
 *   --port <n>         Chromium remote-debugging port used by Lighthouse (env AUDIT_CDP_PORT, default 9333)
 *   --no-reset         do not restore the golden DB first (env UX_SKIP_RESET=1)
 *
 * Login for Lighthouse: Chromium (Playwright's build) is started as a persistent context with
 * --remote-debugging-port; the test user logs in through the real form in that context, then Lighthouse
 * attaches to the same browser via the port with disableStorageReset:true, so the session cookie is kept.
 */
import { AxeBuilder } from '@axe-core/playwright';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import lighthouse from 'lighthouse';
import desktopConfig from 'lighthouse/core/config/desktop-config.js';
import { chromium } from 'playwright';
import { mergeFindings } from './merge-findings.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO = path.resolve(HERE, '../../..');

function arg(name, fallback) {
  const i = process.argv.indexOf(`--${name}`);
  return i > -1 && process.argv[i + 1] && !process.argv[i + 1].startsWith('--') ? process.argv[i + 1] : fallback;
}
const LABEL = arg('label', 'before');
const BASE = (arg('base', process.env.UX_BASE_URL ?? 'http://127.0.0.1:18083')).replace(/\/$/, '');
const OUT_ROOT = path.resolve(arg('out', path.join(REPO, 'docs/sqe/evidence/area3/usability')));
const PORT = Number(arg('port', process.env.AUDIT_CDP_PORT ?? '9333'));
const RESET = !process.argv.includes('--no-reset') && process.env.UX_SKIP_RESET !== '1';
const OUT = path.join(OUT_ROOT, LABEL);

const seed = JSON.parse(fs.readFileSync(path.join(REPO, 'tests/team/scripts/seed_data.json'), 'utf8'));

// Interaction state for the task forms: a product picked with the keyboard (axe-only extra scan).
async function pickProduct(page, name) {
  await page.locator('#product_id_text_input').click();
  await page.keyboard.type(name);
  await page.locator('ul.typeahead:visible li.active').waitFor();
  await page.keyboard.press('Enter');
  await page.waitForFunction(() => document.querySelector('#productcard-product-name')?.textContent.trim().length > 0);
  await page.waitForLoadState('networkidle');
  await page.waitForTimeout(1000);
}

// Key screen of each use case (UC -> screen, role). One audit per distinct (screen, role).
export const SCREENS = [
  { slug: 'purchase', path: '/purchase', role: 'manager', useCases: ['UC-01', 'UC-05'], ready: '#product_id_text_input',
    states: [{ name: 'product-picked', run: (page) => pickProduct(page, 'SQE Keyboard') }] },
  { slug: 'consume', path: '/consume', role: 'manager', useCases: ['UC-03', 'UC-04'], ready: '#product_id_text_input',
    states: [{ name: 'product-picked', run: (page) => pickProduct(page, 'SQE Mouse') }] },
  { slug: 'stockjournal', path: '/stockjournal', role: 'manager', useCases: ['UC-02'], ready: '#stock-journal-table tbody tr' },
  { slug: 'stockoverview', path: '/stockoverview', role: 'manager', useCases: ['UC-06 (key screen)'], ready: '#stock-overview-table tbody tr' },
  { slug: 'stockoverview-clerk', path: '/stockoverview', role: 'clerk', useCases: ['UC-06 (clerk)'], ready: '#stock-overview-table tbody tr' },
];
const AXE_TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'best-practice'];
const LH_CATEGORIES = ['accessibility', 'best-practices', 'seo'];

function resetDb() {
  const python = process.env.PYTHON ?? (process.platform === 'win32' ? 'python' : 'python3');
  execFileSync(python, ['-I', path.join(REPO, 'tests/team/scripts/grocyctl.py'), 'reset', process.env.UX_INSTANCE ?? 'ux'], { stdio: 'inherit' });
}

async function login(page, role) {
  const u = seed.users[role];
  await page.goto(`${BASE}/logout`).catch(() => {});
  await page.goto(`${BASE}/login`);
  await page.fill('#username', u.username);
  await page.fill('#password_input', u.password);
  await page.click('#login-button');
  await page.waitForURL((url) => !url.pathname.endsWith('/login'));
}

async function settle(page, screen) {
  await page.waitForLoadState('networkidle');
  await page.locator(screen.ready).first().waitFor({ state: 'attached', timeout: 15000 });
  await page.waitForTimeout(1500); // Grocy focuses the first field / initialises DataTables after a delay
}

async function main() {
  fs.rmSync(OUT, { recursive: true, force: true });
  fs.mkdirSync(path.join(OUT, 'axe'), { recursive: true });
  fs.mkdirSync(path.join(OUT, 'lighthouse'), { recursive: true });
  if (RESET) resetDb();

  const userDataDir = fs.mkdtempSync(path.join(os.tmpdir(), 'grocy-ux-audit-'));
  const context = await chromium.launchPersistentContext(userDataDir, {
    headless: true,
    viewport: { width: 1350, height: 940 }, // = Lighthouse desktop screen emulation
    locale: 'en-US',
    args: [`--remote-debugging-port=${PORT}`],
  });
  const browserVersion = context.browser()?.version() ?? (await (await fetch(`http://127.0.0.1:${PORT}/json/version`)).json()).Browser;
  const page = context.pages()[0] ?? (await context.newPage());
  const summary = {
    label: LABEL,
    baseUrl: BASE,
    startedAt: new Date().toISOString(),
    tools: {
      lighthouse: JSON.parse(fs.readFileSync(path.join(REPO, 'tests/team/node_modules/lighthouse/package.json'), 'utf8')).version,
      axeCore: JSON.parse(fs.readFileSync(path.join(REPO, 'tests/team/node_modules/axe-core/package.json'), 'utf8')).version,
      chromium: browserVersion,
      lighthouseCategories: LH_CATEGORIES,
      lighthouseConfig: 'desktop',
      axeTags: AXE_TAGS,
    },
    screens: [],
  };

  let currentRole = null;
  try {
    for (const screen of SCREENS) {
      if (currentRole !== screen.role) {
        await login(page, screen.role);
        currentRole = screen.role;
      }
      const url = `${BASE}${screen.path}`;

      // ---- axe-core ----
      await page.goto(url);
      await settle(page, screen);
      const axe = await new AxeBuilder({ page }).withTags(AXE_TAGS).analyze();
      fs.writeFileSync(path.join(OUT, 'axe', `${screen.slug}.json`), JSON.stringify(axe, null, 2));
      const nodes = axe.violations.reduce((n, v) => n + v.nodes.length, 0);
      const states = [];
      for (const st of screen.states ?? []) {
        await st.run(page);
        const r = await new AxeBuilder({ page }).withTags(AXE_TAGS).analyze();
        fs.writeFileSync(path.join(OUT, 'axe', `${screen.slug}--${st.name}.json`), JSON.stringify(r, null, 2));
        states.push({
          state: st.name,
          violatedRules: r.violations.length,
          violationNodes: r.violations.reduce((n, v) => n + v.nodes.length, 0),
          rules: r.violations.map((v) => `${v.id}(${v.nodes.length})`),
        });
      }

      // ---- Lighthouse (same logged-in browser via the debugging port) ----
      const result = await lighthouse(
        url,
        { port: PORT, output: ['json', 'html'], logLevel: 'error', onlyCategories: LH_CATEGORIES, disableStorageReset: true },
        desktopConfig,
      );
      const [lhJson, lhHtml] = result.report;
      fs.writeFileSync(path.join(OUT, 'lighthouse', `${screen.slug}.report.json`), lhJson);
      fs.writeFileSync(path.join(OUT, 'lighthouse', `${screen.slug}.report.html`), lhHtml);
      const lhr = result.lhr;
      if (lhr.finalDisplayedUrl.includes('/login')) throw new Error(`Lighthouse was not logged in for ${screen.slug}`);
      const scores = Object.fromEntries(LH_CATEGORIES.map((c) => [c, Math.round((lhr.categories[c].score ?? 0) * 100)]));
      const failedAudits = Object.values(lhr.audits)
        .filter((a) => a.score !== null && a.score < 1 && ['binary', 'numeric'].includes(a.scoreDisplayMode))
        .map((a) => a.id);

      const row = {
        slug: screen.slug,
        path: screen.path,
        role: screen.role,
        useCases: screen.useCases,
        finalUrl: lhr.finalDisplayedUrl,
        lighthouse: scores,
        lighthouseFailedAudits: failedAudits,
        axe: {
          violatedRules: axe.violations.length,
          violationNodes: nodes,
          incompleteRules: axe.incomplete.length,
          passedRules: axe.passes.length,
          byImpact: axe.violations.reduce((m, v) => ((m[v.impact] = (m[v.impact] ?? 0) + 1), m), {}),
          rules: axe.violations.map((v) => `${v.id}(${v.nodes.length})`),
          states,
        },
      };
      summary.screens.push(row);
      console.log(
        `[${LABEL}] ${screen.slug.padEnd(20)} LH a11y=${scores.accessibility} bp=${scores['best-practices']} seo=${scores.seo} | axe rules=${row.axe.violatedRules} nodes=${nodes}` +
          states.map((x) => ` | ${x.state}: axe rules=${x.violatedRules} nodes=${x.violationNodes}`).join(''),
      );
    }
  } finally {
    await context.close();
    fs.rmSync(userDataDir, { recursive: true, force: true });
  }

  summary.finishedAt = new Date().toISOString();
  fs.writeFileSync(path.join(OUT, 'summary.json'), JSON.stringify(summary, null, 2) + '\n');
  const merged = mergeFindings(OUT);
  console.log(`[${LABEL}] merged distinct issues: ${merged.issues.length} (both tools: ${merged.counts.both}, axe only: ${merged.counts.axeOnly}, Lighthouse only: ${merged.counts.lighthouseOnly})`);
  console.log(`[${LABEL}] reports written to ${OUT}`);
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
