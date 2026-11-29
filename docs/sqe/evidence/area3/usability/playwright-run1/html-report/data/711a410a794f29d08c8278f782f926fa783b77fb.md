# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: keyboard-findings.spec.ts >> D-UX-05 /purchase: the typed amount stays visible when the amount is flagged invalid
- Location: usability\keyboard-findings.spec.ts:76:3

# Error details

```
Error: room for at least two digits (>= 18px) inside the field

expect(received).toBeGreaterThanOrEqual(expected)

Expected: >= 18
Received:    3.08
```

# Page snapshot

```yaml
- generic [active] [ref=f2e1]:
  - navigation [ref=f2e2]:
    - link [ref=f2e3] [cursor=pointer]:
      - /url: http://127.0.0.1:18083/
    - generic [ref=f2e5]:
      - list [ref=f2e6]:
        - listitem [ref=f2e7]:
          - link "Stock overview" [ref=f2e8] [cursor=pointer]:
            - /url: http://127.0.0.1:18083/stockoverview
        - listitem [ref=f2e10]:
          - link "Shopping list" [ref=f2e11] [cursor=pointer]:
            - /url: http://127.0.0.1:18083/shoppinglist
        - listitem:
          - link "Recipes":
            - /url: http://127.0.0.1:18083/recipes
        - listitem:
          - link "Meal plan":
            - /url: http://127.0.0.1:18083/mealplan
        - listitem [ref=f2e15]:
          - link "Chores overview" [ref=f2e16] [cursor=pointer]:
            - /url: http://127.0.0.1:18083/choresoverview
        - listitem [ref=f2e18]:
          - link "Tasks" [ref=f2e19] [cursor=pointer]:
            - /url: http://127.0.0.1:18083/tasks
        - listitem [ref=f2e21]:
          - link "Batteries overview" [ref=f2e22] [cursor=pointer]:
            - /url: http://127.0.0.1:18083/batteriesoverview
        - listitem:
          - link "Equipment":
            - /url: http://127.0.0.1:18083/equipment
        - listitem:
          - link "Calendar":
            - /url: http://127.0.0.1:18083/calendar
        - listitem [ref=f2e26]:
          - link "Purchase" [ref=f2e27] [cursor=pointer]:
            - /url: http://127.0.0.1:18083/purchase
        - listitem [ref=f2e29]:
          - link "Consume" [ref=f2e30] [cursor=pointer]:
            - /url: http://127.0.0.1:18083/consume
        - listitem [ref=f2e32]:
          - link "Transfer" [ref=f2e33] [cursor=pointer]:
            - /url: http://127.0.0.1:18083/transfer
        - listitem [ref=f2e35]:
          - link "Inventory" [ref=f2e36] [cursor=pointer]:
            - /url: http://127.0.0.1:18083/inventory
        - listitem:
          - link "Chore tracking":
            - /url: http://127.0.0.1:18083/choretracking
        - listitem:
          - link "Battery tracking":
            - /url: http://127.0.0.1:18083/batterytracking
        - listitem [ref=f2e39]:
          - link "Manage master data " [ref=f2e40] [cursor=pointer]:
            - /url: "#sub-nav-manage-master-data"
      - list [ref=f2e42]:
        - listitem [ref=f2e43]:
          - generic [ref=f2e44] [cursor=pointer]
      - list [ref=f2e46]:
        - listitem [ref=f2e47]:
          - link "manager " [ref=f2e48] [cursor=pointer]:
            - /url: "#"
        - listitem [ref=f2e50]:
          - link "" [ref=f2e51] [cursor=pointer]:
            - /url: "#"
        - listitem [ref=f2e53]:
          - link "" [ref=f2e54] [cursor=pointer]:
            - /url: "#"
  - generic [ref=f2e60]:
    - generic [ref=f2e61]:
      - generic [ref=f2e62]:
        - heading "Purchase" [level=2] [ref=f2e63]
        - button "Scan mode off" [ref=f2e65] [cursor=pointer]
      - separator [ref=f2e66]
      - generic [ref=f2e67]:
        - generic [ref=f2e68]:
          - generic [ref=f2e69]: Product
          - generic [ref=f2e73]:
            - textbox [ref=f2e74]: SQE Keyboard
            - generic [ref=f2e75] [cursor=pointer]
        - generic [ref=f2e82]:
          - generic [ref=f2e83]:
            - generic [ref=f2e84]: Amount
            - generic [ref=f2e85]:
              - spinbutton "Amount" [ref=f2e86]: "0"
              - generic [ref=f2e93]: This cannot be lower than 0.0001 and needs to be a valid number with max. 4 decimal places
          - generic [ref=f2e94]:
            - generic [ref=f2e95]: Quantity unit
            - combobox "Quantity unit" [disabled] [ref=f2e96]:
              - option "Piece" [selected]
        - generic [ref=f2e97]:
          - generic [ref=f2e98]:
            - text: Due date
            - generic:
              - time
          - generic [ref=f2e99]:
            - generic [ref=f2e100]:
              - textbox [ref=f2e101]: 2999-12-31
              - generic [ref=f2e102] [cursor=pointer]
            - generic [ref=f2e106]:
              - checkbox "Never overdue" [checked] [ref=f2e107]
              - generic [ref=f2e108]: Never overdue
        - generic [ref=f2e109]:
          - generic [ref=f2e110]: Price
          - spinbutton "Price" [ref=f2e112]
        - generic [ref=f2e119]:
          - radio "Piece price" [checked] [ref=f2e120]
          - generic [ref=f2e121]: Piece price
        - generic [ref=f2e122]:
          - radio "Total price" [ref=f2e123]
          - generic [ref=f2e124]: Total price
        - generic [ref=f2e125]:
          - generic [ref=f2e126]: Store
          - textbox [ref=f2e129]
        - generic [ref=f2e133]:
          - generic [ref=f2e134]: Location
          - textbox [ref=f2e137]: Warehouse
        - generic [ref=f2e141]:
          - generic [ref=f2e142]: Note
          - textbox "Note" [ref=f2e144]
        - button "OK" [ref=f2e145] [cursor=pointer]
    - generic [ref=f2e147]:
      - generic [ref=f2e148]:
        - generic [ref=f2e149]: Product overview
        - link [ref=f2e150] [cursor=pointer]:
          - /url: http://127.0.0.1:18083/product/1?returnto=%2Fpurchase
        - link [ref=f2e152] [cursor=pointer]:
          - /url: http://127.0.0.1:18083/shoppinglistitem/new?embedded&updateexistingproduct&list=1&product=1
        - link "Stock journal" [ref=f2e154] [cursor=pointer]:
          - /url: http://127.0.0.1:18083/stockjournal?embedded&product=1
        - link "Stock entries" [ref=f2e155] [cursor=pointer]:
          - /url: http://127.0.0.1:18083/stockentries?embedded&product=1
      - generic [ref=f2e156]:
        - heading "SQE Keyboard" [level=3] [ref=f2e157]
        - strong [ref=f2e158]: "Stock amount:"
        - generic [ref=f2e159]: 0 Pieces
        - text: Σ
        - strong [ref=f2e160]: "Stock value:"
        - text: $0.00
        - strong [ref=f2e161]: "Default location:"
        - text: Warehouse
        - strong [ref=f2e162]: "Last purchased:"
        - text: Never
        - time
        - strong [ref=f2e163]: "Last used:"
        - text: Never
        - time
        - strong [ref=f2e164]: "Last price:"
        - text: Unknown
        - strong [ref=f2e165]: "Average price:"
        - text: Unknown
        - strong [ref=f2e166]: "Average shelf life:"
        - text: Unknown
        - strong [ref=f2e167]: "Spoil rate:"
        - text: 0%
        - paragraph
        - heading "Price history" [level=5] [ref=f2e168]
        - text: No price history available
```

# Test source

```ts
  1  | /**
  2  |  * Area 3a — keyboard / visibility findings found while running the task tests, codified so the
  3  |  * evidence is reproducible. Tests marked test.fail() assert the EXPECTED behaviour and document a
  4  |  * known defect (reported as "expected to fail"); the others guard the /consume screen fix.
  5  |  */
  6  | import { expect, Page, test } from '@playwright/test';
  7  | import { focusedDescriptor, login, pickProductByKeyboard, resetDb, writeEvidence } from './support/grocy';
  8  | 
  9  | test.beforeEach(() => resetDb());
  10 | 
  11 | /** Tab up to `max` times; return the sequence and the first greyed-out (no permission) menu entry reached. */
  12 | async function tabUntilNotAllowed(page: Page, max = 60) {
  13 |   const seq: string[] = [];
  14 |   for (let i = 0; i < max; i++) {
  15 |     await page.keyboard.press('Tab');
  16 |     const d = await page.evaluate(() => {
  17 |       const e = document.activeElement as HTMLElement | null;
  18 |       return { text: (e?.innerText ?? '').trim(), href: e?.getAttribute('href') ?? null, notAllowed: !!e?.closest('.not-allowed') };
  19 |     });
  20 |     seq.push(d.text || (await focusedDescriptor(page)));
  21 |     if (d.notAllowed) return { seq, hit: { presses: i + 1, ...d } };
  22 |   }
  23 |   return { seq, hit: null as null | { presses: number; text: string; href: string | null } };
  24 | }
  25 | 
  26 | test('D-UX-02 purchase: Tab from the empty Product field moves on to the next field', async ({ page }) => {
  27 |   test.fail(true, 'D-UX-02: purchase.js sends focus back to Product while it is empty (forward Tab cannot leave the field)');
  28 |   await login(page, 'manager');
  29 |   await page.goto('/purchase');
  30 |   await expect(page.locator('#product_id_text_input')).toBeFocused();
  31 |   const seq: string[] = [];
  32 |   for (let i = 0; i < 5; i++) {
  33 |     await page.keyboard.press('Tab');
  34 |     await page.waitForTimeout(800); // longer than Grocy.FormFocusDelay (500 ms) used by the bounce-back timer
  35 |     seq.push(await focusedDescriptor(page));
  36 |   }
  37 |   writeEvidence('d-ux-02-purchase-empty-product-tab.json', { screen: '/purchase', pressedTab: 5, focusAfterEachTab: seq, recordedAt: new Date().toISOString() });
  38 |   expect(seq[0], 'first Tab moves to Amount and focus stays there').toBe('#display_amount');
  39 | });
  40 | 
  41 | test('D-UX-04 stock overview: menu entries without permission are not reachable/operable by keyboard', async ({ page }, testInfo) => {
  42 |   test.fail(true, 'D-UX-04: greyed-out menu entries are only styled (opacity, pointer-events) - still in Tab order and Enter opens them');
  43 |   await login(page, 'manager');
  44 |   await page.goto('/stockoverview');
  45 |   await page.locator('#stock-overview-table tbody tr').first().waitFor();
  46 |   const { seq, hit } = await tabUntilNotAllowed(page);
  47 |   let afterEnter: string | null = null;
  48 |   if (hit) {
  49 |     await page.keyboard.press('Enter');
  50 |     await page.waitForLoadState('networkidle');
  51 |     afterEnter = new URL(page.url()).pathname;
  52 |     await page.screenshot({ path: testInfo.outputPath('d-ux-04-after-enter.png') });
  53 |   }
  54 |   writeEvidence('d-ux-04-not-allowed-menu-keyboard.json', {
  55 |     screen: '/stockoverview', user: 'manager', firstNotAllowedReached: hit, tabSequence: seq, urlAfterEnter: afterEnter, recordedAt: new Date().toISOString(),
  56 |   });
  57 |   expect(hit, 'no greyed-out entry receives keyboard focus').toBeNull();
  58 | });
  59 | 
  60 | test('Fix check /consume: greyed-out menu entries are out of the Tab order and marked aria-disabled', async ({ page }) => {
  61 |   await login(page, 'manager');
  62 |   await page.goto('/consume');
  63 |   await expect(page.locator('#product_id_text_input')).toBeFocused();
  64 |   const { seq, hit } = await tabUntilNotAllowed(page, 45);
  65 |   writeEvidence('fix-consume-not-allowed-menu-keyboard.json', { screen: '/consume', firstNotAllowedReached: hit, tabSequence: seq, recordedAt: new Date().toISOString() });
  66 |   expect(hit).toBeNull();
  67 |   const notAllowedLinks = page.locator('#mainNav .not-allowed > a');
  68 |   expect(await notAllowedLinks.count()).toBeGreaterThan(0);
  69 |   for (const a of await notAllowedLinks.all()) {
  70 |     await expect(a).toHaveAttribute('aria-disabled', 'true');
  71 |     await expect(a).toHaveAttribute('tabindex', '-1');
  72 |   }
  73 | });
  74 | 
  75 | for (const screen of ['/purchase', '/consume'] as const) {
  76 |   test(`D-UX-05 ${screen}: the typed amount stays visible when the amount is flagged invalid`, async ({ page }) => {
  77 |     if (screen === '/purchase') test.fail(true, 'D-UX-05: 36px validation padding leaves a 3px text box on /purchase (not fixed)');
  78 |     await login(page, 'manager');
  79 |     await page.goto(screen);
  80 |     await pickProductByKeyboard(page, screen === '/consume' ? 'SQE Mouse' : 'SQE Keyboard');
  81 |     await page.locator('#display_amount').fill(screen === '/consume' ? '7' : '0');
  82 |     await page.locator(screen === '/consume' ? '#save-consume-button' : '#save-purchase-button').click();
  83 |     await expect(page.locator('#group-display_amount .invalid-feedback')).toBeVisible();
  84 |     const box = await page.locator('#display_amount').evaluate((e: HTMLInputElement) => {
  85 |       const cs = getComputedStyle(e);
  86 |       const outer = e.getBoundingClientRect().width;
  87 |       const px = (v: string) => parseFloat(v) || 0;
  88 |       const textBoxWidth = outer - px(cs.borderLeftWidth) - px(cs.borderRightWidth) - px(cs.paddingLeft) - px(cs.paddingRight);
  89 |       return { outerWidth: +outer.toFixed(2), paddingLeft: cs.paddingLeft, paddingRight: cs.paddingRight, borders: px(cs.borderLeftWidth) + px(cs.borderRightWidth), textBoxWidth: +textBoxWidth.toFixed(2), value: e.value };
  90 |     });
  91 |     writeEvidence(`d-ux-05-amount-width-${screen.slice(1)}.json`, { screen, ...box, recordedAt: new Date().toISOString() });
> 92 |     expect(box.textBoxWidth, 'room for at least two digits (>= 18px) inside the field').toBeGreaterThanOrEqual(18);
     |                                                                                         ^ Error: room for at least two digits (>= 18px) inside the field
  93 |   });
  94 | }
  95 | 
```