/**
 * UC-04 Consume with location / specific stock entry / spoiled options (W2) - Member 2 (24P-3039)
 * Spec: docs/sqe/usecases/UC-04-consume-with-options.md   Traces: FR-06, FR-07, FR-08, BR-01
 * Precondition (arranged via API): SQE Keyboard has 7 pieces in three entries
 *   W-early: 2 @ Warehouse due 2030-01-01, W-late: 2 @ Warehouse due 2031-01-01, P: 3 @ Pantry due 2030-06-01.
 */
import { test, expect } from '../support/fixtures';
import type { Booking, GrocyApi } from '../support/api';
import { L, P } from '../support/env';
import * as ui from '../support/ui';
import type { Page } from '@playwright/test';

type Arranged = { wEarly: Booking; wLate: Booking; pantry: Booking };

async function arrange(api: GrocyApi): Promise<Arranged> {
  const [wEarly] = await api.purchase(P.keyboard, { amount: 2, best_before_date: '2030-01-01', location_id: L.warehouse });
  const [wLate] = await api.purchase(P.keyboard, { amount: 2, best_before_date: '2031-01-01', location_id: L.warehouse });
  const [pantry] = await api.purchase(P.keyboard, { amount: 3, best_before_date: '2030-06-01', location_id: L.pantry });
  expect(await api.stockAmount(P.keyboard)).toBe(7);
  return { wEarly, wLate, pantry };
}

async function amountsByStockId(api: GrocyApi): Promise<Record<string, number>> {
  const out: Record<string, number> = {};
  for (const e of await api.entries(P.keyboard)) out[e.stock_id] = (out[e.stock_id] ?? 0) + e.amount;
  return out;
}

async function chooseLocation(page: Page, locationId: number, expectedMax: string) {
  await page.locator('#location_id').selectOption(String(locationId));
  await expect(page.locator('#display_amount')).toHaveAttribute('max', expectedMax);
}

async function chooseSpecificEntry(page: Page, dueDate: string, expectedMax: string) {
  await page.locator('label[for="use_specific_stock_entry"]').click();
  await expect(page.locator('#specific_stock_entry')).toBeEnabled();
  const option = page.locator('#specific_stock_entry option', { hasText: `Due on ${dueDate}` });
  await expect(option).toHaveCount(1);
  await page.locator('#specific_stock_entry').selectOption((await option.getAttribute('value'))!);
  await expect(page.locator('#display_amount')).toHaveAttribute('max', expectedMax);
}

test.describe('UC-04 Consume with options', () => {
  test.beforeEach(async ({ page }) => {
    await ui.login(page, 'manager');
  });

  test('UC-04-MAIN consume 2 from a chosen location (Pantry) - other locations untouched', async ({ page, api }) => {
    const a = await arrange(api);
    await ui.open(page, '/consume');
    await ui.pickProduct(page, 'SQE Keyboard');
    await expect(page.locator('#location_id')).toHaveValue(String(L.warehouse)); // default location first
    await expect(page.locator('#location_id option')).toHaveText(['', 'Warehouse (Default location)', 'Pantry']);
    await chooseLocation(page, L.pantry, '3.0000');
    await ui.setAmount(page, 2);
    await ui.submitConsume(page);

    await expect(ui.successToast(page)).toContainText('Removed 2 Pieces of SQE Keyboard from stock');
    expect(await api.stockAmount(P.keyboard)).toBe(5);
    expect(await amountsByStockId(api)).toEqual({ [a.wEarly.stock_id]: 2, [a.wLate.stock_id]: 2, [a.pantry.stock_id]: 1 });
    const consume = (await api.bookings(P.keyboard)).filter((b) => b.transaction_type === 'consume');
    expect(consume).toHaveLength(1);
    expect(consume[0]).toMatchObject({ amount: -2, location_id: L.pantry, stock_id: a.pantry.stock_id, spoiled: 0 });
  });

  test('UC-04-ALT1 consume from a specific stock entry instead of the FIFO default', async ({ page, api }) => {
    const a = await arrange(api);
    await ui.open(page, '/consume');
    await ui.pickProduct(page, 'SQE Keyboard');
    // The first listed entry is the one the default rule would take (due 2030-01-01); the actor picks the later one
    await expect(page.locator('#specific_stock_entry option').nth(1)).toContainText('Due on 2030-01-01');
    await chooseSpecificEntry(page, '2031-01-01', '2.0000');
    await ui.setAmount(page, 1);
    await ui.submitConsume(page);

    await expect(ui.successToast(page)).toContainText('Removed 1 Piece of SQE Keyboard from stock');
    expect(await amountsByStockId(api)).toEqual({ [a.wEarly.stock_id]: 2, [a.wLate.stock_id]: 1, [a.pantry.stock_id]: 3 });
    const consume = (await api.bookings(P.keyboard)).filter((b) => b.transaction_type === 'consume');
    expect(consume).toHaveLength(1);
    expect(consume[0]).toMatchObject({ amount: -1, stock_id: a.wLate.stock_id, location_id: L.warehouse });
  });

  test('UC-04-ALT2 consume flagged as spoiled - booking and journal carry the flag', async ({ page, api }) => {
    await ui.open(page, '/consume');
    await ui.pickProduct(page, 'SQE Mouse');
    await page.locator('label[for="spoiled"]').click();
    await expect(page.locator('#spoiled')).toBeChecked();
    await ui.setAmount(page, 1);
    await ui.submitConsume(page);

    await expect(ui.successToast(page)).toContainText('Removed 1 Piece of SQE Mouse from stock');
    expect(await api.stockAmount(P.mouse)).toBe(4);
    const consume = (await api.bookings(P.mouse)).filter((b) => b.transaction_type === 'consume');
    expect(consume).toHaveLength(1);
    expect(consume[0]).toMatchObject({ amount: -1, spoiled: 1 });

    await ui.open(page, '/stockjournal');
    await expect(ui.journalRow(page, consume[0].id)).toContainText('Spoiled');
  });

  test('UC-04-EXC1 amount above the stock at the chosen location (4 > 3 in Pantry) is rejected', async ({ page, api }) => {
    const a = await arrange(api);
    const consumeCalls = ui.recordApiCalls(page, /\/api\/stock\/products\/\d+\/consume$/);
    await ui.open(page, '/consume');
    await ui.pickProduct(page, 'SQE Keyboard');
    await chooseLocation(page, L.pantry, '3.0000');
    await ui.setAmount(page, 4); // 4 <= total 7, but > 3 at this location
    await ui.submitConsume(page);

    expect(await ui.isValid(page.locator('#display_amount'))).toBe(false);
    await expect(ui.feedbackFor(page, 'display_amount')).toContainText('0.0001 and 3');
    await expect(ui.successToast(page)).toHaveCount(0);
    expect(consumeCalls).toEqual([]);
    expect(await amountsByStockId(api)).toEqual({ [a.wEarly.stock_id]: 2, [a.wLate.stock_id]: 2, [a.pantry.stock_id]: 3 });
    expect((await api.bookings(P.keyboard)).filter((b) => b.transaction_type === 'consume')).toHaveLength(0);

    // Server-side guard for the same rule (FR-06, "at the given location")
    const direct = await api.call('POST', `stock/products/${P.keyboard}/consume`, { amount: 4, location_id: L.pantry, transaction_type: 'consume' });
    expect(direct.status).toBe(400);
    expect(direct.body.error_message).toContain('cannot be > current unopened stock amount');
    expect(await api.stockAmount(P.keyboard)).toBe(7);
  });

  test('UC-04-EXC2 [D-UC-04] amount above the selected stock entry (3 > 2) must be rejected', async ({ page, api }, testInfo) => {
    test.fail(true, 'D-UC-04: the entry limit is lost on keyup and the server books only 2 of 3 while reporting success, see docs/sqe/defects/found-e2e.md');
    const a = await arrange(api);
    const consumeCalls = ui.recordApiCalls(page, /\/api\/stock\/products\/\d+\/consume$/);
    await ui.open(page, '/consume');
    await ui.pickProduct(page, 'SQE Keyboard');
    await chooseSpecificEntry(page, '2031-01-01', '2.0000'); // limit shown correctly right after selecting the entry
    await ui.setAmount(page, 3);
    const maxAfterTyping = await page.locator('#display_amount').getAttribute('max');
    await ui.submitConsume(page);
    await ui.anyToast(page).first().waitFor({ timeout: 5000 }).catch(() => undefined);
    await page.waitForLoadState('networkidle');
    await ui.evidenceShot(page, testInfo, 'UC-04-EXC2_D-UC-04_specific-entry-over-consume');
    const consume = (await api.bookings(P.keyboard)).filter((b) => b.transaction_type === 'consume');
    const toastText = (await page.locator('#toast-container').innerText().catch(() => '')).replace(/\s+/g, ' ').trim();
    testInfo.annotations.push({ type: 'observed', description: `max after typing=${maxAfterTyping}; requests=${JSON.stringify(consumeCalls)}; toast="${toastText}"; consume bookings=${JSON.stringify(consume.map((b) => b.amount))}; stock=${await api.stockAmount(P.keyboard)}` });

    // Expected: rejected like any amount above the available quantity (FR-06/FR-08, BR-01); nothing booked
    expect(consume, 'no consume booking').toHaveLength(0);
    expect(await amountsByStockId(api)).toEqual({ [a.wEarly.stock_id]: 2, [a.wLate.stock_id]: 2, [a.pantry.stock_id]: 3 });
    await expect(ui.successToast(page)).toHaveCount(0);
    expect(consumeCalls).toEqual([]);
  });
});
