/**
 * Shared helpers for the Area 3a usability tests: golden-DB reset, UI login, product picker,
 * focus inspection and API read-back of the shared record (product stock).
 * No Windows-only paths: everything is resolved relative to this file.
 */
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { APIRequestContext, expect, Page } from '@playwright/test';

export const BASE_URL = process.env.UX_BASE_URL ?? 'http://127.0.0.1:18083';
export const INSTANCE = process.env.UX_INSTANCE ?? 'ux';
export const REPO_ROOT = path.resolve(__dirname, '../../../..');
export const EVIDENCE_DIR = path.join(REPO_ROOT, 'docs/sqe/evidence/area3/usability/playwright');

type Seed = { users: Record<string, { username: string; password: string; api_key: string }> };
const seed: Seed = JSON.parse(fs.readFileSync(path.join(REPO_ROOT, 'tests/team/scripts/seed_data.json'), 'utf8'));
export type Role = 'manager' | 'clerk';
export const USERS = {
  manager: seed.users.manager,
  clerk: seed.users.clerk,
};

/** Restore the seeded golden database of the ux instance (grocyctl.py reset). */
export function resetDb(): void {
  if (process.env.UX_SKIP_RESET === '1') return;
  const python = process.env.PYTHON ?? (process.platform === 'win32' ? 'python' : 'python3');
  execFileSync(python, ['-I', path.join(REPO_ROOT, 'tests/team/scripts/grocyctl.py'), 'reset', INSTANCE], { stdio: 'pipe' });
}

/** Log in through the real login form (username + password, OK button). */
export async function login(page: Page, role: Role): Promise<void> {
  const u = USERS[role];
  await page.goto('/login');
  await page.locator('#username').fill(u.username);
  await page.locator('#password_input').fill(u.password);
  await page.locator('#login-button').click();
  await page.waitForURL((url) => !url.pathname.endsWith('/login'));
}

function apiHeaders(role: Role | 'admin' = 'manager') {
  const key = role === 'admin' ? 'sqe-admin-key-0000000000000000000000000000000000' : USERS[role].api_key;
  return { 'GROCY-API-KEY': key, Accept: 'application/json' };
}

export async function productIdByName(request: APIRequestContext, name: string): Promise<number> {
  const r = await request.get(`${BASE_URL}/api/objects/products`, {
    headers: apiHeaders('manager'),
    params: { 'query[]': `name=${name}` },
  });
  expect(r.ok()).toBeTruthy();
  const rows = await r.json();
  expect(rows.length, `seed product "${name}" exists`).toBe(1);
  return Number(rows[0].id);
}

/** Shared record read-back: GET /api/stock/products/{id} -> stock_amount (FR-11). */
export async function stockAmount(request: APIRequestContext, productId: number): Promise<number> {
  const r = await request.get(`${BASE_URL}/api/stock/products/${productId}`, { headers: apiHeaders('manager') });
  expect(r.ok()).toBeTruthy();
  return Number((await r.json()).stock_amount);
}

/** All stock_log bookings of a product, oldest first. */
export async function bookings(request: APIRequestContext, productId: number): Promise<any[]> {
  const r = await request.get(`${BASE_URL}/api/objects/stock_log`, {
    headers: apiHeaders('manager'),
    params: { 'query[]': `product_id=${productId}`, order: 'id:asc' },
  });
  expect(r.ok()).toBeTruthy();
  return r.json();
}

export async function apiConsume(request: APIRequestContext, productId: number, amount: number) {
  return request.post(`${BASE_URL}/api/stock/products/${productId}/consume`, {
    headers: { ...apiHeaders('manager'), 'Content-Type': 'application/json' },
    data: { amount, transaction_type: 'consume', spoiled: false },
  });
}

/**
 * Pick a product with the keyboard only: type its name into the product combobox and press Enter
 * on the highlighted suggestion. Grocy then moves focus to the amount field (data-next-input-selector).
 */
export async function pickProductByKeyboard(page: Page, name: string): Promise<void> {
  const input = page.locator('#product_id_text_input');
  await expect(input).toBeFocused();
  await page.keyboard.type(name);
  await expect(page.locator('ul.typeahead:visible li.active')).toHaveText(name);
  await page.keyboard.press('Enter');
  await expect(page.locator('#display_amount')).toBeFocused();
}

/** Stable, human-readable descriptor of the element that currently has keyboard focus. */
export async function focusedDescriptor(page: Page): Promise<string> {
  return page.evaluate(() => {
    const el = document.activeElement as HTMLElement | null;
    if (!el || el === document.body) return 'body';
    if (el.id) return `#${el.id}`;
    const dtp = el.closest('.datetimepicker') as HTMLElement | null;
    if (dtp && dtp.id) return `#${dtp.id} input`;
    return el.tagName.toLowerCase() + (el.className ? '.' + String(el.className).trim().split(/\s+/).join('.') : '');
  });
}

/** Press a key n times and record the focused element after each press. */
export async function walkFocus(page: Page, key: 'Tab' | 'Shift+Tab', steps: number): Promise<string[]> {
  const seen: string[] = [];
  for (let i = 0; i < steps; i++) {
    await page.keyboard.press(key);
    seen.push(await focusedDescriptor(page));
  }
  return seen;
}

export function writeEvidence(name: string, data: unknown): void {
  fs.mkdirSync(EVIDENCE_DIR, { recursive: true });
  fs.writeFileSync(path.join(EVIDENCE_DIR, name), JSON.stringify(data, null, 2) + '\n');
}

export const successToast = (page: Page) => page.locator('#toast-container .toast-success');
export const errorToast = (page: Page) => page.locator('#toast-container .toast-error');
