# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: keyboard-findings.spec.ts >> D-UX-04 stock overview: menu entries without permission are not reachable/operable by keyboard
- Location: usability\keyboard-findings.spec.ts:41:1

# Error details

```
Error: no greyed-out entry receives keyboard focus

expect(received).toBeNull()

Received: {"href": "http://127.0.0.1:18083/recipes", "notAllowed": true, "presses": 4, "text": "Recipes"}
```

# Page snapshot

```yaml
- generic [active] [ref=f3e1]:
  - navigation [ref=f3e2]:
    - link [ref=f3e3] [cursor=pointer]:
      - /url: http://127.0.0.1:18083/
    - generic [ref=f3e5]:
      - list [ref=f3e6]:
        - listitem [ref=f3e7]:
          - link "Stock overview" [ref=f3e8] [cursor=pointer]:
            - /url: http://127.0.0.1:18083/stockoverview
        - listitem [ref=f3e10]:
          - link "Shopping list" [ref=f3e11] [cursor=pointer]:
            - /url: http://127.0.0.1:18083/shoppinglist
        - listitem:
          - link "Recipes":
            - /url: http://127.0.0.1:18083/recipes
        - listitem:
          - link "Meal plan":
            - /url: http://127.0.0.1:18083/mealplan
        - listitem [ref=f3e15]:
          - link "Chores overview" [ref=f3e16] [cursor=pointer]:
            - /url: http://127.0.0.1:18083/choresoverview
        - listitem [ref=f3e18]:
          - link "Tasks" [ref=f3e19] [cursor=pointer]:
            - /url: http://127.0.0.1:18083/tasks
        - listitem [ref=f3e21]:
          - link "Batteries overview" [ref=f3e22] [cursor=pointer]:
            - /url: http://127.0.0.1:18083/batteriesoverview
        - listitem:
          - link "Equipment":
            - /url: http://127.0.0.1:18083/equipment
        - listitem:
          - link "Calendar":
            - /url: http://127.0.0.1:18083/calendar
        - listitem [ref=f3e26]:
          - link "Purchase" [ref=f3e27] [cursor=pointer]:
            - /url: http://127.0.0.1:18083/purchase
        - listitem [ref=f3e29]:
          - link "Consume" [ref=f3e30] [cursor=pointer]:
            - /url: http://127.0.0.1:18083/consume
        - listitem [ref=f3e32]:
          - link "Transfer" [ref=f3e33] [cursor=pointer]:
            - /url: http://127.0.0.1:18083/transfer
        - listitem [ref=f3e35]:
          - link "Inventory" [ref=f3e36] [cursor=pointer]:
            - /url: http://127.0.0.1:18083/inventory
        - listitem:
          - link "Chore tracking":
            - /url: http://127.0.0.1:18083/choretracking
        - listitem:
          - link "Battery tracking":
            - /url: http://127.0.0.1:18083/batterytracking
        - listitem [ref=f3e39]:
          - link "Manage master data " [ref=f3e40] [cursor=pointer]:
            - /url: "#sub-nav-manage-master-data"
      - list [ref=f3e42]:
        - listitem [ref=f3e43]:
          - generic [ref=f3e44] [cursor=pointer]
      - list [ref=f3e46]:
        - listitem [ref=f3e47]:
          - link "manager " [ref=f3e48] [cursor=pointer]:
            - /url: "#"
        - listitem [ref=f3e50]:
          - link "" [ref=f3e51] [cursor=pointer]:
            - /url: "#"
        - listitem [ref=f3e53]:
          - link "" [ref=f3e54] [cursor=pointer]:
            - /url: "#"
  - generic [ref=f3e59]:
    - generic [ref=f3e61]:
      - generic [ref=f3e62]:
        - heading "Recipes" [level=2] [ref=f3e63]
        - link "Add" [ref=f3e65] [cursor=pointer]:
          - /url: http://127.0.0.1:18083/recipe/new
      - generic [ref=f3e66]:
        - textbox "Search" [ref=f3e72]
        - generic [ref=f3e74]:
          - generic [ref=f3e75]: Status
          - combobox [ref=f3e78]:
            - option "All" [selected]
            - option "Enough in stock"
            - option "Not enough in stock, but already on the shopping list"
            - option "Not enough in stock"
        - button [ref=f3e81] [cursor=pointer]
      - list [ref=f3e83]:
        - listitem [ref=f3e84]:
          - link "List" [ref=f3e85] [cursor=pointer]:
            - /url: "#list"
        - listitem [ref=f3e86]:
          - link "Gallery" [ref=f3e87] [cursor=pointer]:
            - /url: "#gallery"
      - generic [ref=f3e93]:
        - table [ref=f3e96]:
          - rowgroup [ref=f3e97]:
            - row [ref=f3e98]:
              - columnheader [ref=f3e99]:
                - link [ref=f3e100] [cursor=pointer]:
                  - /url: "#"
              - 'columnheader "Name: activate to sort column descending" [ref=f3e102] [cursor=pointer]': Name
              - 'columnheader "Due score : activate to sort column ascending" [ref=f3e103] [cursor=pointer]': Due score
              - 'columnheader "Requirements fulfilled: activate to sort column ascending" [ref=f3e105] [cursor=pointer]': Requirements fulfilled
        - table [ref=f3e107]:
          - rowgroup:
            - 'row "Name: activate to sort column descending Due score : activate to sort column ascending Requirements fulfilled: activate to sort column ascending"':
              - columnheader:
                - link [ref=f3e108] [cursor=pointer]:
                  - /url: "#"
              - 'columnheader "Name: activate to sort column descending"':
                - generic: Name
              - 'columnheader "Due score : activate to sort column ascending"':
                - generic:
                  - text: Due score
                  - generic [ref=f3e110] [cursor=pointer]
              - 'columnheader "Requirements fulfilled: activate to sort column ascending"':
                - generic: Requirements fulfilled
          - rowgroup [ref=f3e111]:
            - row [ref=f3e112]:
              - cell "No data available in table" [ref=f3e113]
    - text: Σ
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
> 57 |   expect(hit, 'no greyed-out entry receives keyboard focus').toBeNull();
     |                                                              ^ Error: no greyed-out entry receives keyboard focus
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
  92 |     expect(box.textBoxWidth, 'room for at least two digits (>= 18px) inside the field').toBeGreaterThanOrEqual(18);
  93 |   });
  94 | }
  95 | 
```