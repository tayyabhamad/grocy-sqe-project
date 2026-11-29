/**
 * UC-03 Consume stock (W2 Consume) - Member 2 (24P-3039)
 * Spec: docs/sqe/usecases/UC-03-consume-stock.md   Traces: FR-05, FR-06, BR-01, FR-11
 * Seed precondition: SQE Mouse has stock 5 (one entry, Warehouse); SQE Keyboard stock 0.
 */
import { test, expect } from '../support/fixtures';
import { L, P } from '../support/env';
import { seedInfo } from '../support/grocyctl';
import * as ui from '../support/ui';

test.describe('UC-03 Consume stock', () => {
  test.beforeEach(async ({ page }) => {
    await ui.login(page, 'manager');
  });

  test('UC-03-MAIN manager consumes 2 of 5 SQE Mouse', async ({ page, api }) => {
    expect(await api.stockAmount(P.mouse)).toBe(5);
    await ui.open(page, '/consume');
    await ui.pickProduct(page, 'SQE Mouse');
    await expect(page.locator('#location_id')).toHaveValue(String(L.warehouse)); // default location proposed
    await expect(page.locator('#display_amount')).toHaveAttribute('max', '5.0000'); // available stock shown as the limit
    await ui.setAmount(page, 2);
    await ui.submitConsume(page);

    await expect(ui.successToast(page)).toContainText('Removed 2 Pieces of SQE Mouse from stock');

    expect(await api.stockAmount(P.mouse)).toBe(3);
    const entries = await api.entries(P.mouse);
    expect(entries).toHaveLength(1);
    expect(entries[0].amount).toBe(3);
    const consume = (await api.bookings(P.mouse)).filter((b) => b.transaction_type === 'consume');
    expect(consume).toHaveLength(1);
    expect(consume[0]).toMatchObject({ amount: -2, spoiled: 0, undone: 0, location_id: L.warehouse, user_id: seedInfo().users.manager.id });

    // The booking is visible in the stock journal (FR-11 read side)
    await ui.open(page, '/stockjournal');
    const row = ui.journalRow(page, consume[0].id);
    await expect(row).toContainText('SQE Mouse');
    await expect(row).toContainText('-2 Pieces');
    await expect(row).toContainText('Consume');
  });

  test('UC-03-ALT1 consume the whole stock (upper boundary = current stock 5)', async ({ page, api }) => {
    await ui.open(page, '/consume');
    await ui.pickProduct(page, 'SQE Mouse');
    await ui.setAmount(page, 5);
    expect(await ui.isValid(page.locator('#display_amount'))).toBe(true);
    await ui.submitConsume(page);

    await expect(ui.successToast(page)).toContainText('Removed 5 Pieces of SQE Mouse from stock');
    expect(await api.stockAmount(P.mouse)).toBe(0);
    expect(await api.entries(P.mouse)).toHaveLength(0);
    const consume = (await api.bookings(P.mouse)).filter((b) => b.transaction_type === 'consume');
    expect(consume.map((b) => b.amount)).toEqual([-5]);

    // A product without stock is no longer offered on the consume page
    await ui.open(page, '/consume');
    await expect(page.locator('#product_id option', { hasText: 'SQE Mouse' })).toHaveCount(0);
  });

  test('UC-03-ALT2 stock spread over several entries is consumed first-due-first-out', async ({ page, api }) => {
    const [late] = await api.purchase(P.keyboard, { amount: 3, best_before_date: '2031-01-01', location_id: L.warehouse });
    const [early] = await api.purchase(P.keyboard, { amount: 3, best_before_date: '2030-01-01', location_id: L.warehouse });

    await ui.open(page, '/consume');
    await ui.pickProduct(page, 'SQE Keyboard');
    await ui.setAmount(page, 4);
    await ui.submitConsume(page);

    await expect(ui.successToast(page)).toContainText('Removed 4 Pieces of SQE Keyboard from stock');
    expect(await api.stockAmount(P.keyboard)).toBe(2);
    const entries = await api.entries(P.keyboard);
    expect(entries).toHaveLength(1); // the earlier-due entry was used up completely
    expect(entries[0]).toMatchObject({ stock_id: late.stock_id, amount: 2, best_before_date: '2031-01-01' });
    const consume = (await api.bookings(P.keyboard)).filter((b) => b.transaction_type === 'consume');
    expect(consume.map((b) => [b.stock_id, b.amount])).toEqual([
      [early.stock_id, -3],
      [late.stock_id, -1],
    ]);
    expect(new Set(consume.map((b) => b.transaction_id)).size).toBe(1); // one transaction
  });

  test('UC-03-EXC1 amount larger than the stock (6 > 5) is rejected, stock unchanged', async ({ page, api }, testInfo) => {
    const consumeCalls = ui.recordApiCalls(page, /\/api\/stock\/products\/\d+\/consume$/);
    await ui.open(page, '/consume');
    await ui.pickProduct(page, 'SQE Mouse');
    await ui.setAmount(page, 6);
    await ui.submitConsume(page);

    expect(await ui.isValid(page.locator('#display_amount'))).toBe(false);
    await expect(ui.feedbackFor(page, 'display_amount')).toBeVisible();
    await expect(ui.feedbackFor(page, 'display_amount')).toContainText('0.0001 and 5');
    await expect(ui.successToast(page)).toHaveCount(0);
    await ui.evidenceShot(page, testInfo, 'UC-03-EXC1_amount-above-stock');
    expect(consumeCalls).toEqual([]);

    expect(await api.stockAmount(P.mouse)).toBe(5);
    expect((await api.bookings(P.mouse)).filter((b) => b.transaction_type === 'consume')).toHaveLength(0);
  });

  test('UC-03-EXC2 amount 0 (lower boundary) is rejected, stock unchanged', async ({ page, api }) => {
    const consumeCalls = ui.recordApiCalls(page, /\/api\/stock\/products\/\d+\/consume$/);
    await ui.open(page, '/consume');
    await ui.pickProduct(page, 'SQE Mouse');
    await ui.setAmount(page, 0);
    await ui.submitConsume(page);

    expect(await ui.isValid(page.locator('#display_amount'))).toBe(false);
    await expect(ui.feedbackFor(page, 'display_amount')).toBeVisible();
    await expect(ui.successToast(page)).toHaveCount(0);
    expect(consumeCalls).toEqual([]);
    expect(await api.stockAmount(P.mouse)).toBe(5);
    expect((await api.bookings(P.mouse)).filter((b) => b.transaction_type === 'consume')).toHaveLength(0);
  });

  test('UC-03-EXC3 stock reduced by another user after the form was opened - server rejects the consume', async ({ page, api }) => {
    await ui.open(page, '/consume');
    await ui.pickProduct(page, 'SQE Mouse'); // page still believes 5 are available
    await api.consume(P.mouse, { amount: 3 }); // concurrent consume in another session -> 2 left
    const before = await api.bookings(P.mouse);

    await ui.setAmount(page, 4);
    expect(await ui.isValid(page.locator('#display_amount'))).toBe(true); // client limit is stale
    await ui.submitConsume(page);

    // UI result: an error is shown; its technical details carry the server's reason (FR-06)
    const toast = ui.errorToast(page);
    await expect(toast).toBeVisible();
    await expect(ui.successToast(page)).toHaveCount(0);
    await toast.click();
    const details = page.getByRole('dialog');
    await expect(details).toContainText('Amount to be consumed cannot be > current unopened stock amount');

    // Postconditions: stock and journal unchanged by the rejected request
    expect(await api.stockAmount(P.mouse)).toBe(2);
    expect(await api.bookings(P.mouse)).toEqual(before);
  });

  test('UC-03-EXC3-D [D-UC-03] the rejection message itself states the reason', async ({ page, api }, testInfo) => {
    test.fail(true, 'D-UC-03: consume errors are shown as "Error while saving, probably this item already exists"');
    await ui.open(page, '/consume');
    await ui.pickProduct(page, 'SQE Mouse');
    await api.consume(P.mouse, { amount: 3 });
    await ui.setAmount(page, 4);
    await ui.submitConsume(page);
    await expect(ui.errorToast(page)).toBeVisible();
    await ui.evidenceShot(page, testInfo, 'UC-03-EXC3-D_D-UC-03_misleading-error');
    testInfo.annotations.push({ type: 'observed', description: `toast text: ${await ui.errorToast(page).innerText()}` });
    // Expected: the visible message explains the limit (not "item already exists")
    await expect(ui.errorToast(page)).toContainText(/cannot be >|not enough|stock/i, { timeout: 2000 });
  });
});
