/**
 * UC-02 Undo a stock booking from the stock journal (W1 + W2) - Member 1 (23I-0053)
 * Spec: docs/sqe/usecases/UC-02-undo-stock-booking.md   Traces: FR-09, BR-04, FR-01, FR-05, FR-11
 * Preconditions are arranged through the API as the manager; the undo itself is done in the UI.
 */
import { test, expect } from '../support/fixtures';
import { L, P } from '../support/env';
import * as ui from '../support/ui';

test.describe('UC-02 Undo a stock booking', () => {
  test('UC-02-MAIN manager undoes a purchase booking in the stock journal', async ({ page, api }) => {
    const [purchase] = await api.purchase(P.keyboard, { amount: 10, best_before_date: '2999-12-31', price: 20, location_id: L.warehouse });
    expect(await api.stockAmount(P.keyboard)).toBe(10);

    await ui.login(page, 'manager');
    await ui.open(page, '/stockjournal');
    const row = ui.journalRow(page, purchase.id);
    await expect(row).toContainText('SQE Keyboard');
    await expect(row).toContainText('Purchase');
    await ui.journalUndoButton(page, purchase.id).click();

    // UI result
    await expect(ui.successToast(page)).toContainText('Booking successfully undone');
    await expect(row).toHaveClass(/text-muted/);
    await expect(row.locator('span.name-anchor')).toHaveClass(/text-strike-through/);
    await expect(row).toContainText('Undone on');
    await expect(ui.journalUndoButton(page, purchase.id)).toHaveClass(/disabled/);

    // Postconditions: booking Active -> Undone, stock effect reverted
    const b = await api.booking(purchase.id);
    expect(b.undone).toBe(1);
    expect(b.undone_timestamp).not.toBeNull();
    expect(await api.stockAmount(P.keyboard)).toBe(0);
    expect(await api.entries(P.keyboard)).toHaveLength(0);

    // State persists after reload (button stays disabled)
    await page.reload();
    await expect(ui.journalUndoButton(page, purchase.id)).toHaveClass(/disabled/);
  });

  test('UC-02-ALT1 manager undoes a consume booking - consumed amount returns to stock', async ({ page, api }) => {
    const seedPurchase = (await api.bookings(P.mouse))[0];
    const [consume] = await api.consume(P.mouse, { amount: 2 });
    expect(await api.stockAmount(P.mouse)).toBe(3);

    await ui.login(page, 'manager');
    await ui.open(page, '/stockjournal');
    await expect(ui.journalRow(page, consume.id)).toContainText('Consume');
    await ui.journalUndoButton(page, consume.id).click();

    await expect(ui.successToast(page)).toContainText('Booking successfully undone');
    await expect(ui.journalRow(page, consume.id)).toContainText('Undone on');

    expect((await api.booking(consume.id)).undone).toBe(1);
    expect((await api.booking(seedPurchase.id)).undone).toBe(0); // the purchase is untouched
    expect(await api.stockAmount(P.mouse)).toBe(5);
    const entries = await api.entries(P.mouse);
    expect(entries.reduce((s, e) => s + e.amount, 0)).toBe(5);
    expect(entries.every((e) => e.stock_id === seedPurchase.stock_id)).toBe(true); // same stock entry restored
  });

  test('UC-02-ALT2 undo directly from the purchase confirmation (toast Undo button)', async ({ page, api }) => {
    await ui.login(page, 'manager');
    await ui.open(page, '/purchase');
    await ui.pickProduct(page, 'SQE Keyboard');
    await ui.setAmount(page, 3);
    await ui.submitPurchase(page);
    const toast = ui.successToast(page).filter({ hasText: 'Added 3 Pieces of SQE Keyboard to stock' });
    await expect(toast).toBeVisible();
    expect(await api.stockAmount(P.keyboard)).toBe(3);

    await toast.getByText('Undo').click();
    await expect(ui.successToast(page).filter({ hasText: 'Transaction successfully undone' })).toBeVisible();

    const bookings = await api.bookings(P.keyboard);
    expect(bookings).toHaveLength(1);
    expect(bookings[0]).toMatchObject({ transaction_type: 'purchase', amount: 3, undone: 1 });
    expect(await api.stockAmount(P.keyboard)).toBe(0);
  });

  test('UC-02-ALT3 undo directly from the consume confirmation (toast Undo button)', async ({ page, api }) => {
    await ui.login(page, 'manager');
    await ui.open(page, '/consume');
    await ui.pickProduct(page, 'SQE Mouse');
    await ui.setAmount(page, 1);
    await ui.submitConsume(page);
    const toast = ui.successToast(page).filter({ hasText: 'Removed 1 Piece of SQE Mouse from stock' });
    await expect(toast).toBeVisible();
    expect(await api.stockAmount(P.mouse)).toBe(4);

    await toast.getByText('Undo').click();
    await expect(ui.successToast(page).filter({ hasText: 'Transaction successfully undone' })).toBeVisible();

    const consume = (await api.bookings(P.mouse)).find((b) => b.transaction_type === 'consume')!;
    expect(consume).toMatchObject({ amount: -1, undone: 1 });
    expect(await api.stockAmount(P.mouse)).toBe(5);
  });

  test('UC-02-EXC1 booking was already undone in another session - second undo is refused', async ({ page, api }) => {
    const [purchase] = await api.purchase(P.keyboard, { amount: 10, best_before_date: '2999-12-31', location_id: L.warehouse });
    await ui.login(page, 'manager');
    await ui.open(page, '/stockjournal');
    await expect(ui.journalUndoButton(page, purchase.id)).not.toHaveClass(/disabled/); // page shows it as Active

    // Meanwhile the booking is undone elsewhere (other tab / other manager)
    expect((await api.call('POST', `stock/bookings/${purchase.id}/undo`)).status).toBe(204);

    await ui.journalUndoButton(page, purchase.id).click();
    await expect(ui.errorToast(page)).toContainText('Booking does not exist or was already undone'); // BR-04: Undone -> anything is disallowed
    await expect(ui.successToast(page)).toHaveCount(0);

    // Postconditions: still exactly one undo, stock not reverted twice
    const b = await api.booking(purchase.id);
    expect(b.undone).toBe(1);
    expect(await api.stockAmount(P.keyboard)).toBe(0);
    await page.reload();
    await expect(ui.journalUndoButton(page, purchase.id)).toHaveClass(/disabled/);
  });

  test('UC-02-EXC2 purchase with a later dependent booking (transfer) cannot be undone', async ({ page, api }) => {
    const [purchase] = await api.purchase(P.keyboard, { amount: 10, best_before_date: '2999-12-31', location_id: L.warehouse });
    await api.transfer(P.keyboard, { amount: 4, location_id_from: L.warehouse, location_id_to: L.pantry });

    await ui.login(page, 'manager');
    await ui.open(page, '/stockjournal');
    await ui.journalUndoButton(page, purchase.id).click();

    await expect(ui.errorToast(page)).toContainText('Booking has subsequent dependent bookings, undo not possible');
    await expect(ui.successToast(page)).toHaveCount(0);
    await expect(ui.journalRow(page, purchase.id)).not.toContainText('Undone on');

    // Postconditions: booking stays Active, stock unchanged (6 Warehouse + 4 Pantry)
    expect((await api.booking(purchase.id)).undone).toBe(0);
    expect(await api.stockAmount(P.keyboard)).toBe(10);
    const entries = await api.entries(P.keyboard);
    const at = (loc: number) => entries.filter((e) => e.location_id === loc).reduce((s, e) => s + e.amount, 0);
    expect(at(L.warehouse)).toBe(6);
    expect(at(L.pantry)).toBe(4);
  });

  test('UC-02-EXC3 [D-UC-01] purchase whose stock was partly consumed must not be undoable', async ({ page, api }, testInfo) => {
    test.fail(true, 'D-UC-01: Grocy allows the undo (only later bookings with a correlation_id count as dependent), see docs/sqe/defects/found-e2e.md');
    const [purchase] = await api.purchase(P.keyboard, { amount: 10, best_before_date: '2999-12-31', location_id: L.warehouse });
    const [consume] = await api.consume(P.keyboard, { amount: 4 });
    expect(await api.stockAmount(P.keyboard)).toBe(6);

    await ui.login(page, 'manager');
    await ui.open(page, '/stockjournal');
    await ui.journalUndoButton(page, purchase.id).click();
    await expect(ui.anyToast(page).first()).toBeVisible(); // wait for the outcome, whatever it is
    await ui.evidenceShot(page, testInfo, 'UC-02-EXC3_D-UC-01_undo-after-consume');

    const b = await api.booking(purchase.id);
    const stock = await api.stockAmount(P.keyboard);
    testInfo.annotations.push({ type: 'observed', description: `purchase booking undone=${b.undone}, stock_amount=${stock}, consume booking ${consume.id} undone=${(await api.booking(consume.id)).undone}` });

    // Expected (A-02 / BR-04): refused like any other dependent booking; stock and journal stay consistent
    expect(b.undone, 'purchase booking must stay Active').toBe(0);
    expect(stock, 'stock must stay 6').toBe(6);
    await expect(ui.errorToast(page)).toContainText('undo not possible');
  });
});
