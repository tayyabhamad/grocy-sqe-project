/**
 * W1 Purchase (UC-01) as a keyboard-only user — Area 3a usability test.
 *
 * Task: the Inventory Manager receives 10 x "SQE Keyboard" (stock 0 at start) using only the keyboard.
 * Checks
 *   - focus reaches the required fields and the submit button in the expected (visual) order with Tab,
 *     and in reverse with Shift+Tab (WCAG 2.4.3 Focus Order, 2.1.1 Keyboard);
 *   - the keyboard alone submits the form: Space on the focused OK button, then Enter inside a field;
 *   - the confirmation toast "Added … to stock" is shown (FR-01) and the shared record changed as
 *     expected, read back through the API (FR-11): stock 0 -> 10 -> 15, two purchase bookings.
 */
import { expect, test } from '@playwright/test';
import {
  bookings,
  focusedDescriptor,
  login,
  pickProductByKeyboard,
  productIdByName,
  resetDb,
  stockAmount,
  successToast,
  walkFocus,
  writeEvidence,
} from './support/grocy';

// Expected focus order on /purchase once a product is picked (visual top-to-bottom order of the form).
// #qu_id is disabled by Grocy when the product has only one quantity unit (SQE Keyboard: Piece), so it
// is correctly skipped. Required fields: product, amount, due date. Submit: #save-purchase-button.
const EXPECTED_FORWARD = [
  '#best_before_date input', // Due date (required)
  '#price',
  '#shopping_location_id_text_input', // Store
  '#location_id_text_input', // Location
  '#note',
  '#save-purchase-button', // OK (submit)
];
const EXPECTED_BACKWARD = [...EXPECTED_FORWARD].reverse().slice(1).concat('#display_amount');

test.beforeEach(() => resetDb());

test('W1 purchase - keyboard only: Tab/Shift+Tab order, Space/Enter submit, toast + API read-back', async ({ page, request }, testInfo) => {
  const productId = await productIdByName(request, 'SQE Keyboard');
  expect(await stockAmount(request, productId), 'precondition: SQE Keyboard stock is 0').toBe(0);

  await login(page, 'manager');
  await page.goto('/purchase');

  // 1. The first required field (Product) receives focus automatically.
  await expect(page.locator('#product_id_text_input')).toBeFocused();
  const start = await focusedDescriptor(page);

  // 2. Pick the product with typing + Enter; Grocy moves focus to the required Amount field.
  await pickProductByKeyboard(page, 'SQE Keyboard');
  await expect(page.locator('#location_id_text_input')).toHaveValue('Warehouse'); // product defaults loaded
  await expect(page.locator('#best_before_date input')).toHaveValue('2999-12-31'); // "never overdue" default
  await page.keyboard.press('ControlOrMeta+a');
  await page.keyboard.type('10');
  await expect(page.locator('#display_amount')).toHaveValue('10');

  // 3. Forward Tab order from Amount to the OK button.
  const forward = await walkFocus(page, 'Tab', EXPECTED_FORWARD.length);
  // 4. Reverse order with Shift+Tab back to Amount.
  const backward = await walkFocus(page, 'Shift+Tab', EXPECTED_BACKWARD.length);
  // 5. Controls that a keyboard user can never reach with Tab (tabindex="-1") — recorded as a finding.
  const skipped = await page.evaluate(() =>
    Array.from(document.querySelectorAll('#purchase-form [tabindex="-1"]')).map((e) => `#${(e as HTMLElement).id}`),
  );

  writeEvidence('w1-keyboard-focus-order.json', {
    test: testInfo.title,
    screen: '/purchase',
    user: 'manager',
    initialFocus: start,
    afterProductPicked: '#display_amount',
    expectedForward: EXPECTED_FORWARD,
    observedForward: forward,
    expectedBackward: EXPECTED_BACKWARD,
    observedBackward: backward,
    controlsRemovedFromTabOrder: skipped,
    recordedAt: new Date().toISOString(),
  });
  expect(forward, 'Tab order: amount -> due date -> price -> store -> location -> note -> OK').toEqual(EXPECTED_FORWARD);
  expect(backward, 'Shift+Tab walks the same path in reverse').toEqual(EXPECTED_BACKWARD);
  if (skipped.length) {
    testInfo.annotations.push({ type: 'finding D-UX-03', description: `not reachable with Tab: ${skipped.join(', ')}` });
  }

  // 6. Keyboard submit #1: Tab forward to the OK button and press Space.
  await walkFocus(page, 'Tab', EXPECTED_FORWARD.length);
  await expect(page.locator('#save-purchase-button')).toBeFocused();
  await page.keyboard.press('Space');
  await expect(successToast(page)).toContainText('Added 10 Pieces of SQE Keyboard to stock');
  await page.screenshot({ path: testInfo.outputPath('w1-toast-space.png') });
  await expect.poll(() => stockAmount(request, productId)).toBe(10);

  // 7. Keyboard submit #2: after saving, focus returns to Product; Enter inside the amount field submits.
  await expect(page.locator('#product_id_text_input')).toBeFocused();
  await pickProductByKeyboard(page, 'SQE Keyboard');
  await expect(page.locator('#location_id_text_input')).toHaveValue('Warehouse');
  await page.keyboard.press('ControlOrMeta+a');
  await page.keyboard.type('5');
  await page.keyboard.press('Enter');
  await expect(successToast(page).filter({ hasText: 'Added 5 Pieces of SQE Keyboard to stock' })).toBeVisible();
  await page.screenshot({ path: testInfo.outputPath('w1-toast-enter.png') });

  // 8. Postcondition through the API: stock 15, two active purchase bookings of 10 and 5.
  await expect.poll(() => stockAmount(request, productId)).toBe(15);
  const log = (await bookings(request, productId)).filter((b) => b.transaction_type === 'purchase' && Number(b.undone) === 0);
  expect(log.map((b) => Number(b.amount))).toEqual([10, 5]);
});
