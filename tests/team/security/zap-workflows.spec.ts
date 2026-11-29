/**
 * Traffic generator for the OWASP ZAP *passive* scan: performs W1 (purchase) and W2 (consume)
 * through the real UI as both test roles, plus login/logout and the stock journal. Run it through
 * the ZAP proxy with tests/team/security/zap/run_zap_passive.py (sets ZAP_PROXY). ZAP only observes
 * this traffic - no spider, no active scan, ZAP mode "safe".
 */
import { test, expect, Page } from '@playwright/test';
import { BASE_URL, PRODUCT, pickProduct, uiLogin, waitFormValid } from './support/common';

async function purchaseViaUi(page: Page, name: string, id: number, amount: string): Promise<number> {
  await page.goto(`${BASE_URL}/purchase`);
  await pickProduct(page, name, id);
  await page.locator('#display_amount').fill(amount);
  await page.locator('#display_amount').press('Tab');
  await waitFormValid(page, 'purchase-form');
  const [post] = await Promise.all([
    page.waitForResponse((r) => r.url().includes(`/api/stock/products/${id}/add`) && r.request().method() === 'POST'),
    page.locator('#save-purchase-button').click(),
  ]);
  // The booking request/response is what ZAP needs to see; the toast is only waited for briefly because
  // pages proxied through ZAP on a busy machine can take very long to finish their follow-up requests.
  await page.locator('#toast-container .toast').first().waitFor({ state: 'visible', timeout: 20_000 }).catch(() => undefined);
  return post.status();
}

async function consumeViaUi(page: Page, name: string, id: number, amount: string): Promise<number> {
  await page.goto(`${BASE_URL}/consume`);
  await pickProduct(page, name, id);
  await page.locator('#display_amount').fill(amount);
  await page.locator('#display_amount').press('Tab');
  await waitFormValid(page, 'consume-form');
  const [post] = await Promise.all([
    page.waitForResponse((r) => r.url().includes(`/api/stock/products/${id}/consume`) && r.request().method() === 'POST'),
    page.locator('#save-consume-button').click(),
  ]);
  // The booking request/response is what ZAP needs to see; the toast is only waited for briefly because
  // pages proxied through ZAP on a busy machine can take very long to finish their follow-up requests.
  await page.locator('#toast-container .toast').first().waitFor({ state: 'visible', timeout: 20_000 }).catch(() => undefined);
  return post.status();
}

test.describe.configure({ timeout: 360_000 }); // the ZAP proxy slows page loads considerably

test('ZAP-W0 anonymous: login page and a rejected login', async ({ page }) => {
  await page.goto(`${BASE_URL}/login`);
  await page.locator('#username').fill('manager');
  await page.locator('#password_input').fill('wrong-password');
  await page.locator('#login-button').click();
  await page.waitForURL(/invalid=true/);
  await expect(page.locator('#login-error')).toBeVisible();
});

test('ZAP-W1/W2 manager: purchase and consume through the UI, view journal, logout', async ({ page }) => {
  await uiLogin(page, 'manager');
  expect(await purchaseViaUi(page, 'SQE Keyboard', PRODUCT.keyboard, '10')).toBe(200);
  expect(await consumeViaUi(page, 'SQE Keyboard', PRODUCT.keyboard, '4')).toBe(200);
  await page.goto(`${BASE_URL}/stockjournal`);
  await page.goto(`${BASE_URL}/stockoverview`);
  await page.goto(`${BASE_URL}/logout`);
});

test('ZAP-W1/W2 clerk: purchase allowed, consume rejected, view journal, logout', async ({ page }) => {
  await uiLogin(page, 'clerk');
  expect(await purchaseViaUi(page, 'SQE Mouse', PRODUCT.mouse, '1')).toBe(200);
  expect(await consumeViaUi(page, 'SQE Mouse', PRODUCT.mouse, '1')).toBe(403);
  await page.goto(`${BASE_URL}/stockjournal`);
  await page.goto(`${BASE_URL}/users`); // 403 page for a role without USERS_READ
  await page.goto(`${BASE_URL}/logout`);
});
