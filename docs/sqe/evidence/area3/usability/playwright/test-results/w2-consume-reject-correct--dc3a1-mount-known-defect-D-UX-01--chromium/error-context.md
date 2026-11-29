# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: w2-consume-reject-correct.spec.ts >> W2 consume - server-side BR-01 rejection explains the available amount (known defect D-UX-01)
- Location: usability\w2-consume-reject-correct.spec.ts:92:1

# Error details

```
Error: expect(received).toMatch(expected)

Expected pattern: /cannot be > current|stock amount|available/i
Received string:  "× Error while saving, probably this item already exists Click to show technical details"
```

# Page snapshot

```yaml
- generic [active] [ref=f2e1]:
  - navigation [ref=f2e2]:
    - link [ref=f2e3] [cursor=pointer]:
      - /url: http://127.0.0.1:18083/
      - img "Grocy" [ref=f2e4]
    - generic [ref=f2e5]:
      - list [ref=f2e6]:
        - listitem [ref=f2e7]:
          - link "Stock overview" [ref=f2e8] [cursor=pointer]:
            - /url: http://127.0.0.1:18083/stockoverview
        - listitem [ref=f2e10]:
          - link "Shopping list" [ref=f2e11] [cursor=pointer]:
            - /url: http://127.0.0.1:18083/shoppinglist
        - listitem:
          - link "Recipes" [disabled]:
            - /url: http://127.0.0.1:18083/recipes
        - listitem:
          - link "Meal plan" [disabled]:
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
          - link "Equipment" [disabled]:
            - /url: http://127.0.0.1:18083/equipment
        - listitem:
          - link "Calendar" [disabled]:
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
          - link "Chore tracking" [disabled]:
            - /url: http://127.0.0.1:18083/choretracking
        - listitem:
          - link "Battery tracking" [disabled]:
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
          - link "View settings" [ref=f2e51] [cursor=pointer]:
            - /url: "#"
            - text: 
        - listitem [ref=f2e53]:
          - link "Settings" [ref=f2e54] [cursor=pointer]:
            - /url: "#"
            - text: 
  - main [ref=f2e60]:
    - generic [ref=f2e61]:
      - generic [ref=f2e62]:
        - heading "Consume" [level=2] [ref=f2e63]
        - button "Scan mode off" [ref=f2e65] [cursor=pointer]
      - separator [ref=f2e66]
      - generic [ref=f2e67]:
        - generic [ref=f2e68]:
          - generic [ref=f2e69]: Product
          - generic [ref=f2e73]:
            - textbox "Product" [ref=f2e74]:
              - /placeholder: ""
              - text: SQE Mouse
            - generic [ref=f2e75] [cursor=pointer]
        - generic [ref=f2e82]:
          - generic [ref=f2e83]:
            - generic [ref=f2e84]: Amount
            - spinbutton "Amount" [ref=f2e86]: "4"
          - generic [ref=f2e93]:
            - generic [ref=f2e94]: Quantity unit
            - combobox "Quantity unit" [ref=f2e95]:
              - option "Piece" [selected]
        - generic [ref=f2e96]:
          - generic [ref=f2e97]: Location
          - combobox "Location" [ref=f2e98]:
            - option
            - option "Warehouse (Default location)" [selected]
        - generic [ref=f2e100]:
          - checkbox "Spoiled" [ref=f2e101]
          - generic [ref=f2e102]: Spoiled
        - generic [ref=f2e103]:
          - generic [ref=f2e104]:
            - checkbox "Use a specific stock item" [ref=f2e105]
            - generic [ref=f2e106]: Use a specific stock item
          - combobox "Use a specific stock item" [ref=f2e108]:
            - option [selected]
            - 'option "Amount: 5; Due on 2999-12-31; Bought on 2026-11-29; Not opened"'
        - generic [ref=f2e109]:
          - generic [ref=f2e110]: Recipe
          - generic [ref=f2e114]:
            - textbox "Recipe" [ref=f2e115]:
              - /placeholder: ""
            - generic [ref=f2e116] [cursor=pointer]
        - button "OK" [ref=f2e121] [cursor=pointer]
        - button "Mark as opened" [ref=f2e122] [cursor=pointer]
    - generic [ref=f2e124]:
      - generic [ref=f2e125]:
        - generic [ref=f2e126]: Product overview
        - link "Edit product" [ref=f2e127] [cursor=pointer]:
          - /url: http://127.0.0.1:18083/product/2?returnto=%2Fconsume
        - link "Add to shopping list" [ref=f2e129] [cursor=pointer]:
          - /url: http://127.0.0.1:18083/shoppinglistitem/new?embedded&updateexistingproduct&list=1&product=2
        - link "Stock journal" [ref=f2e131] [cursor=pointer]:
          - /url: http://127.0.0.1:18083/stockjournal?embedded&product=2
        - link "Stock entries" [ref=f2e132] [cursor=pointer]:
          - /url: http://127.0.0.1:18083/stockentries?embedded&product=2
      - generic [ref=f2e133]:
        - heading "SQE Mouse" [level=3] [ref=f2e134]
        - strong [ref=f2e135]: "Stock amount:"
        - generic [ref=f2e136]: 5 Pieces
        - text: Σ
        - strong [ref=f2e137]: "Stock value:"
        - text: $62.50
        - strong [ref=f2e138]: "Default location:"
        - text: Warehouse
        - strong [ref=f2e139]: "Last purchased:"
        - text: 2026-11-29
        - time [ref=f2e140]: Today
        - strong [ref=f2e141]: "Last used:"
        - text: Never
        - time
        - strong [ref=f2e142]: "Last price:"
        - text: $12.50 per Piece
        - strong [ref=f2e143]: "Average price:"
        - text: $12.50 per Piece
        - strong [ref=f2e144]: "Average shelf life:"
        - text: Unlimited
        - strong [ref=f2e145]: "Spoil rate:"
        - text: 0%
        - paragraph
        - heading "Price history" [level=5] [ref=f2e146]
  - generic [ref=f2e148]:
    - button "×" [ref=f2e149] [cursor=pointer]
    - generic [ref=f2e150]: Error while saving, probably this item already existsClick to show technical details
```

# Test source

```ts
  19  |   bookings,
  20  |   errorToast,
  21  |   login,
  22  |   pickProductByKeyboard,
  23  |   productIdByName,
  24  |   resetDb,
  25  |   stockAmount,
  26  |   successToast,
  27  |   writeEvidence,
  28  | } from './support/grocy';
  29  | 
  30  | test.beforeEach(() => resetDb());
  31  | 
  32  | test('W2 consume - BR-01 over-stock amount rejected with corrective message, then corrected and saved', async ({ page, request }, testInfo) => {
  33  |   const productId = await productIdByName(request, 'SQE Mouse');
  34  |   expect(await stockAmount(request, productId), 'precondition: SQE Mouse stock is 5').toBe(5);
  35  | 
  36  |   const consumePosts: string[] = [];
  37  |   page.on('request', (r) => {
  38  |     if (r.method() === 'POST' && r.url().includes(`/api/stock/products/${productId}/consume`)) consumePosts.push(r.url());
  39  |   });
  40  | 
  41  |   await login(page, 'manager');
  42  |   await page.goto('/consume');
  43  |   await pickProductByKeyboard(page, 'SQE Mouse');
  44  |   const amount = page.locator('#display_amount');
  45  |   // Stock entries at the default location are loaded -> Grocy sets the upper limit to the stock (5).
  46  |   await expect(amount).toHaveAttribute('max', /^5(\.0+)?$/);
  47  |   await expect(page.locator('#location_id')).toHaveValue('3'); // Warehouse
  48  | 
  49  |   // --- Step 1: invalid value (7 > stock 5) ---
  50  |   await amount.fill('7');
  51  |   await page.locator('#save-consume-button').click();
  52  |   const feedback = page.locator('#group-display_amount .invalid-feedback');
  53  |   await expect(feedback).toBeVisible();
  54  |   const message = (await feedback.innerText()).trim();
  55  |   const nativeMessage = await amount.evaluate((e: HTMLInputElement) => e.validationMessage);
  56  |   expect(await amount.evaluate((e: HTMLInputElement) => e.validity.rangeOverflow), 'browser flags amount > max').toBe(true);
  57  |   // The message must explain what to correct: the allowed range ending at the current stock (5).
  58  |   expect(message).toMatch(/between\s+[\d.,]+\s+and\s+5\b/);
  59  |   await page.screenshot({ path: testInfo.outputPath('w2-rejected-7.png') });
  60  |   await expect(successToast(page)).toHaveCount(0);
  61  |   expect(consumePosts, 'no consume request was sent for the invalid value').toHaveLength(0);
  62  |   expect(await stockAmount(request, productId), 'stock unchanged after rejection').toBe(5);
  63  | 
  64  |   // --- Step 2: corrected value (3 <= 5) ---
  65  |   await amount.fill('3');
  66  |   await expect(feedback).toBeHidden();
  67  |   await page.locator('#save-consume-button').click();
  68  |   await expect(successToast(page)).toContainText('Removed 3 Pieces of SQE Mouse from stock');
  69  |   await page.screenshot({ path: testInfo.outputPath('w2-corrected-3.png') });
  70  |   expect(consumePosts).toHaveLength(1);
  71  | 
  72  |   // --- Postcondition via API read-back ---
  73  |   await expect.poll(() => stockAmount(request, productId)).toBe(2);
  74  |   const consumes = (await bookings(request, productId)).filter((b) => b.transaction_type === 'consume' && Number(b.undone) === 0);
  75  |   expect(consumes.map((b) => Number(b.amount))).toEqual([-3]);
  76  | 
  77  |   writeEvidence('w2-rejection-correction.json', {
  78  |     test: testInfo.title,
  79  |     screen: '/consume',
  80  |     user: 'manager',
  81  |     rejectedValue: 7,
  82  |     stockAtRejection: 5,
  83  |     inlineMessage: message,
  84  |     browserValidationMessage: nativeMessage,
  85  |     consumeRequestsForRejectedValue: 0,
  86  |     correctedValue: 3,
  87  |     stockAfter: 2,
  88  |     recordedAt: new Date().toISOString(),
  89  |   });
  90  | });
  91  | 
  92  | test('W2 consume - server-side BR-01 rejection explains the available amount (known defect D-UX-01)', async ({ page, request }, testInfo) => {
  93  |   test.fail(true, 'D-UX-01: server rejection is shown as "Error while saving, probably this item already exists"');
  94  |   const productId = await productIdByName(request, 'SQE Mouse');
  95  |   await login(page, 'manager');
  96  |   await page.goto('/consume');
  97  |   await pickProductByKeyboard(page, 'SQE Mouse');
  98  |   await expect(page.locator('#display_amount')).toHaveAttribute('max', /^5(\.0+)?$/);
  99  | 
  100 |   // Another user consumes 3 after this page loaded: real stock is now 2, the form still allows 5.
  101 |   expect((await apiConsume(request, productId, 3)).ok()).toBeTruthy();
  102 |   await page.locator('#display_amount').fill('4');
  103 |   await page.locator('#save-consume-button').click();
  104 | 
  105 |   const toast = errorToast(page);
  106 |   await expect(toast).toBeVisible();
  107 |   const shown = (await toast.innerText()).replace(/\s+/g, ' ').trim();
  108 |   writeEvidence('w2-server-rejection-message.json', {
  109 |     test: testInfo.title,
  110 |     serverStockWhenSubmitted: 2,
  111 |     submittedAmount: 4,
  112 |     toastText: shown,
  113 |     stockAfter: await stockAmount(request, productId),
  114 |     recordedAt: new Date().toISOString(),
  115 |   });
  116 |   await page.screenshot({ path: testInfo.outputPath('w2-server-rejection-toast.png') });
  117 |   expect(await stockAmount(request, productId), 'stock unchanged by the rejected request').toBe(2);
  118 |   // Expected (usability): the visible message names the problem and the available amount.
> 119 |   expect(shown).toMatch(/cannot be > current|stock amount|available/i);
      |                 ^ Error: expect(received).toMatch(expected)
  120 | });
  121 | 
```