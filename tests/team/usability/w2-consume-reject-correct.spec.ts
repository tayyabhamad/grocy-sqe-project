/**
 * W2 Consume (UC-03) — rejection -> correction usability test, Area 3a.
 *
 * Task: the Inventory Manager removes "SQE Mouse" from stock (stock 5 at start).
 *   1. Enters 7 (> stock 5) — BR-01 upper limit. Expected: the form is NOT submitted, no booking is
 *      written, stock stays 5, and the message next to the amount tells the user the allowed range
 *      (it must mention the current stock 5, i.e. what to correct the value to).
 *   2. Corrects the value to 3 and submits. Expected: toast "Removed 3 Pieces of SQE Mouse from stock"
 *      (FR-05) and, read back through the API, stock 2 with one consume booking of -3 (FR-11).
 *
 * A second test documents a known usability defect (D-UX-01): when the server rejects the same
 * BR-01 violation (stock changed after the page was loaded), the UI shows a misleading generic toast.
 * It is marked test.fail(): it asserts the EXPECTED behaviour and is reported as "expected to fail"
 * until the defect is fixed.
 */
import { expect, test } from '@playwright/test';
import {
  apiConsume,
  bookings,
  errorToast,
  login,
  pickProductByKeyboard,
  productIdByName,
  resetDb,
  stockAmount,
  successToast,
  writeEvidence,
} from './support/grocy';

test.beforeEach(() => resetDb());

test('W2 consume - BR-01 over-stock amount rejected with corrective message, then corrected and saved', async ({ page, request }, testInfo) => {
  const productId = await productIdByName(request, 'SQE Mouse');
  expect(await stockAmount(request, productId), 'precondition: SQE Mouse stock is 5').toBe(5);

  const consumePosts: string[] = [];
  page.on('request', (r) => {
    if (r.method() === 'POST' && r.url().includes(`/api/stock/products/${productId}/consume`)) consumePosts.push(r.url());
  });

  await login(page, 'manager');
  await page.goto('/consume');
  await pickProductByKeyboard(page, 'SQE Mouse');
  const amount = page.locator('#display_amount');
  // Stock entries at the default location are loaded -> Grocy sets the upper limit to the stock (5).
  await expect(amount).toHaveAttribute('max', /^5(\.0+)?$/);
  await expect(page.locator('#location_id')).toHaveValue('3'); // Warehouse

  // --- Step 1: invalid value (7 > stock 5) ---
  await amount.fill('7');
  await page.locator('#save-consume-button').click();
  const feedback = page.locator('#group-display_amount .invalid-feedback');
  await expect(feedback).toBeVisible();
  const message = (await feedback.innerText()).trim();
  const nativeMessage = await amount.evaluate((e: HTMLInputElement) => e.validationMessage);
  expect(await amount.evaluate((e: HTMLInputElement) => e.validity.rangeOverflow), 'browser flags amount > max').toBe(true);
  // The message must explain what to correct: the allowed range ending at the current stock (5).
  expect(message).toMatch(/between\s+[\d.,]+\s+and\s+5\b/);
  await page.screenshot({ path: testInfo.outputPath('w2-rejected-7.png') });
  await expect(successToast(page)).toHaveCount(0);
  expect(consumePosts, 'no consume request was sent for the invalid value').toHaveLength(0);
  expect(await stockAmount(request, productId), 'stock unchanged after rejection').toBe(5);

  // --- Step 2: corrected value (3 <= 5) ---
  await amount.fill('3');
  await expect(feedback).toBeHidden();
  await page.locator('#save-consume-button').click();
  await expect(successToast(page)).toContainText('Removed 3 Pieces of SQE Mouse from stock');
  await page.screenshot({ path: testInfo.outputPath('w2-corrected-3.png') });
  expect(consumePosts).toHaveLength(1);

  // --- Postcondition via API read-back ---
  await expect.poll(() => stockAmount(request, productId)).toBe(2);
  const consumes = (await bookings(request, productId)).filter((b) => b.transaction_type === 'consume' && Number(b.undone) === 0);
  expect(consumes.map((b) => Number(b.amount))).toEqual([-3]);

  writeEvidence('w2-rejection-correction.json', {
    test: testInfo.title,
    screen: '/consume',
    user: 'manager',
    rejectedValue: 7,
    stockAtRejection: 5,
    inlineMessage: message,
    browserValidationMessage: nativeMessage,
    consumeRequestsForRejectedValue: 0,
    correctedValue: 3,
    stockAfter: 2,
    recordedAt: new Date().toISOString(),
  });
});

test('W2 consume - server-side BR-01 rejection explains the available amount (known defect D-UX-01)', async ({ page, request }, testInfo) => {
  test.fail(true, 'D-UX-01: server rejection is shown as "Error while saving, probably this item already exists"');
  const productId = await productIdByName(request, 'SQE Mouse');
  await login(page, 'manager');
  await page.goto('/consume');
  await pickProductByKeyboard(page, 'SQE Mouse');
  await expect(page.locator('#display_amount')).toHaveAttribute('max', /^5(\.0+)?$/);

  // Another user consumes 3 after this page loaded: real stock is now 2, the form still allows 5.
  expect((await apiConsume(request, productId, 3)).ok()).toBeTruthy();
  await page.locator('#display_amount').fill('4');
  await page.locator('#save-consume-button').click();

  const toast = errorToast(page);
  await expect(toast).toBeVisible();
  const shown = (await toast.innerText()).replace(/\s+/g, ' ').trim();
  writeEvidence('w2-server-rejection-message.json', {
    test: testInfo.title,
    serverStockWhenSubmitted: 2,
    submittedAmount: 4,
    toastText: shown,
    stockAfter: await stockAmount(request, productId),
    recordedAt: new Date().toISOString(),
  });
  await page.screenshot({ path: testInfo.outputPath('w2-server-rejection-toast.png') });
  expect(await stockAmount(request, productId), 'stock unchanged by the rejected request').toBe(2);
  // Expected (usability): the visible message names the problem and the available amount.
  expect(shown).toMatch(/cannot be > current|stock amount|available/i);
});
