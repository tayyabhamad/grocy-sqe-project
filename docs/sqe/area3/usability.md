# Area 3a — Usability and accessibility evaluation (W1 Purchase, W2 Consume)

Owner: Member 3 (24I-3061). System under test: Grocy 4.7.1, instance `ux` on port 18083 (golden DB restored
before every test and every audit run). Requirement / rule IDs: see `docs/sqe/00-test-basis.md`.
Defects found here: `docs/sqe/defects/found-area3-ux.md` (D-UX-01 … D-UX-10). Viva notes:
`docs/sqe/viva/area3-usability-accessibility.md`.

All numbers below were produced by the runs whose raw output is stored under
`docs/sqe/evidence/area3/usability/` (nothing typed by hand).

| Item | Value |
|---|---|
| Browser | Chromium 159.0.8154.6 (Playwright 1.65.1 build), headless, 1366×900 (tests) / 1350×940 (audits, = Lighthouse desktop) |
| Lighthouse | 13.6.0, Node API, desktop config, categories accessibility + best-practices + seo |
| axe-core | 4.14.1 via `@axe-core/playwright` 4.14.1, tags `wcag2a wcag2aa wcag21a wcag21aa best-practice` |
| Test users | `manager` / `Manager#2026` (STOCK), `clerk` / `Clerk#2026` (STOCK_PURCHASE) |
| Code | `tests/team/usability/` (config, specs, `support/grocy.ts`, `run-audits.mjs`, `merge-findings.mjs`) |

## 1. Use case → key screen mapping

| Use case | Key screen | Role used | Audit slug |
|---|---|---|---|
| UC-01 (purchase / receive stock) | `/purchase` | manager | `purchase` |
| UC-02 (undo via stock journal) | `/stockjournal` | manager | `stockjournal` |
| UC-03 (consume) | `/consume` | manager | `consume` |
| UC-04 (consume, rejection of over-stock amount) | `/consume` | manager | `consume` |
| UC-05 (purchase variant) | `/purchase` | manager | `purchase` |
| UC-06 (clerk: view stock, consume denied) | `/stockoverview` | manager **and** clerk | `stockoverview`, `stockoverview-clerk` |

Five audits = the four distinct key screens + the clerk view of `/stockoverview`. For `/purchase` and
`/consume` axe additionally scans the **working state** (a product picked with the keyboard), because most of
the form only becomes meaningful then (`axe/<screen>--product-picked.json`).

## 2. Automated task tests (Playwright)

Run: `cd tests/team && npx playwright test -c usability/playwright.config.ts`
Evidence: `docs/sqe/evidence/area3/usability/playwright/` — `html-report/index.html`, `junit.xml`,
`results.json`, `run.log`, per-test JSON (`w1-*.json`, `w2-*.json`, `d-ux-*.json`) and screenshots in
`test-results/<test>/`.

Final run (`playwright/run.log`, `junit.xml`): **8 tests, 8 passed, 0 failures** — 4 normal passes and
4 *expected failures* (`test.fail()`), each of which asserts the expected behaviour and documents a defect.

| # | Test (file) | Kind | Result | What it proves |
|---|---|---|---|---|
| T1 | W1 purchase — keyboard only (`w1-purchase-keyboard.spec.ts`) | task test, keyboard | pass | Tab/Shift+Tab order, Space and Enter submit, toast, API stock 0→10→15 (FR-01, FR-11) |
| T2 | W2 consume — BR-01 rejected, then corrected (`w2-consume-reject-correct.spec.ts`) | task test, rejection→correction | pass | Over-stock amount blocked with corrective message, corrected value saved, API stock 5→2 (FR-05, FR-06, BR-01) |
| T3 | W2 consume — server-side BR-01 message | defect D-UX-01 | expected failure | Server rejection shown as "probably this item already exists" |
| T4 | Purchase — Tab from empty Product | defect D-UX-02 | expected failure | Focus bounces back to Product |
| T5 | Stock overview — greyed-out menu entries | defect D-UX-04 | expected failure | No-permission entries are focusable; Enter opens `/recipes` |
| T6 | /consume fix check — greyed-out entries | fix guard | pass | After the fix they are `aria-disabled` and out of the Tab order |
| T7 | /purchase amount visible when invalid | defect D-UX-05 | expected failure | Amount text box is 3.08 px wide |
| T8 | /consume amount visible when invalid | fix guard | pass | After the fix the text box is 27.08 px |

### 2.1 T1 — W1 purchase with the keyboard only (UC-01)

Precondition (API): *SQE Keyboard* stock = 0. Steps and assertions:

1. Log in as `manager`, open `/purchase` → `#product_id_text_input` has focus (required field 1).
2. Type `SQE Keyboard`, press **Enter** on the highlighted suggestion → focus moves to `#display_amount`
   (required field 2); defaults loaded (Location *Warehouse*, Due date `2999-12-31`). Type `10`.
3. **Tab** ×6 and **Shift+Tab** ×6; the focused element is recorded after every key press.
4. Tab to **OK** and press **Space** → toast `Added 10 Pieces of SQE Keyboard to stock`; API stock = 10.
5. Focus returns to Product; pick the product again, type `5`, press **Enter inside the amount field** → toast
   `Added 5 Pieces of SQE Keyboard to stock`.
6. API read-back: `GET /api/stock/products/1` → `stock_amount` = 15; `stock_log` has two active
   `purchase` bookings with amounts `[10, 5]`.

Expected vs observed focus order (`playwright/w1-keyboard-focus-order.json`):

| Step | Expected (visual order) | Observed Tab | Observed Shift+Tab (from OK) |
|---|---|---|---|
| start | Product `#product_id_text_input` (auto-focus) | Product | — |
| after Enter on product | Amount `#display_amount` | Amount | — |
| 1 | Due date `#best_before_date input` (required) | Due date | Note |
| 2 | Price `#price` | Price | Location |
| 3 | Store `#shopping_location_id_text_input` | Store | Store |
| 4 | Location `#location_id_text_input` | Location | Price |
| 5 | Note `#note` | Note | Due date |
| 6 | **OK** `#save-purchase-button` | OK | Amount |

The Quantity unit select is skipped because Grocy disables it when a product has only one unit (correct).
Order matches the visual order in both directions (WCAG 2.4.3 met for this path); the keyboard alone submits
the form with Space and with Enter (2.1.1 met for the main path). Findings: three controls are removed from the
Tab order with `tabindex="-1"` — `#datetimepicker-shortcut` ("Never overdue"), `#price-type-unit-price`,
`#price-type-total-price` (**D-UX-03**); and with an *empty* Product field, Tab cannot move forward at all
(**D-UX-02**, T4: five Tabs, focus was on `#product_id_text_input` after each).

### 2.2 T2 — W2 consume: rejection → correction (UC-03/UC-04, BR-01)

Precondition (API): *SQE Mouse* stock = 5. The product is picked with the keyboard; Grocy sets
`#display_amount[max]` to the stock (5) of the default location (Warehouse).

| Step | Input | Expected | Observed (`playwright/w2-rejection-correction.json`) |
|---|---|---|---|
| reject | amount **7** (> stock 5), click OK | not submitted, message says what to enter, stock unchanged | inline message `This must between 0.0001 and 5 and needs to be a valid number with max. 4 decimal places`; browser validation `Value must be less than or equal to 5.`; `validity.rangeOverflow = true`; **0** consume requests sent; API stock **5** |
| correct | amount **3**, click OK | saved, confirmation | message hidden; toast `Removed 3 Pieces of SQE Mouse from stock`; 1 consume request |
| read-back | API | stock 2, one consume booking −3 | `stock_amount` = 2, active consume bookings `[-3]` |

The assertion on the message is `between <min> and 5` — i.e. the message must name the upper limit, which is
the current stock, so the user knows what to correct to. It passes; the wording itself is defective
(**D-UX-06**: "must between", no mention that only 5 are in stock). When the same BR-01 violation is rejected
**by the server** (stock changed after the page loaded), the UI shows
`Error while saving, probably this item already exists` (T3, `w2-server-rejection-message.json`) — **D-UX-01**.

## 3. Automated audits (Lighthouse + axe-core)

One script produces every report:

```bash
cd tests/team
node usability/run-audits.mjs --label before   # or --label after / --label ci
#   --base http://host:port (or UX_BASE_URL)   --port 9333 (CDP)   --no-reset
node usability/merge-findings.mjs --compare ../../docs/sqe/evidence/area3/usability/before ../../docs/sqe/evidence/area3/usability/after consume
```

How login works for Lighthouse: the script starts Playwright's Chromium as a **persistent context** with
`--remote-debugging-port=9333`, logs in through the real login form, then calls the Lighthouse Node API with
`{ port: 9333, disableStorageReset: true }`. Lighthouse opens its tab in the same (default) browser context,
so the Grocy session cookie is reused; the script aborts if `finalDisplayedUrl` is `/login` (all five reports
show the requested screen). axe runs in the same logged-in page after network idle + 1.5 s settle time.

Output per run (`before/`, `after/`): `axe/<screen>.json` (full axe result incl. passes/incomplete),
`axe/<screen>--product-picked.json`, `lighthouse/<screen>.report.json` + `.report.html`, `summary.json`
(scores, counts), `merged-findings.json/.md`; plus `before-vs-after.json/.md`, `run-before.log`,
`run-after.log` one level up.

### 3.1 Results before the fix (`before/summary.json`)

| Screen (role) | LH Accessibility | LH Best practices | LH SEO | axe violated rules | axe violation nodes | axe "needs review" rules | product-picked state (axe rules / nodes) |
|---|---|---|---|---|---|---|---|
| /purchase (manager) | 64 | 100 | 50 | 10 | 51 | 1 | 9 / 63 |
| /consume (manager) | **54** | 100 | 50 | **11** | 44 | 1 | 10 / 58 |
| /stockjournal (manager) | 70 | 100 | 50 | 10 | 49 | 2 | — |
| /stockoverview (manager) | 70 | 100 | 50 | 10 | 55 | 2 | — |
| /stockoverview (clerk) | 70 | 100 | 50 | 10 | 60 | 2 | — |

SEO 50 everywhere is caused by `is-crawlable` (Grocy sends `<meta name="robots" content="noindex">`),
`meta-description` and `image-alt` (which Lighthouse counts in both accessibility and SEO).

### 3.2 Merged findings (both tools, de-duplicated)

Lighthouse's accessibility audits *are* axe-core rules (same rule id), so an issue reported by both tools is
counted **once**, keyed by rule id across all screens (`merge-findings.mjs`). Result:
**16 distinct issues — 9 found by both tools, 4 by axe only, 3 by Lighthouse only** (`before/merged-findings.json`).
Priority: P1 = WCAG level A failure on a control needed for W1/W2 (blocks a screen-reader or keyboard user);
P2 = AA failure or one that hinders every page; P3 = structure / best practice / accepted.

| # | Issue (rule) | Element (selector) | Screens | Nodes axe / LH | Tool(s) | WCAG | User impact | Priority | Proposed fix |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `label` — form field has no label | `#product_id_text_input`, `#best_before_date .datetimepicker-input`, `#shopping_location_id_text_input`, `#location_id_text_input`, `#recipe_id_text_input` | purchase, consume | 6 / 6 | both | 1.3.1, 4.1.2 (A) | Screen reader says "edit text" for Product, Due date, Store, Location, Recipe — the user does not know which W1/W2 field has focus | P1 | `<label for>` points at the hidden `<select>`; add `aria-labelledby`/`aria-label` to the combobox input generated by bootstrap-combobox, give the date input an id matching its label |
| 2 | `select-name` — select has no name | `#specific_stock_entry` (consume); `#product-filter`, `#transaction-type-filter`, `#location-filter`, `#user-filter`, `#daterange-filter` (journal); `#location-filter`, `#product-group-filter`, `#status-filter` (overview) | consume, journal, overview ×2 | 12 / 12 | both | 4.1.2 (A) | Announced only as "combo box" | P1 | `<label for>` or `aria-label` per select |
| 3 | `link-name` — link has no accessible name | `.navbar-brand` (logo), `#mainNav .dropdown-toggle` (View settings, Settings), `#productcard-product-edit-button`, `#productcard-product-shoppinglist-button`, `.change-table-columns-visibility-button`, `a[data-booking-id]` | all 5 | 27 / 27 | both | 2.4.4, 4.1.2 (A) | Keyboard/screen-reader users land on unnamed "link" stops | P1 | `aria-label` from the tooltip text ("Edit product", "Add to shopping list", "Settings"); `aria-hidden` on icons |
| 4 | `button-name` — button has no name | `#clear-filter-button`, row menu `td .dropdown > .btn-light` | journal, overview ×2 | 11 / 11 | both | 4.1.2 (A) | Icon buttons (clear filter, row actions incl. undo in journal) unnamed | P1 | `aria-label="Clear filter"`, `aria-label="More actions"` |
| 5 | `color-contrast` | `#save-purchase-button`, `#save-consume-button` (white on #28a745 = 3.13:1); `.not-allowed .nav-link-text` (#838587 on #e5e5e5 = 2.94:1) | all 5 | 39 / 39 | both | 1.4.3 (AA) | OK button and greyed menu text hard to read for low-vision users | P2 | OK button #1e7e34 (5.14:1); greyed (no-permission) entries: expose `aria-disabled` (inactive components are exempt) or darken text ≥ 4.5:1 |
| 6 | `image-alt` | `#mainNav .navbar-brand > img` | all 5 | 5 / 5 | both | 1.1.1 (A) | Logo/home link has no text alternative | P2 | `alt="Grocy"` in `layout/default.blade.php` |
| 7 | `landmark-one-main` | `html` (no `<main>`) | all 5 | 5 / 5 | both | 1.3.1, 2.4.1 (A) | Cannot jump past the ~20-entry sidebar to the form | P2 | `<main>` / `role="main"` around `#page-content` |
| 8 | `region` — content outside landmarks | page content (h2, labels, inputs, …) | all 5 | 134 / – | axe | 1.3.1, 2.4.1 | Same root cause as #7 | P3 | fixed with #7 |
| 9 | `list` — `<ul>` has `<div>` children | `#mainNav ul.navbar-sidenav` (`div.nav-item-divider`) | all 5 | 5 / 5 | both | 1.3.1 (A) | Menu item count announced wrongly | P3 | `<li role="separator">` or `aria-hidden` dividers |
| 10 | `page-has-heading-one` | `html` (title is `<h2 class="title">`) | all 5 | 5 / – | axe | 1.3.1, 2.4.6 | No level-1 heading to jump to | P3 | title as h1 / `aria-level="1"` |
| 11 | `heading-order` | product card `h5` "Price history" after `h3` | purchase, consume | 2 / 2 | both | 1.3.1 (A) | Heading outline skips a level | P3 | sequential levels (h3 → h4) |
| 12 | `empty-heading` | product card `h3` (`#productcard-product-name` empty before a product is picked) | purchase, consume | 2 / – | axe | 1.3.1 | Empty heading announced | P3 | hide until filled |
| 13 | `empty-table-header` | first `th` of `#stock-journal-table`, `#stock-overview-table` | journal, overview ×2 | 6 / – | axe | 1.3.1 | Unnamed column (holds only the options icon) | P3 | `<span class="sr-only">Actions</span>` |
| 14 | `td-has-header` | `#stock-journal-table`, `#stock-overview-table` (DataTables scroll body) | journal, overview ×2 | – / 3 | Lighthouse | 1.3.1 (A) | Cells read without column names | P3 | keep a real `<thead>` in the scroll-body table |
| 15 | `is-crawlable` | `<meta name="robots" content="noindex">` | all 5 | – / 10 | Lighthouse (SEO) | — | none (private app behind login) | P3 accepted | keep (intentional) |
| 16 | `meta-description` | `<head>` | all 5 | – / 5 | Lighthouse (SEO) | — | none for a private app | P3 accepted | optional generic description |

Why some issues are single-tool: `region`, `page-has-heading-one`, `empty-heading`, `empty-table-header` are axe
*best-practice* rules that Lighthouse does not run; `td-has-header` was reported by Lighthouse only (it loads the
page fresh and audits after DataTables re-renders the scroll body); SEO audits are Lighthouse-only. Best practices
scored 100 on every screen (no console errors, no deprecated APIs). axe "needs review" (`incomplete`) items are
`color-contrast` on elements over background images/overlaps; they are not counted as violations and need a
manual check.

Findings from the task tests (not detectable by the scanners) are D-UX-01…D-UX-06 in the defect file.

## 4. Screen fix — `/consume`

**Why `/consume`:** lowest Lighthouse accessibility score (54) and most violated axe rules (11 incl. 3 critical);
it is the W2 task screen, and every one of its issues could be fixed with additive markup, ARIA and CSS.

**Constraints respected:** only `views/consume.blade.php` was changed; no element id, name, visible text or DOM
structure changed (other teams' Playwright selectors keep working — T1/T2 and the e2e suite run against the same
code). Diff: `docs/sqe/evidence/area3/usability/screen-fix.diff` (4 attribute lines in the view's own markup,
plus a page-scoped `<script>` and `<style>`).

| Change | Where | Resolves |
|---|---|---|
| `role="main"` on the page's content row | view markup | landmark-one-main, region |
| `aria-level="1"` on the `<h2 class="title">` | view markup | page-has-heading-one |
| `aria-label` on `#specific_stock_entry` | view markup | select-name |
| `aria-label` on the mobile "more" toggle button | view markup | (button-name on phones) |
| `aria-label` "Product"/"Recipe" on the generated combobox inputs | page script | label |
| `alt="Grocy"` on the logo; `aria-label` from tooltip on icon-only nav/product-card links | page script | image-alt, link-name |
| `aria-hidden` on decorative sidebar dividers | page script | list |
| `aria-disabled="true"` + `tabindex="-1"` on menu entries the user has no permission for | page script | color-contrast (inactive components are exempt from 1.4.3), D-UX-04 |
| product-card headings `aria-level` 2/3, empty name heading `aria-hidden` until filled | page script | heading-order, empty-heading |
| OK button #1e7e34 (5.14:1), product-card text buttons #5a6268 (5.80:1) | page style | color-contrast |
| `padding-right: .75rem !important` on the validated amount input | page style | D-UX-05 (typed amount visible) |

The script is a screen-level patch for elements rendered by the shared layout and components (the brief allows
changing one screen only). The permanent fix belongs in `views/layout/default.blade.php`,
`views/components/productpicker.blade.php`/`productcard.blade.php` and `public/js/grocy.js`; it is the
"Proposed fix" column above.

### 4.1 Before vs after (`before-vs-after.md`, `run-before.log`, `run-after.log`)

| Screen | LH a11y | LH best practices | LH SEO | axe rules | axe nodes |
|---|---|---|---|---|---|
| **/consume (fixed)** | **54 → 100** | 100 → 100 | 50 → 58 | **11 → 0** | **44 → 0** |
| /consume, product picked (axe) | — | — | — | **10 → 0** | **58 → 0** |
| /purchase (control) | 64 → 64 | 100 → 100 | 50 → 50 | 10 → 10 | 51 → 51 |
| /purchase, product picked (control) | — | — | — | 9 → 9 | 63 → 63 |
| /stockjournal (control) | 70 → 70 | 100 → 100 | 50 → 50 | 10 → 10 | 49 → 49 |
| /stockoverview manager (control) | 70 → 70 | 100 → 100 | 50 → 50 | 10 → 10 | 55 → 55 |
| /stockoverview clerk (control) | 70 → 70 | 100 → 100 | 50 → 50 | 10 → 10 | 60 → 60 |

- **Resolved on /consume:** all 11 axe rules — color-contrast, empty-heading, heading-order, image-alt, label,
  landmark-one-main, link-name, list, page-has-heading-one, region, select-name — of which 8 were also failed
  Lighthouse audits (color-contrast, heading-order, image-alt, label, landmark-one-main, link-name, list,
  select-name). In merged-issue terms: issues #1, #2, #3, #5, #6, #7, #8, #9, #10, #11, #12 no longer occur on
  /consume (#4, #13, #14 never occurred there).
- **Remaining on /consume:** Lighthouse SEO `is-crawlable` and `meta-description` (accepted: private app, noindex
  on purpose) → SEO 58; 1 axe "needs review" rule (`color-contrast`, manual check). SEO rose 50 → 58 because
  `image-alt` is also an SEO audit.
- **Unchanged screens** have identical numbers before and after, which shows the fix is confined to /consume.
  The remaining issues on those screens (#1–#16 above) stay open with the proposed fixes.
- Regression: T1/T2 still pass after the fix; T6 and T8 pass only with the fix.

## 5. CI (GitHub Actions)

Paths are relative, the base URL comes from `UX_BASE_URL`, Python from `PYTHON` (default `python3` on Linux).

```yaml
  usability:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: shivammathur/setup-php@v2
        with: { php-version: '8.5', extensions: 'pdo_sqlite, sqlite3, gd, intl, mbstring, fileinfo, curl, openssl, zip' }
      - uses: actions/setup-python@v5
        with: { python-version: '3.12' }
      - uses: actions/setup-node@v4
        with: { node-version: '24' }
      - run: composer install --no-interaction
      - run: npx --yes yarn@1.22.22 install --frozen-lockfile
      - run: npm ci && npx playwright install --with-deps chromium
        working-directory: tests/team
      - run: python -I tests/team/scripts/grocyctl.py up ux 18083
      - run: npx playwright test -c usability/playwright.config.ts
        working-directory: tests/team
        env: { UX_BASE_URL: 'http://127.0.0.1:18083' }
      - run: node usability/run-audits.mjs --label ci
        working-directory: tests/team
        env: { UX_BASE_URL: 'http://127.0.0.1:18083' }
      - uses: actions/upload-artifact@v4
        if: always()
        with: { name: area3-usability, path: docs/sqe/evidence/area3/usability }
```

To make the audit a quality gate, add a step that reads `ci/summary.json` and fails if
`screens[slug=consume].lighthouse.accessibility < 100` or `axe.violatedRules > 0` (regression guard for the fixed
screen).

## 6. Limitations

- Automated tools find roughly a third of WCAG problems; no manual screen-reader test (NVDA/VoiceOver) and no
  user study were done. Keyboard behaviour was tested only for the W1 main path and the findings T4/T5.
- Scores are for desktop emulation, English locale, one data set (seed). The amount-field width issue (D-UX-05)
  depends on the viewport (seen at 1366 px).
- The /consume fix partly uses a page script; elements created later by other scripts (e.g. new tooltips) would
  not be patched — the permanent fix in shared code is listed for each issue.
