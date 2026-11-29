/**
 * Browser helpers for the Grocy stock pages. Selectors use the stable element ids of the Grocy
 * views (views/purchase.blade.php, views/consume.blade.php, views/components/*.blade.php,
 * views/stockjournal.blade.php) plus visible texts, so cosmetic / accessibility changes to the
 * markup (labels, aria attributes) do not break them.
 */
import { expect, type Locator, type Page, type TestInfo } from '@playwright/test';
import * as fs from 'fs';
import * as path from 'path';
import { EVIDENCE_DIR, USERS, type Role } from './env';

export async function login(page: Page, role: Role): Promise<void> {
  const u = USERS[role];
  await page.goto('/login');
  await page.locator('#username').fill(u.username);
  await page.locator('#password_input').fill(u.password);
  await page.locator('#login-button').click();
  await expect(page).not.toHaveURL(/\/login/);
}

export async function open(page: Page, route: '/purchase' | '/consume' | '/stockjournal' | '/stockoverview'): Promise<void> {
  await page.goto(route);
  await page.waitForLoadState('networkidle');
}

/** Select an entry of a bootstrap-combobox by typing (as a user would) and clicking the suggestion. */
async function comboSelect(page: Page, textInput: Locator, name: string): Promise<void> {
  await textInput.click();
  await textInput.fill('');
  await textInput.pressSequentially(name, { delay: 15 });
  await page.locator(`ul.typeahead:visible li[data-value="${name}"]`).first().click();
}

/**
 * Pick a product in the product picker and wait until the page has loaded the product details
 * (quantity units; on /consume also the locations and the max amount).
 */
export async function pickProduct(page: Page, name: string): Promise<void> {
  const details = page.waitForResponse((r) => /\/api\/stock\/products\/\d+$/.test(new URL(r.url()).pathname) && r.request().method() === 'GET');
  await comboSelect(page, page.locator('#product_id_text_input'), name);
  await details;
  await expect(page.locator('#product_id')).not.toHaveValue('');
  await expect(page.locator('#qu_id')).not.toHaveValue('');
  if (page.url().includes('/consume')) {
    await expect(page.locator('#location_id')).not.toHaveValue('');
    await expect(page.locator('#display_amount')).toHaveAttribute('max', /\d/);
  }
  // Grocy moves the focus to the amount field after Grocy.FormFocusDelay (500 ms); wait for it so
  // that later typing is not redirected.
  await expect(page.locator('#display_amount')).toBeFocused();
  await page.waitForLoadState('networkidle');
}

export async function setAmount(page: Page, amount: number | string): Promise<void> {
  const a = page.locator('#display_amount');
  await a.fill(String(amount));
  await a.dispatchEvent('keyup');
  await a.dispatchEvent('change');
}

/** Purchase page: choose the location in the location combobox. */
export async function pickPurchaseLocation(page: Page, name: string): Promise<void> {
  await comboSelect(page, page.locator('#location_id_text_input'), name);
  await expect(page.locator('#location_id_text_input')).toHaveValue(name);
  await page.waitForLoadState('networkidle');
}

export function dueDateInput(page: Page): Locator {
  return page.locator('#best_before_date input.datetimepicker-input');
}

export async function setDueDate(page: Page, isoDate: string): Promise<void> {
  const neverOverdue = page.locator('#datetimepicker-shortcut');
  if (await neverOverdue.isChecked()) await page.locator('label[for="datetimepicker-shortcut"]').click();
  const input = dueDateInput(page);
  await input.fill(isoDate);
  await input.dispatchEvent('change');
}

export async function setPrice(page: Page, price: number | string, type: 'unit' | 'total' = 'unit'): Promise<void> {
  await page.locator('#price').fill(String(price));
  await page.locator('#price').dispatchEvent('keyup');
  await page.locator(`label[for="price-type-${type}-price"]`).click();
}

export async function submitPurchase(page: Page): Promise<void> {
  await page.locator('#save-purchase-button').click();
}

export async function submitConsume(page: Page): Promise<void> {
  await page.locator('#save-consume-button').click();
}

export function successToast(page: Page): Locator {
  return page.locator('#toast-container .toast-success');
}
export function errorToast(page: Page): Locator {
  return page.locator('#toast-container .toast-error');
}
/** Any toastr message (Grocy sets toastr's toastClass to "alert", so there is no ".toast" class). */
export function anyToast(page: Page): Locator {
  return page.locator('#toast-container > div');
}

/** Bootstrap invalid-feedback message shown for an input of a was-validated form. */
export function feedbackFor(page: Page, inputId: string): Locator {
  return page.locator(`#${inputId}`).locator('xpath=ancestor::div[contains(@class,"form-group")][1]').locator('.invalid-feedback').first();
}

export async function isValid(locator: Locator): Promise<boolean> {
  return locator.evaluate((el) => (el as HTMLInputElement).checkValidity());
}

export function journalRow(page: Page, bookingId: number): Locator {
  return page.locator(`#stock-booking-${bookingId}-row`);
}
export function journalUndoButton(page: Page, bookingId: number): Locator {
  return journalRow(page, bookingId).locator('.undo-stock-booking-button');
}

/** Save a named screenshot into docs/sqe/evidence/e2e/screenshots and attach it to the report. */
export async function evidenceShot(page: Page, testInfo: TestInfo, name: string): Promise<void> {
  const dir = path.join(EVIDENCE_DIR, 'screenshots');
  fs.mkdirSync(dir, { recursive: true });
  const file = path.join(dir, `${name}.png`);
  await page.screenshot({ path: file, fullPage: true });
  await testInfo.attach(name, { path: file, contentType: 'image/png' });
}

/** Record network calls the page makes to an API path (to prove "no request was sent"). */
export function recordApiCalls(page: Page, pattern: RegExp): string[] {
  const calls: string[] = [];
  page.on('request', (r) => {
    const p = new URL(r.url()).pathname;
    if (pattern.test(p)) calls.push(`${r.method()} ${p}`);
  });
  return calls;
}
