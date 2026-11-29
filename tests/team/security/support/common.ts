/**
 * Shared helpers for the Area 3b security suite (access matrix, controls, ZAP workflows).
 * Everything environment-specific comes from env vars with local defaults so the suite
 * also runs on Linux / GitHub Actions.
 */
import * as fs from 'fs';
import * as path from 'path';
import { expect, Page, APIRequestContext, APIResponse } from '@playwright/test';

export const REPO_ROOT = path.resolve(__dirname, '..', '..', '..', '..');
export const BASE_URL = process.env.SEC_BASE_URL || 'http://127.0.0.1:18084';
export const EVIDENCE_DIR = path.resolve(
  process.env.SEC_EVIDENCE_DIR || path.join(REPO_ROOT, 'docs', 'sqe', 'evidence', 'area3', 'security'));
export const MATRIX_DIR = path.join(EVIDENCE_DIR, 'access-matrix');
export const RAW_DIR = path.join(MATRIX_DIR, 'raw');
export const SHOT_DIR = path.join(MATRIX_DIR, 'screenshots');

const seed = JSON.parse(fs.readFileSync(path.join(REPO_ROOT, 'tests', 'team', 'scripts', 'seed_data.json'), 'utf-8'));

export type RoleName = 'manager' | 'clerk';
export const USERS: Record<RoleName, { username: string; password: string; apiKey: string; label: string }> = {
  manager: { username: seed.users.manager.username, password: seed.users.manager.password, apiKey: seed.users.manager.api_key, label: 'Inventory Manager (STOCK)' },
  clerk: { username: seed.users.clerk.username, password: seed.users.clerk.password, apiKey: seed.users.clerk.api_key, label: 'Purchasing Clerk (STOCK_PURCHASE)' },
};

/** Admin key is used only to verify side effects (e.g. "no user was created"), never as an actor. */
export const ADMIN_KEY: string = process.env.SEC_ADMIN_KEY || seed.users.admin.api_key;

/** Seeded product ids (deterministic, see docs/sqe/00-test-basis.md section 5). */
export const PRODUCT = { keyboard: 1, mouse: 2 };

export function ensureDirs(): void {
  for (const d of [EVIDENCE_DIR, MATRIX_DIR, RAW_DIR, SHOT_DIR]) fs.mkdirSync(d, { recursive: true });
}

/** UI login through the real login form (password is base64-encoded by login.js before POST). */
export async function uiLogin(page: Page, role: RoleName): Promise<void> {
  const u = USERS[role];
  await page.goto(BASE_URL + '/login');
  await page.locator('#username').fill(u.username);
  await page.locator('#password_input').fill(u.password);
  await Promise.all([
    page.waitForURL((url) => !url.pathname.endsWith('/login')),
    page.locator('#login-button').click(),
  ]);
  await expect(page.locator('#login-form')).toHaveCount(0);
}

/** Picks a product in Grocy's product picker the way a user does (type + Tab) and waits for its details. */
export async function pickProduct(page: Page, name: string, productId: number): Promise<void> {
  const input = page.locator('#product_id_text_input');
  await input.click();
  const details = page.waitForResponse((r) => r.url().endsWith(`/api/stock/products/${productId}`) && r.request().method() === 'GET');
  await input.pressSequentially(name, { delay: 30 });
  await input.press('Tab');
  await details;
  await expect(page.locator('#product_id')).toHaveValue(String(productId));
  await page.waitForTimeout(500); // let the page's change handlers finish populating defaults
}

/** Waits until Grocy's form passes HTML5 validation (defaults such as quantity unit filled in by page JS). */
export async function waitFormValid(page: Page, formId: string, timeout = 30_000): Promise<void> {
  await expect.poll(() => page.evaluate((id) => (document.getElementById(id) as HTMLFormElement).checkValidity(), formId),
    { timeout, message: `#${formId} becomes valid` }).toBe(true);
}

export function apiHeaders(role: RoleName): Record<string, string> {
  return { 'GROCY-API-KEY': USERS[role].apiKey, 'Content-Type': 'application/json' };
}

export async function stockAmount(request: APIRequestContext, productId: number): Promise<number> {
  const r = await request.get(`${BASE_URL}/api/stock/products/${productId}`, { headers: apiHeaders('manager') });
  expect(r.status(), 'manager can read product stock').toBe(200);
  const j = await r.json();
  return Number(j.stock_amount);
}

export async function stockLogCount(request: APIRequestContext, productId: number): Promise<number> {
  const r = await request.get(`${BASE_URL}/api/objects/stock_log?query%5B%5D=product_id%3D${productId}`, { headers: apiHeaders('manager') });
  expect(r.status()).toBe(200);
  return (await r.json()).length;
}

export async function bodyExcerpt(r: APIResponse, max = 300): Promise<string> {
  let t = '';
  try { t = await r.text(); } catch { t = '<no body>'; }
  return t.replace(/\s+/g, ' ').slice(0, max);
}

export type Decision = 'Allowed' | 'Denied';

export interface MatrixRow {
  id: string;
  role: string;
  action: string;
  channel: 'UI' | 'API';
  expected: Decision;
  expectedDetail: string;
  observed: Decision;
  observedDetail: string;
  evidence: string;
  screenshot?: string;
  linked: string;
  verdict?: 'PASS' | 'MISMATCH';
  defect?: string;
}

/** Writes one access-decision record (raw JSON per check; merged into a table by global-teardown). */
export function record(row: MatrixRow): MatrixRow {
  ensureDirs();
  row.verdict = row.expected === row.observed ? 'PASS' : 'MISMATCH';
  fs.writeFileSync(path.join(RAW_DIR, `${row.id}.json`), JSON.stringify({ ...row, recorded_at: new Date().toISOString(), base_url: BASE_URL }, null, 2));
  return row;
}

export const CONTROLS_DIR = path.join(EVIDENCE_DIR, 'controls');
export const CONTROLS_RAW_DIR = path.join(CONTROLS_DIR, 'raw');

export interface ControlRow {
  id: string;
  control: string;
  check: string;
  expected: string;
  observed: string;
  meetsExpectation: boolean;
  evidence: string;
  defect?: string;
  source?: string;
}

/** Writes one security-control observation (merged into controls/results.md by global-teardown). */
export function recordControl(row: ControlRow): ControlRow {
  fs.mkdirSync(CONTROLS_RAW_DIR, { recursive: true });
  fs.writeFileSync(path.join(CONTROLS_RAW_DIR, `${row.id}.json`), JSON.stringify({ ...row, recorded_at: new Date().toISOString(), base_url: BASE_URL }, null, 2));
  return row;
}

export function relEvidence(p: string): string {
  return path.relative(path.join(REPO_ROOT, 'docs', 'sqe'), p).split(path.sep).join('/');
}

export async function shot(page: Page, id: string): Promise<string> {
  ensureDirs();
  const p = path.join(SHOT_DIR, `${id}.png`);
  await page.screenshot({ path: p, fullPage: false });
  return relEvidence(p);
}
