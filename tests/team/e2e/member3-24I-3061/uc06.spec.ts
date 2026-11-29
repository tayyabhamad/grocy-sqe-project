/**
 * UC-06 Role-restricted stock handling: Purchasing Clerk vs Inventory Manager - Member 3 (24I-3061)
 * Spec: docs/sqe/usecases/UC-06-role-restricted-stock-handling.md   Traces: FR-10, FR-11, FR-01, FR-05, FR-09
 * Roles (docs/sqe/00-test-basis.md section 4): clerk = STOCK_PURCHASE only, manager = STOCK (all stock permissions).
 */
import { test, expect } from '../support/fixtures';
import { L, P } from '../support/env';
import { seedInfo } from '../support/grocyctl';
import * as ui from '../support/ui';

test.describe('UC-06 Role-restricted stock handling', () => {
  test('UC-06-MAIN clerk receives 5 SQE Keyboard (purchase is allowed for STOCK_PURCHASE)', async ({ page, api }) => {
    await ui.login(page, 'clerk');
    await ui.open(page, '/purchase');
    await ui.pickProduct(page, 'SQE Keyboard');
    await ui.setAmount(page, 5);
    await ui.submitPurchase(page);

    await expect(ui.successToast(page)).toContainText('Added 5 Pieces of SQE Keyboard to stock');
    expect(await api.stockAmount(P.keyboard)).toBe(5);
    const bookings = await api.bookings(P.keyboard);
    expect(bookings).toHaveLength(1);
    expect(bookings[0]).toMatchObject({ transaction_type: 'purchase', amount: 5, undone: 0, user_id: seedInfo().users.clerk.id });
  });

  test('UC-06-ALT1 clerk checks the stock overview - stock visible, consume actions disabled', async ({ page, api }) => {
    await api.as('clerk').purchase(P.keyboard, { amount: 5, best_before_date: '2999-12-31', location_id: L.warehouse });
    await ui.login(page, 'clerk');
    await ui.open(page, '/stockoverview');
    await expect(page.locator('#product-1-amount')).toHaveText('5');
    await expect(page.locator('#product-2-amount')).toHaveText('5');
    // Actions needing STOCK_CONSUME are rendered disabled for the clerk
    await expect(page.locator('#product-1-row a.product-consume-button').first()).toHaveClass(/disabled/);
    await expect(page.locator('#product-1-consume-all-button')).toHaveClass(/disabled/);
    await expect(page.locator('li.permission-STOCK_CONSUME').first()).toHaveClass(/disabled/);
    await expect(page.locator('li.permission-STOCK_PURCHASE').first()).not.toHaveClass(/disabled/);
    expect(await api.stockAmount(P.keyboard)).toBe(5); // reading changes nothing
  });

  test('UC-06-ALT2 manager consumes the stock the clerk received (hand-over between roles)', async ({ page, api }) => {
    const [clerkPurchase] = await api.as('clerk').purchase(P.keyboard, { amount: 5, best_before_date: '2999-12-31', location_id: L.warehouse });
    await ui.login(page, 'manager');
    await ui.open(page, '/consume');
    await expect(page.locator('li.permission-STOCK_CONSUME').first()).not.toHaveClass(/disabled/);
    await ui.pickProduct(page, 'SQE Keyboard');
    await ui.setAmount(page, 2);
    await ui.submitConsume(page);

    await expect(ui.successToast(page)).toContainText('Removed 2 Pieces of SQE Keyboard from stock');
    expect(await api.stockAmount(P.keyboard)).toBe(3);
    const consume = (await api.bookings(P.keyboard)).find((b) => b.transaction_type === 'consume')!;
    expect(consume).toMatchObject({ amount: -2, stock_id: clerkPurchase.stock_id, user_id: seedInfo().users.manager.id });

    await ui.open(page, '/stockjournal');
    await expect(ui.journalRow(page, clerkPurchase.id)).toContainText('Colin Clerk');
    await expect(ui.journalRow(page, consume.id)).toContainText('Maya Manager');
  });

  test('UC-06-EXC1 clerk tries to consume on the consume page - refused (403), stock unchanged', async ({ page, api }) => {
    const statuses: number[] = [];
    page.on('response', (r) => {
      if (/\/api\/stock\/products\/\d+\/consume$/.test(new URL(r.url()).pathname)) statuses.push(r.status());
    });
    await ui.login(page, 'clerk');
    await ui.open(page, '/consume');
    await ui.pickProduct(page, 'SQE Mouse');
    await ui.setAmount(page, 1);
    await ui.submitConsume(page);

    const toast = ui.errorToast(page);
    await expect(toast).toBeVisible();
    await expect(ui.successToast(page)).toHaveCount(0);
    expect(statuses).toEqual([403]);
    await toast.click();
    await expect(page.getByRole('dialog')).toContainText('Permission missing: STOCK_CONSUME');

    expect(await api.stockAmount(P.mouse)).toBe(5);
    expect((await api.bookings(P.mouse)).filter((b) => b.transaction_type === 'consume')).toHaveLength(0);
  });

  test('UC-06-EXC1-D [D-UC-05] clerk is not offered a usable consume form / is told the permission is missing', async ({ page }, testInfo) => {
    test.fail(true, 'D-UC-05: /consume is fully usable for a clerk and the 403 is shown as "probably this item already exists"');
    await ui.login(page, 'clerk');
    await ui.open(page, '/consume');
    await ui.pickProduct(page, 'SQE Mouse');
    await ui.setAmount(page, 1);
    const okEnabled = await page.locator('#save-consume-button').isEnabled();
    await ui.submitConsume(page);
    await expect(ui.errorToast(page)).toBeVisible();
    await ui.evidenceShot(page, testInfo, 'UC-06-EXC1-D_D-UC-05_clerk-consume-message');
    testInfo.annotations.push({ type: 'observed', description: `OK button enabled for clerk=${okEnabled}; toast="${(await ui.errorToast(page).innerText()).replace(/\s+/g, ' ')}"` });
    await expect(ui.errorToast(page)).toContainText(/permission/i, { timeout: 2000 });
  });

  test('UC-06-EXC2 clerk tries to undo a booking in the stock journal - refused, booking stays active', async ({ page, api }) => {
    const [purchase] = await api.as('clerk').purchase(P.keyboard, { amount: 5, best_before_date: '2999-12-31', location_id: L.warehouse });
    await ui.login(page, 'clerk');
    await ui.open(page, '/stockjournal');
    await ui.journalUndoButton(page, purchase.id).click();

    await expect(ui.errorToast(page)).toContainText('Permission missing: STOCK_EDIT');
    await expect(ui.successToast(page)).toHaveCount(0);
    await expect(ui.journalRow(page, purchase.id)).not.toContainText('Undone on');
    expect((await api.booking(purchase.id)).undone).toBe(0);
    expect(await api.stockAmount(P.keyboard)).toBe(5);
  });

  test('UC-06-EXC3 clerk calls the consume API directly - HTTP 403, nothing changes', async ({ api }) => {
    const r = await api.as('clerk').call('POST', `stock/products/${P.mouse}/consume`, { amount: 1, transaction_type: 'consume' });
    expect(r.status).toBe(403);
    expect(r.body.error_message).toBe('Permission missing: STOCK_CONSUME');
    const u = await api.as('clerk').call('POST', `stock/bookings/1/undo`);
    expect(u.status).toBe(403);
    expect(u.body.error_message).toBe('Permission missing: STOCK_EDIT');
    expect(await api.stockAmount(P.mouse)).toBe(5);
    expect((await api.booking(1)).undone).toBe(0);
    expect((await api.bookings(P.mouse)).filter((b) => b.transaction_type === 'consume')).toHaveLength(0);
  });

  test('UC-06-EXC3-D [D-UC-06] the 403 response must not disclose server internals (A-03)', async ({ api }, testInfo) => {
    test.fail(true, 'D-UC-06: error_details.stack_trace and absolute file paths are returned to the client');
    const r = await api.as('clerk').call('POST', `stock/products/${P.mouse}/consume`, { amount: 1, transaction_type: 'consume' });
    const raw = JSON.stringify(r.body);
    testInfo.annotations.push({ type: 'observed', description: `status=${r.status}; keys=${Object.keys(r.body ?? {}).join(',')}; has stack_trace=${raw.includes('stack_trace')}; body length=${raw.length}` });
    await testInfo.attach('403-response-body.json', { body: JSON.stringify(r.body, null, 2), contentType: 'application/json' });
    expect(r.status).toBe(403);
    expect(raw).not.toContain('stack_trace');
    expect(raw).not.toMatch(/StockApiController\.php|[A-Za-z]:\\\\|\/home\/|\/var\//);
  });
});
