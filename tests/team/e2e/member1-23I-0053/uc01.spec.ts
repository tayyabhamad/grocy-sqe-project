/**
 * UC-01 Receive purchased stock (W1 Purchase) - Member 1 (23I-0053)
 * Spec: docs/sqe/usecases/UC-01-receive-purchased-stock.md   Traces: FR-01, FR-02, FR-03, BR-01, BR-02, FR-11
 * Every test starts from the golden seed DB (fixture freshDb): SQE Keyboard stock 0, SQE Milk stock 0.
 */
import { test, expect } from '../support/fixtures';
import { addDays } from '../support/api';
import { L, P } from '../support/env';
import { seedInfo } from '../support/grocyctl';
import * as ui from '../support/ui';

test.describe('UC-01 Receive purchased stock', () => {
  test.beforeEach(async ({ page, api }) => {
    // Precondition: product active, no stock, no bookings; actor logged in with STOCK_PURCHASE.
    expect(await api.stockAmount(P.keyboard)).toBe(0);
    expect(await api.bookings(P.keyboard)).toHaveLength(0);
    await ui.login(page, 'manager');
    await ui.open(page, '/purchase');
  });

  test('UC-01-MAIN manager purchases 10 SQE Keyboard with price and default location / due date', async ({ page, api }) => {
    await ui.pickProduct(page, 'SQE Keyboard');
    // System proposes the product defaults: location Warehouse, due date "Never overdue" (default_best_before_days = -1)
    await expect(page.locator('#location_id_text_input')).toHaveValue('Warehouse');
    await expect(page.locator('#datetimepicker-shortcut')).toBeChecked();
    await expect(ui.dueDateInput(page)).toHaveValue('2999-12-31');

    await ui.setAmount(page, 10);
    await ui.setPrice(page, 25);
    await ui.submitPurchase(page);

    // UI result
    await expect(ui.successToast(page)).toContainText('Added 10 Pieces of SQE Keyboard to stock');
    await expect(page.locator('#product_id_text_input')).toHaveValue(''); // form reset for the next item

    // Postconditions (shared record)
    expect(await api.stockAmount(P.keyboard)).toBe(10);
    const entries = await api.entries(P.keyboard);
    expect(entries).toHaveLength(1);
    expect(entries[0]).toMatchObject({ amount: 10, location_id: L.warehouse, best_before_date: '2999-12-31', price: 25 });
    const bookings = await api.bookings(P.keyboard);
    expect(bookings).toHaveLength(1);
    expect(bookings[0]).toMatchObject({ transaction_type: 'purchase', amount: 10, undone: 0, location_id: L.warehouse, stock_id: entries[0].stock_id, user_id: seedInfo().users.manager.id });
  });

  test('UC-01-ALT1 no due date entered - product default (today + 7 days) is proposed and stored', async ({ page, api }) => {
    const today = await api.serverToday();
    await ui.pickProduct(page, 'SQE Milk');
    await expect(page.locator('#location_id_text_input')).toHaveValue('Fridge');
    await expect(page.locator('#datetimepicker-shortcut')).not.toBeChecked();
    await expect(ui.dueDateInput(page)).toHaveValue(addDays(today, 7)); // FR-02 / BR-02 ELSE-IF branch (> 0 days)

    await ui.setAmount(page, 2);
    await ui.submitPurchase(page);

    await expect(ui.successToast(page)).toContainText('Added 2 Packs of SQE Milk to stock');
    expect(await api.stockAmount(P.milk)).toBe(2);
    const entries = await api.entries(P.milk);
    expect(entries).toHaveLength(1);
    expect(entries[0]).toMatchObject({ amount: 2, location_id: L.fridge, best_before_date: addDays(today, 7) });
    const bookings = await api.bookings(P.milk);
    expect(bookings).toHaveLength(1);
    expect(bookings[0]).toMatchObject({ transaction_type: 'purchase', amount: 2, undone: 0 });
  });

  test('UC-01-ALT2 purchase into a freezer location - due date switches to the after-freezing default (today + 30)', async ({ page, api }) => {
    const today = await api.serverToday();
    await ui.pickProduct(page, 'SQE Milk');
    await expect(ui.dueDateInput(page)).toHaveValue(addDays(today, 7));
    await ui.pickPurchaseLocation(page, 'Freezer');
    await expect(ui.dueDateInput(page)).toHaveValue(addDays(today, 30)); // BR-02 freezer branch

    await ui.setAmount(page, 3);
    await ui.submitPurchase(page);

    await expect(ui.successToast(page)).toContainText('Added 3 Packs of SQE Milk to stock');
    const entries = await api.entries(P.milk);
    expect(entries).toHaveLength(1);
    expect(entries[0]).toMatchObject({ amount: 3, location_id: L.freezer, best_before_date: addDays(today, 30) });
    const bookings = await api.bookings(P.milk);
    expect(bookings[0]).toMatchObject({ transaction_type: 'purchase', amount: 3, location_id: L.freezer, undone: 0 });
  });

  test('UC-01-ALT3 price entered as total price - unit price is derived and stored', async ({ page, api }) => {
    await ui.pickProduct(page, 'SQE Keyboard');
    await ui.setAmount(page, 4);
    await ui.setPrice(page, 100, 'total');
    await expect(page.locator('#price-hint')).toContainText('per Piece');

    await ui.submitPurchase(page);

    await expect(ui.successToast(page)).toContainText('Added 4 Pieces of SQE Keyboard to stock');
    expect(await api.stockAmount(P.keyboard)).toBe(4);
    const entries = await api.entries(P.keyboard);
    expect(entries).toHaveLength(1);
    expect(entries[0]).toMatchObject({ amount: 4, price: 25 }); // 100 / 4
    const bookings = await api.bookings(P.keyboard);
    expect(bookings[0]).toMatchObject({ transaction_type: 'purchase', amount: 4, price: 25 });
  });

  test('UC-01-EXC1 amount 0 (lower boundary) is rejected - no booking, stock unchanged', async ({ page, api }) => {
    const addCalls = ui.recordApiCalls(page, /\/api\/stock\/products\/\d+\/add$/);
    await ui.pickProduct(page, 'SQE Keyboard');
    await ui.setAmount(page, 0);
    await ui.submitPurchase(page);

    // UI result: field invalid with the boundary message, no success toast
    expect(await ui.isValid(page.locator('#display_amount'))).toBe(false);
    await expect(ui.feedbackFor(page, 'display_amount')).toBeVisible();
    await expect(ui.feedbackFor(page, 'display_amount')).toContainText('0.0001');
    await expect(ui.successToast(page)).toHaveCount(0);
    expect(addCalls).toEqual([]);

    // Postconditions: nothing changed (FR-03, BR-01)
    expect(await api.stockAmount(P.keyboard)).toBe(0);
    expect(await api.entries(P.keyboard)).toHaveLength(0);
    expect(await api.bookings(P.keyboard)).toHaveLength(0);
  });

  test('UC-01-EXC2 inactive product (SQE Discontinued) cannot be purchased', async ({ page, api }) => {
    const addCalls = ui.recordApiCalls(page, /\/api\/stock\/products\/\d+\/add$/);
    // UI: the inactive product is not offered by the product picker
    await expect(page.locator('#product_id option', { hasText: 'SQE Discontinued' })).toHaveCount(0);
    const input = page.locator('#product_id_text_input');
    await input.click();
    await input.pressSequentially('SQE Discontinued', { delay: 15 });
    await expect(page.locator('ul.typeahead:visible li')).toHaveCount(0); // no suggestion
    await page.locator('#display_amount').click(); // actor moves on to the next field
    // Grocy finds the name among the (inactive) products and refuses it with a picker error, no product is selected
    await expect(page.locator('#custom-productpicker-error')).toBeVisible();
    await expect(page.locator('#custom-productpicker-error')).toContainText('This product is not in stock');
    await expect(page.getByRole('dialog')).toHaveCount(0);
    await ui.submitPurchase(page);
    await expect(page.locator('#product_id')).toHaveValue('');
    await expect(ui.feedbackFor(page, 'product_id')).toContainText('You have to select a product');
    await expect(ui.successToast(page)).toHaveCount(0);
    expect(addCalls).toEqual([]);

    // Server side of FR-03 (the same request sent directly is rejected) and postconditions
    const direct = await api.call('POST', `stock/products/${P.discontinued}/add`, { amount: 1, transaction_type: 'purchase' });
    expect(direct.status).toBe(400);
    expect(direct.body.error_message).toBe('Product does not exist or is inactive');
    expect(await api.bookings(P.discontinued)).toHaveLength(0);
    expect((await api.call('GET', `stock/products/${P.discontinued}/entries`)).body).toEqual([]);
  });
});
