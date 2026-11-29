/**
 * Area 3a — keyboard / visibility findings found while running the task tests, codified so the
 * evidence is reproducible. Tests marked test.fail() assert the EXPECTED behaviour and document a
 * known defect (reported as "expected to fail"); the others guard the /consume screen fix.
 */
import { expect, Page, test } from '@playwright/test';
import { focusedDescriptor, login, pickProductByKeyboard, resetDb, writeEvidence } from './support/grocy';

test.beforeEach(() => resetDb());

/** Tab up to `max` times; return the sequence and the first greyed-out (no permission) menu entry reached. */
async function tabUntilNotAllowed(page: Page, max = 60) {
  const seq: string[] = [];
  for (let i = 0; i < max; i++) {
    await page.keyboard.press('Tab');
    const d = await page.evaluate(() => {
      const e = document.activeElement as HTMLElement | null;
      return { text: (e?.innerText ?? '').trim(), href: e?.getAttribute('href') ?? null, notAllowed: !!e?.closest('.not-allowed') };
    });
    seq.push(d.text || (await focusedDescriptor(page)));
    if (d.notAllowed) return { seq, hit: { presses: i + 1, ...d } };
  }
  return { seq, hit: null as null | { presses: number; text: string; href: string | null } };
}

test('D-UX-02 purchase: Tab from the empty Product field moves on to the next field', async ({ page }) => {
  test.fail(true, 'D-UX-02: purchase.js sends focus back to Product while it is empty (forward Tab cannot leave the field)');
  await login(page, 'manager');
  await page.goto('/purchase');
  await expect(page.locator('#product_id_text_input')).toBeFocused();
  const seq: string[] = [];
  for (let i = 0; i < 5; i++) {
    await page.keyboard.press('Tab');
    await page.waitForTimeout(800); // longer than Grocy.FormFocusDelay (500 ms) used by the bounce-back timer
    seq.push(await focusedDescriptor(page));
  }
  writeEvidence('d-ux-02-purchase-empty-product-tab.json', { screen: '/purchase', pressedTab: 5, focusAfterEachTab: seq, recordedAt: new Date().toISOString() });
  expect(seq[0], 'first Tab moves to Amount and focus stays there').toBe('#display_amount');
});

test('D-UX-04 stock overview: menu entries without permission are not reachable/operable by keyboard', async ({ page }, testInfo) => {
  test.fail(true, 'D-UX-04: greyed-out menu entries are only styled (opacity, pointer-events) - still in Tab order and Enter opens them');
  await login(page, 'manager');
  await page.goto('/stockoverview');
  await page.locator('#stock-overview-table tbody tr').first().waitFor();
  const { seq, hit } = await tabUntilNotAllowed(page);
  let afterEnter: string | null = null;
  if (hit) {
    await page.keyboard.press('Enter');
    await page.waitForLoadState('networkidle');
    afterEnter = new URL(page.url()).pathname;
    await page.screenshot({ path: testInfo.outputPath('d-ux-04-after-enter.png') });
  }
  writeEvidence('d-ux-04-not-allowed-menu-keyboard.json', {
    screen: '/stockoverview', user: 'manager', firstNotAllowedReached: hit, tabSequence: seq, urlAfterEnter: afterEnter, recordedAt: new Date().toISOString(),
  });
  expect(hit, 'no greyed-out entry receives keyboard focus').toBeNull();
});

test('Fix check /consume: greyed-out menu entries are out of the Tab order and marked aria-disabled', async ({ page }) => {
  await login(page, 'manager');
  await page.goto('/consume');
  await expect(page.locator('#product_id_text_input')).toBeFocused();
  const { seq, hit } = await tabUntilNotAllowed(page, 45);
  writeEvidence('fix-consume-not-allowed-menu-keyboard.json', { screen: '/consume', firstNotAllowedReached: hit, tabSequence: seq, recordedAt: new Date().toISOString() });
  expect(hit).toBeNull();
  const notAllowedLinks = page.locator('#mainNav .not-allowed > a');
  expect(await notAllowedLinks.count()).toBeGreaterThan(0);
  for (const a of await notAllowedLinks.all()) {
    await expect(a).toHaveAttribute('aria-disabled', 'true');
    await expect(a).toHaveAttribute('tabindex', '-1');
  }
});

for (const screen of ['/purchase', '/consume'] as const) {
  test(`D-UX-05 ${screen}: the typed amount stays visible when the amount is flagged invalid`, async ({ page }) => {
    if (screen === '/purchase') test.fail(true, 'D-UX-05: 36px validation padding leaves a 3px text box on /purchase (not fixed)');
    await login(page, 'manager');
    await page.goto(screen);
    await pickProductByKeyboard(page, screen === '/consume' ? 'SQE Mouse' : 'SQE Keyboard');
    await page.locator('#display_amount').fill(screen === '/consume' ? '7' : '0');
    await page.locator(screen === '/consume' ? '#save-consume-button' : '#save-purchase-button').click();
    await expect(page.locator('#group-display_amount .invalid-feedback')).toBeVisible();
    const box = await page.locator('#display_amount').evaluate((e: HTMLInputElement) => {
      const cs = getComputedStyle(e);
      const outer = e.getBoundingClientRect().width;
      const px = (v: string) => parseFloat(v) || 0;
      const textBoxWidth = outer - px(cs.borderLeftWidth) - px(cs.borderRightWidth) - px(cs.paddingLeft) - px(cs.paddingRight);
      return { outerWidth: +outer.toFixed(2), paddingLeft: cs.paddingLeft, paddingRight: cs.paddingRight, borders: px(cs.borderLeftWidth) + px(cs.borderRightWidth), textBoxWidth: +textBoxWidth.toFixed(2), value: e.value };
    });
    writeEvidence(`d-ux-05-amount-width-${screen.slice(1)}.json`, { screen, ...box, recordedAt: new Date().toISOString() });
    expect(box.textBoxWidth, 'room for at least two digits (>= 18px) inside the field').toBeGreaterThanOrEqual(18);
  });
}
