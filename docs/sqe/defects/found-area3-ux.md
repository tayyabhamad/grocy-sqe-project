# Defects found in Area 3a — usability and accessibility (D-UX-nn)

Found by: Member 3 (24I-3061). Environment: Grocy 4.7.1, instance `ux` (http://127.0.0.1:18083, seeded golden
DB), Chromium 159 (Playwright 1.65.1), 1366×900, user `manager` unless stated. Evidence paths are relative to
`docs/sqe/evidence/area3/usability/`. Severity S1 (critical) … S4 (cosmetic); priority P1 (fix first) … P3.

Linked risks (proposed IDs for the project risk register — map to the register's own IDs if they differ):
**R-UX-1** users book a wrong amount because input / feedback is unclear; **R-UX-2** keyboard or screen-reader
users cannot complete W1/W2; **R-UX-3** users cannot understand/recover from a rejected booking.

| ID | Title | Severity | Priority | Status |
|---|---|---|---|---|
| D-UX-01 | Server-side BR-01 rejection shown as "probably this item already exists" | S3 | P2 | open |
| D-UX-02 | /purchase: Tab cannot leave the empty Product field | S3 | P2 | open |
| D-UX-03 | "Never overdue" and Unit/Total price controls unreachable by keyboard | S3 | P2 | open |
| D-UX-04 | Menu entries without permission are focusable and open with Enter | S3 | P2 | fixed on /consume only |
| D-UX-05 | Amount field shows a 3 px text box — typed amount not visible | S2 | P1 | fixed on /consume only |
| D-UX-06 | Inline amount error is ungrammatical and does not say why | S4 | P3 | open |
| D-UX-07 | Form fields / selects without accessible names | S2 | P1 | fixed on /consume only |
| D-UX-08 | Icon-only links/buttons and logo without accessible names | S2 | P1 | fixed on /consume only |
| D-UX-09 | Text contrast below 4.5:1 (OK button, product card, greyed menu) | S3 | P2 | fixed on /consume only |
| D-UX-10 | Missing page structure (main landmark, h1, heading order, list, table headers) | S3 | P3 | fixed on /consume only (tables open) |

---

## D-UX-01 — Server-side BR-01 rejection shown as "probably this item already exists"
- **Severity / priority / category:** S3 / P2 / usability — error message (Nielsen: help users recognise, diagnose and recover from errors)
- **Steps:** 1. Log in as manager, open `/consume`, pick *SQE Mouse* (stock 5; the form allows up to 5).
  2. Meanwhile another user consumes 3 (test: `POST /api/stock/products/2/consume {amount: 3}`) → real stock 2.
  3. Enter 4, click OK.
- **Expected:** a message that the amount is larger than the available stock (2) and the stock unchanged (FR-06).
- **Actual:** stock unchanged (2) — correct — but the toast reads
  `Error while saving, probably this item already exists Click to show technical details`; the real reason is only
  visible after clicking it.
- **Evidence:** `playwright/w2-server-rejection-message.json`,
  `playwright/test-results/w2-consume-reject-correct--dc3a1-…/w2-server-rejection-toast.png`; test T3 (`test.fail`).
- **Linked:** FR-06, BR-01; R-UX-3.
- **Root cause:** `public/viewjs/consume.js` error callback of the consume POST calls
  `Grocy.FrontendHelpers.ShowGenericError('Error while saving, probably this item already exists', xhr.response)`
  for every error; the server's `error_message` ("Amount to be consumed cannot be > current unopened stock
  amount …") is only shown in the details dialog.
- **Fix:** show `xhr.response.error_message` (translated) as the toast text and keep the generic text as fallback;
  optionally re-read the stock and update `max`.

## D-UX-02 — /purchase: Tab cannot leave the empty Product field
- **Severity / priority / category:** S3 / P2 / keyboard accessibility (WCAG 2.1.1 Keyboard, 2.4.3 Focus Order)
- **Steps:** open `/purchase` (focus is in Product, empty); press Tab five times, waiting > 500 ms after each.
- **Expected:** focus moves to Amount and on through the form (or an explanation that a product is required).
- **Actual:** after every Tab focus is back on `#product_id_text_input`; only Shift+Tab escapes (backwards to the
  menu). No message tells the user why.
- **Evidence:** `playwright/d-ux-02-purchase-empty-product-tab.json` (`focusAfterEachTab` = 5 × `#product_id_text_input`); test T4.
- **Linked:** FR-01; R-UX-2.
- **Root cause:** `public/viewjs/purchase.js` (`$('#display_amount').on('focus', …)`, near the end of the file)
  re-focuses the product input after `Grocy.FormFocusDelay` (500 ms) whenever no product is selected.
- **Fix:** do not steal focus; instead mark Product invalid and show its message ("You have to select a product").

## D-UX-03 — "Never overdue" and Unit/Total price controls unreachable by keyboard
- **Severity / priority / category:** S3 / P2 / keyboard accessibility (WCAG 2.1.1)
- **Steps:** on `/purchase` pick a product, Tab through the form.
- **Expected:** every interactive control can be reached (Due date "Never overdue" checkbox, price type radios).
- **Actual:** `#datetimepicker-shortcut`, `#price-type-unit-price`, `#price-type-total-price` have `tabindex="-1"`
  and are never focused; a keyboard-only user cannot switch to *Total price* or tick *Never overdue*.
- **Evidence:** `playwright/w1-keyboard-focus-order.json` → `controlsRemovedFromTabOrder`; annotation on T1.
- **Linked:** FR-01, FR-02 (due date), BR-02; R-UX-2.
- **Root cause:** hard-coded `tabindex="-1"` in `views/purchase.blade.php` (radios) and
  `views/components/datetimepicker.blade.php` (shortcut checkbox) — chosen to speed up the barcode-scanner flow.
- **Fix:** remove `tabindex="-1"` (radio group gets one Tab stop, arrows switch), or provide an access key.

## D-UX-04 — Menu entries without permission are focusable and open with Enter
- **Severity / priority / category:** S3 / P2 / accessibility + access-control feedback (WCAG 4.1.2, 2.1.1)
- **Steps:** as manager (no RECIPES permission) open `/stockoverview`, press Tab.
- **Expected:** greyed-out entries are announced as disabled and are not operable.
- **Actual:** the 4th Tab focuses *Recipes* (greyed, `.not-allowed`); Enter navigates to `/recipes`, which renders.
  Only mouse clicks are blocked (`pointer-events: none`).
- **Evidence:** `playwright/d-ux-04-not-allowed-menu-keyboard.json` (`presses: 4`, `urlAfterEnter: "/recipes"`),
  `playwright/test-results/keyboard-findings-D-UX-04--…/d-ux-04-after-enter.png`; test T5. After the fix on
  `/consume`: `playwright/fix-consume-not-allowed-menu-keyboard.json` (no entry reached in 45 Tabs), test T6.
- **Linked:** FR-10 (permissions); R-UX-2. Note for the security area: the `/recipes` page view itself is not
  permission-guarded for this user (only observed, not analysed further here).
- **Root cause:** `public/js/grocy.js` adds only CSS classes `disabled not-allowed` (opacity .5, pointer-events
  none) to `.permission-*` elements; no `aria-disabled`, no `tabindex="-1"`, no server-side page guard.
- **Fix:** add `aria-disabled="true"` and `tabindex="-1"` in the same loop (done screen-scoped on `/consume`);
  guard the page routes with the permission check.

## D-UX-05 — Amount field shows a 3 px text box — typed amount not visible
- **Severity / priority / category:** S2 / P1 / usability — visibility of user input (WCAG 1.4.4/1.4.10 related)
- **Steps:** at 1366×900 open `/purchase` or `/consume`, pick a product, type an amount (e.g. 7) and submit.
- **Expected:** the typed value is readable in the field, especially while the error asks to correct it.
- **Actual:** the input is 53.08 px wide; Bootstrap's validation style adds `padding-right: calc(1.5em + .75rem)`
  (36 px) for an icon Grocy does not show → text box **3.08 px**; the value is effectively invisible (screenshot
  shows only a sliver of "7").
- **Evidence:** `playwright/d-ux-05-amount-width-purchase.json` (3.08 px, open), `…-consume.json` (27.08 px after
  fix), `playwright/test-results/w2-consume-reject-correct--b3384-…/w2-rejected-7.png`; tests T7/T8.
- **Linked:** FR-01, FR-05, BR-01; R-UX-1.
- **Root cause:** narrow `col-sm-5` column holding input + two arrow buttons, plus
  `.was-validated .form-control:valid/:invalid { padding-right: … !important }` from Bootstrap; Grocy hides the
  icon but keeps the padding; `ValidateForm` adds `was-validated` on page load.
- **Fix:** override the padding for `.numberpicker` (done for `#display_amount` on `/consume`) and/or give the
  amount column more width.

## D-UX-06 — Inline amount error is ungrammatical and does not say why
- **Severity / priority / category:** S4 / P3 / usability — error message wording
- **Steps:** `/consume`, *SQE Mouse* (stock 5), amount 7, OK.
- **Expected:** e.g. "Only 5 Pieces in stock at Warehouse — enter 0.0001 to 5".
- **Actual:** `This must between 0.0001 and 5 and needs to be a valid number with max. 4 decimal places` (missing
  "be"; does not mention stock; lower limit 0.0001 is technical).
- **Evidence:** `playwright/w2-rejection-correction.json` (`inlineMessage`); test T2.
- **Linked:** BR-01, FR-06; R-UX-3.
- **Root cause:** generic string in `public/viewjs/components/numberpicker.js` (MutationObserver on min/max).
- **Fix:** correct the string ("must be between") and pass a context text for stock-limited fields.

## D-UX-07 — Form fields / selects without accessible names
- **Severity / priority / category:** S2 / P1 / accessibility (WCAG 1.3.1, 4.1.2, 3.3.2) — axe `label`, `select-name`; Lighthouse same audits
- **Steps:** run `node usability/run-audits.mjs --label before`; or open `/purchase` with a screen reader.
- **Expected:** every input/select has a programmatic label.
- **Actual:** 6 unlabeled inputs (`#product_id_text_input` on purchase+consume, due date input, Store, Location,
  `#recipe_id_text_input`) and 12 unnamed selects (`#specific_stock_entry`, journal/overview filters).
- **Evidence:** `before/axe/*.json`, `before/lighthouse/*.report.html`, `before/merged-findings.json` (#1, #2).
- **Linked:** FR-01, FR-05, FR-11; R-UX-2.
- **Root cause:** `<label for="product_id">` targets the hidden `<select>`; bootstrap-combobox creates the visible
  `…_text_input` and copies only `title/class/required/tabindex`; the date input has no id; filter selects have
  only a visual icon.
- **Fix:** `aria-labelledby`/`aria-label` on the generated inputs (done on `/consume`), id on the date input,
  `aria-label` on filter selects. Result on `/consume`: label and select-name 0 nodes after fix.

## D-UX-08 — Icon-only links/buttons and logo without accessible names
- **Severity / priority / category:** S2 / P1 / accessibility (WCAG 1.1.1, 2.4.4, 4.1.2) — `link-name` (27 nodes), `button-name` (11), `image-alt` (5)
- **Steps / evidence:** as D-UX-07; merged issues #3, #4, #6.
- **Expected:** every link/button/image has a text alternative.
- **Actual:** logo `<img>` without `alt`; nav dropdown toggles (sliders, wrench), product-card edit / shopping-list
  buttons, table-options and row menu buttons have only icons; Bootstrap tooltips move `title` to
  `data-original-title`, leaving no name.
- **Linked:** FR-09 (undo via journal row menu), FR-11; R-UX-2.
- **Root cause:** `views/layout/default.blade.php`, `views/components/productcard.blade.php`, DataTables helper.
- **Fix:** `alt="Grocy"`, `aria-label` = tooltip text (done on `/consume`), `aria-hidden` on `<i>` icons.

## D-UX-09 — Text contrast below 4.5:1
- **Severity / priority / category:** S3 / P2 / accessibility (WCAG 1.4.3) — `color-contrast` 39 nodes
- **Actual:** OK buttons white on #28a745 = 3.13:1; product-card "Stock journal"/"Stock entries" #6c757d on
  #f7f7f7 = 4.38:1 (product-picked state); greyed menu #838587 on #e5e5e5 = 2.94:1.
- **Evidence:** `before/axe/consume.json`, `before/axe/consume--product-picked.json`, merged issue #5.
- **Linked:** FR-01, FR-05; R-UX-1.
- **Root cause:** Bootstrap 4 default `btn-success` / `btn-outline-secondary` colours; `.not-allowed { opacity: .5 }`.
- **Fix:** OK #1e7e34 (5.14:1), card buttons #5a6268 (5.80:1), greyed entries exposed as `aria-disabled`
  (inactive components are exempt from 1.4.3) — done on `/consume`; global theme change proposed.

## D-UX-10 — Missing page structure
- **Severity / priority / category:** S3 / P3 / accessibility (WCAG 1.3.1, 2.4.1, 2.4.6) — `landmark-one-main`, `region`, `page-has-heading-one`, `heading-order`, `empty-heading`, `list`, `empty-table-header`, `td-has-header`
- **Actual:** no `<main>`; page title is h2 and the first heading; product card jumps h3 → h5 and has an empty h3;
  sidebar `<ul>` contains `<div>` dividers; stock tables have an empty first header and cells without headers.
- **Evidence:** merged issues #7–#14 (`before/merged-findings.json`).
- **Linked:** FR-11; R-UX-2.
- **Root cause:** layout and component markup.
- **Fix:** `role="main"`, title level 1, sequential heading levels, `aria-hidden` dividers (all done on
  `/consume`); `sr-only` header text and DataTables header handling for the tables (open).
