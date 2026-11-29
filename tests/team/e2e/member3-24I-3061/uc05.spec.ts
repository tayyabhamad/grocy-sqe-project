/**
 * UC-05 Weigh-in purchase and consume of a tare-weight product - Member 3 (24I-3061)
 * Spec: docs/sqe/usecases/UC-05-tare-weight-handling.md   Traces: FR-04, BR-03, BR-01, FR-01, FR-05
 * Seed precondition: SQE Flour Jar, tare weight 200 g, net stock 1000 g (gross on the scale = 1200 g).
 */
import { test, expect } from '../support/fixtures';
import type { GrocyApi } from '../support/api';
import { P } from '../support/env';
import * as ui from '../support/ui';

const TARE = 200;
const NET = 1000;

async function assertUnchanged(api: GrocyApi) {
  expect(await api.stockAmount(P.flour)).toBe(NET);
  const bookings = await api.bookings(P.flour);
  expect(bookings).toHaveLength(1); // only the seed purchase
  expect(bookings[0]).toMatchObject({ transaction_type: 'purchase', amount: NET, undone: 0 });
}

test.describe('UC-05 Tare-weight weigh-in', () => {
  test.beforeEach(async ({ page, api }) => {
    const p = await api.product(P.flour);
    expect(p.product).toMatchObject({ enable_tare_weight_handling: 1, tare_weight: TARE });
    expect(Number(p.stock_amount)).toBe(NET);
    await ui.login(page, 'manager');
  });

  test('UC-05-MAIN purchase by weighing the whole container (gross 1500 g -> 300 g added)', async ({ page, api }) => {
    await ui.open(page, '/purchase');
    await ui.pickProduct(page, 'SQE Flour Jar');
    await expect(page.locator('#tare-weight-handling-info')).toBeVisible();
    await expect(page.locator('#qu_id')).toBeDisabled(); // unit fixed to the stock unit (Gram)
    await expect(page.locator('#display_amount')).toHaveAttribute('min', String(TARE + NET)); // must exceed tare + stock
    await ui.setAmount(page, 1500);
    await ui.submitPurchase(page);

    await expect(ui.successToast(page)).toContainText('Added 300 Grams of SQE Flour Jar to stock');
    expect(await api.stockAmount(P.flour)).toBe(1300);
    const purchases = (await api.bookings(P.flour)).filter((b) => b.transaction_type === 'purchase');
    expect(purchases.map((b) => b.amount)).toEqual([NET, 300]); // posted = gross - tare - stock
    expect((await api.entries(P.flour)).map((e) => e.amount).sort((a, b) => a - b)).toEqual([300, NET]);
  });

  test('UC-05-ALT1 consume by weighing the remaining container (gross 900 g -> 300 g consumed)', async ({ page, api }) => {
    await ui.open(page, '/consume');
    await ui.pickProduct(page, 'SQE Flour Jar');
    await expect(page.locator('#tare-weight-handling-info')).toBeVisible();
    await expect(page.locator('#consume-exact-amount-group')).toBeVisible();
    await expect(page.locator('#display_amount')).toHaveAttribute('min', String(TARE));
    await ui.setAmount(page, 900);
    await ui.submitConsume(page);

    await expect(ui.successToast(page)).toContainText('Removed 300 Grams of SQE Flour Jar from stock');
    expect(await api.stockAmount(P.flour)).toBe(700);
    const consume = (await api.bookings(P.flour)).filter((b) => b.transaction_type === 'consume');
    expect(consume.map((b) => b.amount)).toEqual([-300]);
  });

  test('UC-05-ALT2 consume an exact net amount (checkbox "Consume exact amount", 250 g)', async ({ page, api }) => {
    await ui.open(page, '/consume');
    await ui.pickProduct(page, 'SQE Flour Jar');
    await page.locator('label[for="consume-exact-amount"]').click();
    await expect(page.locator('#consume-exact-amount')).toBeChecked();
    await expect(page.locator('#tare-weight-handling-info')).toBeHidden(); // no weighing in exact mode
    await ui.setAmount(page, 250);
    await ui.submitConsume(page);

    await expect(ui.successToast(page)).toContainText('Removed 250 Grams of SQE Flour Jar from stock');
    expect(await api.stockAmount(P.flour)).toBe(750);
    const consume = (await api.bookings(P.flour)).filter((b) => b.transaction_type === 'consume');
    expect(consume.map((b) => b.amount)).toEqual([-250]);
  });

  test('UC-05-ALT3 empty container weighed (gross = tare 200 g) consumes the whole stock', async ({ page, api }) => {
    await ui.open(page, '/consume');
    await ui.pickProduct(page, 'SQE Flour Jar');
    await ui.setAmount(page, TARE);
    expect(await ui.isValid(page.locator('#display_amount'))).toBe(true); // boundary: gross == tare is allowed
    await ui.submitConsume(page);

    await expect(ui.successToast(page)).toContainText('Removed 1000 Grams of SQE Flour Jar from stock');
    expect(await api.stockAmount(P.flour)).toBe(0);
    expect(await api.entries(P.flour)).toHaveLength(0);
  });

  test('UC-05-EXC1 purchase gross weight below tare + stock (1100 g < 1200 g) is rejected', async ({ page, api }) => {
    const addCalls = ui.recordApiCalls(page, /\/api\/stock\/products\/\d+\/add$/);
    await ui.open(page, '/purchase');
    await ui.pickProduct(page, 'SQE Flour Jar');
    await ui.setAmount(page, 1100);
    await ui.submitPurchase(page);

    expect(await ui.isValid(page.locator('#display_amount'))).toBe(false);
    await expect(ui.feedbackFor(page, 'display_amount')).toBeVisible();
    await expect(ui.feedbackFor(page, 'display_amount')).toContainText(/1,?200/); // shown locale-formatted ("1,200")
    await expect(ui.successToast(page)).toHaveCount(0);
    expect(addCalls).toEqual([]);
    await assertUnchanged(api);
  });

  test('UC-05-EXC2 [D-UC-02] purchase gross weight equal to tare + stock (1200 g) - rejection must be shown', async ({ page, api }, testInfo) => {
    test.fail(true, 'D-UC-02: the page accepts 1200 (min is inclusive), the server answers 400 and the page shows no message at all');
    const responses: number[] = [];
    page.on('response', (r) => {
      if (/\/api\/stock\/products\/\d+\/add$/.test(new URL(r.url()).pathname)) responses.push(r.status());
    });
    await ui.open(page, '/purchase');
    await ui.pickProduct(page, 'SQE Flour Jar');
    await ui.setAmount(page, TARE + NET);
    await ui.submitPurchase(page);
    await expect.poll(() => responses.length).toBeGreaterThan(0);
    await page.waitForLoadState('networkidle');
    await ui.evidenceShot(page, testInfo, 'UC-05-EXC2_D-UC-02_silent-rejection');
    testInfo.annotations.push({ type: 'observed', description: `POST /add statuses=${JSON.stringify(responses)}; toasts=${await ui.anyToast(page).count()}; amount field valid=${await ui.isValid(page.locator('#display_amount'))}` });

    // Server protects the rule (BR-03): stock unchanged
    expect(responses).toEqual([400]);
    await assertUnchanged(api);
    // Expected: the actor is told why nothing happened (error toast or field feedback)
    await expect(ui.errorToast(page).or(ui.feedbackFor(page, 'display_amount'))).toBeVisible({ timeout: 3000 });
  });

  test('UC-05-EXC3 consume gross weight below the tare (150 g < 200 g) is rejected', async ({ page, api }) => {
    const consumeCalls = ui.recordApiCalls(page, /\/api\/stock\/products\/\d+\/consume$/);
    await ui.open(page, '/consume');
    await ui.pickProduct(page, 'SQE Flour Jar');
    await ui.setAmount(page, 150);
    await ui.submitConsume(page);

    expect(await ui.isValid(page.locator('#display_amount'))).toBe(false);
    await expect(ui.feedbackFor(page, 'display_amount')).toContainText('200');
    await expect(ui.successToast(page)).toHaveCount(0);
    expect(consumeCalls).toEqual([]);
    await assertUnchanged(api);
  });

  test('UC-05-EXC4 consume gross weight above tare + stock (1300 g > 1200 g) is rejected', async ({ page, api }) => {
    const consumeCalls = ui.recordApiCalls(page, /\/api\/stock\/products\/\d+\/consume$/);
    await ui.open(page, '/consume');
    await ui.pickProduct(page, 'SQE Flour Jar');
    await ui.setAmount(page, 1300);
    await ui.submitConsume(page);

    expect(await ui.isValid(page.locator('#display_amount'))).toBe(false);
    await expect(ui.feedbackFor(page, 'display_amount')).toContainText(/1,?200/); // shown locale-formatted ("1,200")
    await expect(ui.successToast(page)).toHaveCount(0);
    expect(consumeCalls).toEqual([]);
    await assertUnchanged(api);
  });
});
