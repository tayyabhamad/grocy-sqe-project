# Consolidated defect log — Grocy 4.7.1 stock module (W1 Purchase / W2 Consume)

| Item | Value |
|---|---|
| Version | 1.1 — 2026-11-29: DEF-01 closed (PR #2); "Issue" column added (issue numbers are filled in by the coordinator); stale notes updated. Content of the defects unchanged |
| Sources | [found-area1.md](found-area1.md) (D-A1-01…05), [found-area2.md](found-area2.md) (D-A2-01…16), [found-e2e.md](found-e2e.md) (D-UC-01…08), [found-area3-ux.md](found-area3-ux.md) (D-UX-01…10), [found-area3-secperf.md](found-area3-secperf.md) (D-PERF-01, D-SEC-01…07), environment defect ENV-01 ([01-setup.md](../01-setup.md), [defect-management.md §6.2](../test-management/defect-management.md)) |
| Result | **48 source records → 36 unique defects** (DEF-01…DEF-36): 35 product defects + 1 environment defect (ENV-01 = DEF-06) |
| Rules applied | Severity, priority, category labels, triage rules and life-cycle from [defect-management.md](../test-management/defect-management.md); risks from [risk-register.md](../test-management/risk-register.md); exit criteria from [exit-criteria.md](../test-management/exit-criteria.md); counting rules from [gqm.md §3.1](../test-management/gqm.md) |
| Machine-readable copy | [defects.json](defects.json) (one object per DEF, issue body included) |
| Analyses | Root-cause analysis of DEF-01 and DEF-08: [rca.md](rca.md). Pareto analysis: [pareto.md](pareto.md). Traceability: [../test-management/traceability.md](../test-management/traceability.md) |
| Code line numbers | Refer to the baseline import `fe207d6` (= upstream `146f73a`). The committed product code on `main` (`5af2a62`) is unchanged since then; Area 3's `/consume` screen fix is an uncommitted change to `views/consume.blade.php`. The DEF-01 fix was developed on branch `fix/undo-dependent-bookings` (test commit `58fa7e7`, fix commit `186e453`) and merged into `main` through PR #2 as `4640da8` (16:08). In `main`, the lines after L1504 now differ from the baseline |

## 1. How the log was built

1. **One defect = one root cause** ([gqm.md §3.1](../test-management/gqm.md), triage rule 2). Source records with the
   same root cause (same code location and the same observable failure) were merged into one DEF. Records that
   look alike but have different root causes stay separate. Every merge is explained in §5.
2. **Severity** was re-checked against the definitions in [defect-management.md §1.1](../test-management/defect-management.md).
   When sources disagreed, or when a definition or its worked example names the case directly, the definition decides.
   Every change is listed in §5.3. For S1/S2, a second member must still confirm the triage (four-eyes rule, §3 of the process).
3. **Triage decision and priority**: the first matching row of the triage table in
   [defect-management.md §3](../test-management/defect-management.md), using the defect's primary (first-listed) risk
   and the rule's label column for the priority. Two gaps in the rule table were handled as follows and are marked in the
   affected rows: an **S3 on a High risk** with a local fix matches no row, so rule 6 was applied by analogy (P2, fix if
   time remains, otherwise defer); an **S4 on a W1/W2 screen or endpoint** matches no row (rule 7 covers only S4
   *outside* W1/W2), so it gets P3 (record only) and is deferred.
4. **Status**: `triaged` for all defects except DEF-01. DEF-01 was fixed in this project through PR #2 and is
   **closed (fixed, verified)**. It was verified by CI: red run 46255357440 after the test commit, green runs
   46255454680 and 46255454682 after the fix. The four-eyes confirmation by a member other than the fixer is pending
   (F1). A deferred defect stays open with status `triaged` (process §1.2).
5. **Order**: severity, then priority, then the score of the primary risk (descending). Remaining ties follow the order
   in which the source files are listed above.
6. **Area** (`area` field in defects.json): the area of the first source record in source-file order (the order of the Sources row above; the "Source IDs merged" column uses the same order). The evidence does not record
   which team saw a shared defect first, so the source-file order above is the documented proxy. ENV-01 goes to Area 1,
   the owner of CAPA-01 and of risk PR-14 (CI).
7. **Linked risk**: the register risk whose description or technique names the failing behaviour (primary first).
   Three API-format defects match no register risk; they show "— (none in register)" and a new risk is proposed in §6.

## 2. Consolidated defect log

| ID | Issue | Title | Sev | Prio | Category | WF | Linked FR/BR | Linked risk(s) | Source IDs merged | Found by | Triage | Status | Root cause | Proposed fix |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **DEF-01** | [#3](https://github.com/tayyabhamad/grocy-sqe-project/issues/3) | Undo of a purchase is accepted after part of its stock was consumed; stock and journal disagree (A-02) | S1 | P1 | data-integrity | both | FR-09, BR-04 (A-02) | PR-04 | D-A1-01, D-A2-08, D-UC-01 | Area 1 unit state-transition (UT-KD-01); Area 2 API state-transition + cross-workflow (API-ST-04, API-XW-03); E2E UC-02-EXC3 | fix-now | closed (fixed, verified) — PR #2 | `services/StockService.php:1505`: `(correlation_id IS NOT NULL OR correlation_id != :3)` with `:3` = NULL (purchase) reduces to `correlation_id IS NOT NULL`, so a later plain consume (correlation_id NULL) is never counted as dependent; `:1514-1515` then delete every stock row of the stock_id | When undoing a stock-creating booking (purchase, positive inventory correction), count every later active booking on the same stock_id as dependent, except bookings of its own correlation group (the custom mutator `DependentBookingFilterRemoval` models the same idea). In progress on branch `fix/undo-dependent-bookings` (test-first commit 506fd5d adds UT-BR04-25). Tests that must turn from expected-fail to pass: UT-KD-01 (replaced by UT-BR04-25), API-ST-04, API-XW-03, UC-02-EXC3 (rca.md RCA-01) |
| **DEF-02** | [#4](https://github.com/tayyabhamad/grocy-sqe-project/issues/4) | Undoing one purchase deletes stock that belongs to another identical purchase (after automatic stock-entry compaction) | S1 | P1 | data-integrity | W1 | FR-09, FR-11, BR-04 | PR-04 | D-SEC-03 | Area 3 security-control check SC-10 (found while building access-matrix cells AC-13/14) | fix-now | triaged | `services/StockService.php:1801-1802` (CompactStockEntries, called from AddProduct `:297`) re-points both bookings to one merged stock_id; UndoBooking checks only later bookings (`:1505`, `id > :2`) and `:1514-1515` delete the whole merged row | In UndoBooking for a purchase, subtract the booking's amount from the stock row(s) of that stock_id (delete only at 0) and refuse the undo if the remaining amount would become negative; or stop compacting rows that belong to different bookings |
| **DEF-03** | [#5](https://github.com/tayyabhamad/grocy-sqe-project/issues/5) | Consume from a specific stock entry is checked against the product total; less than requested is consumed and success is reported | S2 | P1 | data-integrity | W2 | FR-06, FR-08, BR-01 | PR-05 | D-A1-02, D-A2-16, D-UC-04 | Area 1 unit (UT-KD-02); Area 2 API rule rejection (API-RR-13); E2E UC-04-EXC2 | fix-now | triaged | `services/StockService.php:410-421` compare the amount with the product (or location) total, not with the filtered `$potentialStockEntries` (`:405-408`); the loop `:428-511` ends with amount > 0 and `:518` returns success. UI part: `public/viewjs/consume.js:724-752` (RefreshForm) resets `max` to the location sum on keyup | Compute the available amount from the filtered entries and throw if amount > 0 after the loop; in consume.js keep the `max` of the selected entry |
| **DEF-04** | [#6](https://github.com/tayyabhamad/grocy-sqe-project/issues/6) | Tare-weight consume with a gross weight above tare + stock still consumes stock | S2 | P1 | data-integrity | W2 | FR-04, BR-03 | PR-03 | D-A1-04, D-A2-07 | Area 1 unit decision table/EP (UT-KD-04); Area 2 API decision table (API-DT-BR03-C4) | fix-now | triaged | `services/StockService.php:398` `abs($amount - stock_amount - tare_weight)` turns a gross *increase* into a consumption; `:393` checks only the lower limit (< tare) | Reject when gross > stock + tare (symmetric to the purchase rule at `:137`), then drop the abs() |
| **DEF-05** | [#7](https://github.com/tayyabhamad/grocy-sqe-project/issues/7) | API error responses disclose stack trace, absolute server paths, call arguments and raw SQL errors (A-03) | S2 | P1 | information-disclosure | both | FR-03, FR-10 (A-03) | PR-07 | D-A2-02, D-UC-06, D-SEC-01 | Area 2 API negative tests (API-SEC-02/03/04/10); E2E UC-06-EXC3-D; Area 3 security controls SC-03 and access-matrix AC-10 | fix-now | triaged | `app.php:121` `addErrorMiddleware(true, false, false)` hard-codes displayErrorDetails; `controllers/ExceptionController.php:53-59` adds `error_details` (stack_trace, file, line); content-type and permission checks run outside the action try/catch (`controllers/Api/StockApiController.php:87-89`, `:259`); raw PDO messages are returned by GenericErrorResponse | `addErrorMiddleware(GROCY_MODE === 'dev', true, true)`; map PDO/Throwable messages to generic text; log details server-side only |
| **DEF-06** | [#8](https://github.com/tayyabhamad/grocy-sqe-project/issues/8) | PHP 8.5.13 for Windows bundles SQLite 3.54.1, which rejects Grocy migration 0210 and product inserts (ENV-01) | S2 | P1 | environment | both | all (platform) | PR-14, PJ-02 | ENV-01 | Environment set-up (`grocyctl.py up`) on Windows, all members; recorded in 01-setup.md and defect-management.md §6.2 | fix-now | triaged | `migrations/0210.sql` and product inserts fail on the SQLite 3.54.1 linked into PHP 8.5.13 for Windows ("VIEWs and/or subqueries nested too deep"); the set-up has no version gate before migrating (`docs/sqe/01-setup.md:10`) | Containment and corrective done: replace `php\libsqlite3.dll` by SQLite 3.53.4 and pin it in the prerequisites. Preventive (CAPA-01, proposed): `grocyctl.py up` prints `sqlite_version()` and stops on a known-bad version; every run report and CI log records the version |
| **DEF-07** | [#9](https://github.com/tayyabhamad/grocy-sqe-project/issues/9) | An identical purchase or consume request sent twice creates duplicate bookings (no idempotency, A-01) | S2 | P2 | data-integrity | both | FR-01, FR-05 (A-01) | PR-08 | D-A2-09 | Area 2 API repeated-request tests (API-DUP-01, API-DUP-02) | defer | triaged | `services/StockService.php:184-187` (purchase) and `:423-426` (consume) create a new `uniqid()` transaction for every call; the API accepts no idempotency key, so a retry is a new booking | Accept an `Idempotency-Key` header (stored key -> transaction id) or a client-supplied `transaction_id`, and return the original result on a repeat |
| **DEF-08** | [#10](https://github.com/tayyabhamad/grocy-sqe-project/issues/10) | Purchase/consume bookings are not atomic: a storage failure leaves an orphan journal booking and the client retry duplicates it | S2 | P2 | reliability | both | FR-01, FR-05, FR-09, BR-04 (A-01) | PR-09 | D-PERF-01 | Area 3 failure-and-recovery test with a fault-injecting SQLite trigger (pytest, `tests/team/performance/recovery/`) | defer | triaged | `services/StockService.php:263`->`:276` (purchase), `:467`->`:469` and `:503`->`:505` (consume) write `stock_log` and then `stock` as separate auto-committed statements; no `beginTransaction()` (only `:1702` MergeProducts and `:1793` CompactStockEntries use one) | Wrap every booking (all stock_log + stock writes of one transaction id) in one DB transaction with rollBack in catch; let CompactStockEntries join an open transaction (it opens its own at `:1793`); optional idempotency key (DEF-07). See rca.md RCA-02 |
| **DEF-09** | [#11](https://github.com/tayyabhamad/grocy-sqe-project/issues/11) | Amount field shrinks to a 3 px text box when validated, so the typed amount is not visible | S2 | P2 | usability | both | FR-01, FR-05, BR-01 | PR-10 | D-UX-05 | Area 3 usability Playwright tests T7/T8 (element geometry) | defer | triaged | `views/components/numberpicker.blade.php:46` (input beside two arrow buttons in a narrow column); `public/js/grocy.js:368` adds `was-validated`, and Bootstrap's `.was-validated .form-control` padding-right (36 px) for a hidden icon leaves 3.08 px of text box | Override padding-right for `.numberpicker` globally (done for `#display_amount` on /consume only) and/or widen the amount column |
| **DEF-10** | [#12](https://github.com/tayyabhamad/grocy-sqe-project/issues/12) | Form fields and selects on the W1/W2 screens have no accessible name | S2 | P2 | accessibility | both | FR-01, FR-05, FR-11 | PR-10 | D-UX-07 | Area 3 axe-core 4.14 and Lighthouse 13.6 audits (rules `label`, `select-name`) | defer | triaged | `views/components/productpicker.blade.php:34-35` `<label for="product_id">` targets the hidden `<select>`; bootstrap-combobox's visible `..._text_input` gets no label; the due-date input has no id; filter selects have only an icon | `aria-labelledby`/`aria-label` on the generated inputs (done on /consume), an id on the date input, `aria-label` on the filter selects |
| **DEF-11** | [#13](https://github.com/tayyabhamad/grocy-sqe-project/issues/13) | Icon-only links and buttons and the logo have no accessible name | S2 | P2 | accessibility | both | FR-09, FR-11 | PR-10 | D-UX-08 | Area 3 axe-core and Lighthouse audits (`link-name` 27, `button-name` 11, `image-alt` 5 nodes) | defer | triaged | `views/layout/default.blade.php:136-138` logo `<img>` without alt; icon-only nav toggles, product-card buttons (`views/components/productcard.blade.php`) and DataTables row-menu buttons; Bootstrap tooltips move `title` to `data-original-title` | `alt="Grocy"`, `aria-label` from the tooltip text (done on /consume), `aria-hidden` on `<i>` icons |
| **DEF-12** | [#14](https://github.com/tayyabhamad/grocy-sqe-project/issues/14) | Purchase stores stock at a non-existent location when a due date is sent, and for a non-existent store | S2 | P2 | validation | W1 | FR-01, FR-03 | PR-13, PR-02 | D-A1-03, D-A2-05 | Area 1 unit (UT-KD-03); Area 2 API (API-RR-07, API-EP-ADD-SLOC-I-NON-EXISTING-STORE) | defer | triaged | `services/StockService.php:146-151`: `LocationExists()` is checked only inside `if ($bestBeforeDate == null)`; `shopping_location_id` is never checked | Validate the location before the due-date block, and add a shopping-location existence check |
| **DEF-13** | [#15](https://github.com/tayyabhamad/grocy-sqe-project/issues/15) | Wrong JSON type or non-numeric path id raises an unhandled TypeError -> HTTP 500 | S2 | P2 | validation | both | FR-03, FR-06, BR-01 | PR-13, PR-07 | D-A2-01 | Area 2 generated EP cases (13 xfail) | defer | triaged | `controllers/Api/StockApiController.php:151` / `:318` pass raw body values to typed parameters (`services/StockService.php:112` `float $amount`, `:365` `bool $spoiled`); the TypeError is an `Error`, so `catch (\Exception)` (`StockApiController.php:156`) misses it | Validate types in the controller (`is_numeric`, `filter_var(..., FILTER_VALIDATE_INT)`) and catch `\Throwable` -> 400 |
| **DEF-14** | [#16](https://github.com/tayyabhamad/grocy-sqe-project/issues/16) | W1/W2 pages are served without a server-side permission check; a clerk gets a fully usable /consume form | S3 | P2 | authorisation | both | FR-10 | PR-06 | D-UC-05, D-SEC-02 | E2E UC-06-EXC1-D; Area 3 access matrix AC-12 (MISMATCH) | defer | triaged | `controllers/StockController.php:37` (Consume), `:62` (Journal) and `:317` (Purchase) render without `User::CheckPermission` (0 calls in the file); the menu is disabled only client-side (`public/js/grocy.js:868`) | Call `User::CheckPermission(...)` at the start of each page action, and show a clear "permission missing" message for 403 API responses (DEF-16) |
| **DEF-15** | [#17](https://github.com/tayyabhamad/grocy-sqe-project/issues/17) | Tare-weight purchase with gross = tare + stock: the page accepts it, the server rejects it (400) and no message is shown | S3 | P2 | usability | W1 | FR-04, BR-03 | PR-10, PR-03 | D-UC-02 | E2E UC-05-EXC2 | defer | triaged | `public/viewjs/purchase.js:242-246`: the error callback of `POST .../add` only calls `console.error`; the client `min` (tare + stock) is inclusive while the server requires gross > tare + stock (`services/StockService.php:137`) | Show `xhr.response.error_message` in the error callback; make the client limit exclusive |
| **DEF-16** | [#18](https://github.com/tayyabhamad/grocy-sqe-project/issues/18) | Every server-side consume rejection (BR-01 limit, missing permission) is shown as "Error while saving, probably this item already exists" | S3 | P2 | usability | W2 | FR-06, FR-10, BR-01 | PR-10 | D-UC-03, D-UX-01 | E2E UC-03-EXC3-D; Area 3 usability task test T3 (also seen in UC-06-EXC1-D and AC-11) | defer | triaged | `public/viewjs/consume.js:135` calls `ShowGenericError('Error while saving, probably this item already exists', xhr.response)` for every error; the server's `error_message` appears only in the details dialog | Show the (translated) `xhr.response.error_message` as the toast text, keep the generic text as fallback, re-read the stock and update `max` |
| **DEF-17** | [#19](https://github.com/tayyabhamad/grocy-sqe-project/issues/19) | /purchase: Tab cannot leave the empty Product field | S3 | P2 | accessibility | W1 | FR-01 | PR-10 | D-UX-02 | Area 3 usability keyboard test T4 | defer | triaged | `public/viewjs/purchase.js:553-560`: the focus handler of `#display_amount` re-focuses the product input after `Grocy.FormFocusDelay` whenever no product is selected | Do not steal focus; mark Product invalid and show "You have to select a product" |
| **DEF-18** | [#20](https://github.com/tayyabhamad/grocy-sqe-project/issues/20) | "Never overdue" and the Unit/Total price controls are unreachable by keyboard | S3 | P2 | accessibility | W1 | FR-01, FR-02, BR-02 | PR-10 | D-UX-03 | Area 3 usability keyboard task test T1 (focus-order record) | defer | triaged | Hard-coded `tabindex="-1"` in `views/purchase.blade.php:119` and `:129` (price-type radios) and `views/components/datetimepicker.blade.php:80` ("Never overdue" shortcut) | Remove `tabindex="-1"` (the radio group gets one Tab stop, arrows switch), or provide an access key |
| **DEF-19** | [#21](https://github.com/tayyabhamad/grocy-sqe-project/issues/21) | Menu entries the user has no permission for are focusable and open with Enter | S3 | P2 | accessibility | both | FR-10 | PR-10, PR-06 | D-UX-04 | Area 3 usability keyboard tests T5 (defect) and T6 (fix guard on /consume) | defer | triaged | `public/js/grocy.js:868` adds only the CSS classes `disabled not-allowed` (pointer-events none, `public/css/grocy.css:545`); no `aria-disabled`, no `tabindex="-1"`, and the target page has no server-side guard (DEF-14) | Add `aria-disabled="true"` and `tabindex="-1"` in the same loop (done screen-scoped on /consume); guard the page routes (DEF-14) |
| **DEF-20** | [#22](https://github.com/tayyabhamad/grocy-sqe-project/issues/22) | Text contrast below 4.5:1 (OK button, product-card buttons, greyed menu) | S3 | P2 | accessibility | both | FR-01, FR-05 | PR-10 | D-UX-09 | Area 3 axe-core and Lighthouse audits (`color-contrast`, 39 nodes) | defer | triaged | Bootstrap 4 default `btn-success` (#28a745, 3.13:1) and `btn-outline-secondary` (4.38:1); `.not-allowed` opacity in `public/css/grocy.css:545` (2.94:1) | OK #1e7e34 (5.14:1), card buttons #5a6268 (5.80:1), `aria-disabled` on no-permission entries (done on /consume); global theme change proposed |
| **DEF-21** | [#23](https://github.com/tayyabhamad/grocy-sqe-project/issues/23) | Invalid optional inputs are silently coerced or ignored (HTTP 200, stock changed) | S3 | P2 | validation | both | FR-01, FR-02, FR-05, FR-08 | PR-13 | D-A2-03 | Area 2 generated EP cases (32 xfail) | defer | triaged | `controllers/Api/StockApiController.php:104-148` keep a field only `if (array_key_exists && IsIsoDate/is_numeric)` and otherwise fall back to the default; `:294` uses `!empty(location_id)`; booleans (`:300-309`) are passed unchecked; PHP coercive typing turns `true` into 1.0 and "1.5" into 1 | When a key is present and invalid, reject with 400 naming the field |
| **DEF-22** | [#24](https://github.com/tayyabhamad/grocy-sqe-project/issues/24) | Range limits are not enforced (price < 0, due date > 2999-12-31, label type outside 0..2, store id < 1) | S3 | P2 | validation | W1 | FR-01 | PR-13 | D-A2-04 | Area 2 generated BVA/EP cases (9 xfail) | defer | triaged | `controllers/Api/StockApiController.php:104-148` only check `is_numeric`/`IsIsoDate`; `services/StockService.php:112-143` (AddProduct) has no range checks | Add the range checks (price >= 0, date <= 2999-12-31, label type 0..2, ids >= 1) and document them in the OpenAPI spec |
| **DEF-23** | [#25](https://github.com/tayyabhamad/grocy-sqe-project/issues/25) | Consume ignores `transaction_type` because the code reads the misspelled key `transactiontype` | S3 | P2 | validation | W2 | FR-05 | PR-13 | D-A2-06 | Area 2 generated EP cases (3 xfail); confirms code-review observation CR-02 | defer | triaged | `controllers/Api/StockApiController.php:282-284` test `transaction_type` but read `$requestBody['transactiontype']` | Read `transaction_type` and validate it against `consume\|inventory-correction` |
| **DEF-24** | [#26](https://github.com/tayyabhamad/grocy-sqe-project/issues/26) | `Content-Type: application/json; charset=utf-8` is rejected with 400 | S3 | P2 | api-design | both | FR-01, FR-05 | PR-13 | D-A2-10 | Area 2 generated content-type cases (2 xfail) | defer | triaged | `controllers/Api/BaseApiController.php:160` compares the whole header string with `'application/json'` | Compare only the media type (part before `;`, trimmed, case-insensitive) |
| **DEF-25** | [#27](https://github.com/tayyabhamad/grocy-sqe-project/issues/27) | `stock_label_type=2` with a fractional amount silently drops the fraction (2.5 -> 2) | S3 | P2 | data-integrity | W1 | FR-01 | PR-13 | D-A2-12 | Area 2 rule-rejection test API-RR-09 | defer | triaged | `services/StockService.php:189-193`: the label-per-unit loop `for ($i = 1; $i <= $amount; $i++)` creates floor(amount) entries of 1 | Reject non-integer amounts when `stock_label_type = 2` |
| **DEF-26** | [#28](https://github.com/tayyabhamad/grocy-sqe-project/issues/28) | Unknown API routes and undocumented methods answer HTTP 200 with an empty body | S3 | P2 | api-design | both | FR-01, FR-05 | — (none in register) | D-A2-11, D-SEC-07 | Area 2 undocumented-method cases (8 xfail) and API-SEC-08; Area 3 security control SC-04 | defer | triaged | `routes.php:274`: the CORS-preflight catch-all `$app->any('/api/{routes:.+}', ...)` answers every method on every unknown `/api` path | Register the catch-all for `OPTIONS` only, so other methods fall through to Slim's 404/405 |
| **DEF-27** | [#29](https://github.com/tayyabhamad/grocy-sqe-project/issues/29) | Consume of a parent product with sub-product substitution ignores the sub-product stock in the limit check | S3 | P3 | validation | W2 | FR-05, BR-01 | PR-01 | D-A1-05 | Area 1 unit (UT-KD-05) | defer | triaged | `services/StockService.php:412` / `:416` sum only `product_id = parent`, while the entries to consume come from `GetProductStockEntries(..., $allowSubproductSubstitution)` (`:403`) and include the sub products | Compute the limit from the same entry set as the loop (with QU conversion factors) |
| **DEF-28** | [#30](https://github.com/tayyabhamad/grocy-sqe-project/issues/30) | Missing page structure (main landmark, h1, heading order, list markup, table headers) | S3 | P3 | accessibility | both | FR-11 | PR-10 | D-UX-10 | Area 3 axe-core and Lighthouse audits (landmark, heading, list, table-header rules) | defer | triaged | `views/layout/default.blade.php` (no `<main>`, page title as h2, `<div>` dividers inside the sidebar `<ul>`), product-card heading levels, DataTables tables with an empty first header | `role="main"`, title level 1, sequential headings, `aria-hidden` dividers (done on /consume); `sr-only` header text and DataTables header handling (open) |
| **DEF-29** | [#31](https://github.com/tayyabhamad/grocy-sqe-project/issues/31) | No HTTP security headers (X-Content-Type-Options, X-Frame-Options/CSP, Referrer-Policy); `X-Powered-By` reveals the PHP version | S4 | P3 | information-disclosure | both | — (A-03) | PR-07 | D-SEC-04 | Area 3 security control SC-06; OWASP ZAP 2.17 passive scan of W1/W2 traffic | defer | triaged | No security-header middleware in `app.php`; PHP `expose_php` is on (`X-Powered-By: PHP/8.5.13`); `middleware/CorsMiddleware.php` always sends `Access-Control-Allow-Origin: *` | A small Slim middleware or reverse-proxy config that sets nosniff, frame-ancestors/X-Frame-Options, a CSP and Referrer-Policy; `expose_php = Off`; restrict CORS to configured origins |
| **DEF-30** | [#32](https://github.com/tayyabhamad/grocy-sqe-project/issues/32) | API keys are accepted in the URL query string and stored in plain text | S4 | P3 | information-disclosure | both | FR-10 | PR-06 | D-SEC-05 | Area 3 security control SC-09 and storage/source check (`storage_and_source_check.py`) | defer | triaged | `middleware/Auth/ApiKeyAuthMiddleware.php:33-37` accepts the key from the query parameter; `services/ApiKeyService.php:75` compares (and the table stores) keys in plain text | Config switch to disable query-string keys (default off); store `hash('sha256', key)` and compare hashes |
| **DEF-31** | [#33](https://github.com/tayyabhamad/grocy-sqe-project/issues/33) | Session hardening gaps: no Secure flag option, 180-day remember-me token, no login throttling, logout via GET | S4 | P3 | authorisation | both | — | PR-06 | D-SEC-06 | Area 3 security controls SC-01 (pass) / SC-02 (fail) and source review; ZAP anti-CSRF alert on /login | wont-fix | triaged | `middleware/Auth/BaseAuthMiddleware.php:76-87` set the session cookies without `secure`; `services/SessionService.php:12` remember-me = 180 days; `routes.php:44` `GET /logout`; no throttling in the login path (source review only) | Set `secure` when the request is HTTPS (or by config); shorter remember-me lifetime with rotation; rate-limit failed logins; make logout a POST |
| **DEF-32** | [#34](https://github.com/tayyabhamad/grocy-sqe-project/issues/34) | Typing an inactive product on the purchase page says "This product is not in stock" | S4 | P3 | usability | W1 | FR-03 | PR-10 | D-UC-07 | E2E UC-01-EXC2 (asserts the actual text, passes) | defer | triaged | `public/viewjs/components/productpicker.js:375` shows "This product is not in stock" whenever the typed product is not offered, also on /purchase where stock is irrelevant | Show a context-specific message (product inactive / not purchasable) |
| **DEF-33** | [#35](https://github.com/tayyabhamad/grocy-sqe-project/issues/35) | Inline amount validation text is ungrammatical ("This must between ...") and does not say that the limit is the stock | S4 | P3 | usability | both | FR-06, BR-01 | PR-10 | D-UC-08, D-UX-06 | E2E UC-03-EXC1 (screenshot); Area 3 usability task test T2 | defer | triaged | `public/viewjs/components/numberpicker.js:72` uses the string "This must between %1$s and %2$s ..." (also `localization/strings.pot:1871`) without stock context | Correct the string to "must be between" and pass a context text for stock-limited fields |
| **DEF-34** | [#36](https://github.com/tayyabhamad/grocy-sqe-project/issues/36) | Misleading error "No transaction was found by the given transaction id" for an unknown stock entry or an unchanged tare gross | S4 | P3 | api-design | W2 | FR-08, BR-03 | PR-13 | D-A2-14 | Area 2 rule-rejection tests API-RR-08, API-RR-10 (unit-level view: observation O-A1-02, UT-BR03-20) | defer | triaged | ConsumeProduct returns a fresh transaction id although no booking was written (`services/StockService.php:423-426`, the loop at `:428` finds nothing to consume); `controllers/Api/StockApiController.php:803-806` then throws "No transaction was found ..." | Validate the entry and the net amount before consuming, and throw a specific message |
| **DEF-35** | [#37](https://github.com/tayyabhamad/grocy-sqe-project/issues/37) | `GET /api/stock/products/{id}/entries` answers 200 [] for an unknown, inactive or <= 0 product id | S4 | P3 | api-design | both | FR-11 | PR-15 | D-A2-13 | Area 2 generated EP/BVA cases (4 xfail) | defer | triaged | `controllers/Api/StockApiController.php:649-657` (ProductStockEntries) has no ProductExists check | Check that the product exists first and answer 400 "Product does not exist or is inactive" |
| **DEF-36** | [#38](https://github.com/tayyabhamad/grocy-sqe-project/issues/38) | 401 responses have an empty `text/html` body instead of a JSON error | S4 | P3 | api-design | both | FR-10 | — (none in register) | D-A2-15 | Area 2 error-hygiene test API-SEC-06 | defer | triaged | `middleware/Auth/BaseAuthMiddleware.php:51` `return $response->withStatus(401);` | Write a JSON `error_message` body with `Content-Type: application/json` |

## 3. Counts

### 3.1 By severity, priority, triage decision and workflow

| Severity | Defects | % of 36 |
|---|---|---|
| S1 | 2 | 5.6 % |
| S2 | 11 | 30.6 % |
| S3 | 15 | 41.7 % |
| S4 | 8 | 22.2 % |
| **Total** | **36** | 100 % |

| Priority | Defects | % of 36 |
|---|---|---|
| P1 | 6 | 16.7 % |
| P2 | 20 | 55.6 % |
| P3 | 10 | 27.8 % |
| **Total** | **36** | 100 % |

| Triage decision | Defects | % of 36 |
|---|---|---|
| fix-now | 6 | 16.7 % |
| defer | 29 | 80.6 % |
| wont-fix | 1 | 2.8 % |
| not-a-defect | 0 | 0.0 % |
| **Total** | **36** | 100 % |

| Workflow | DEFs |
|---|---|
| W1 | 8 |
| W2 | 6 |
| both | 22 |
| **Total** | **36** |

**Status (v1.1):** 1 closed (DEF-01), 35 open (`triaged`), 0 reopened.

S1 + S2 = 13 of 36 (36 %). Without the environment defect: 35 product defects (2 S1, 10 S2, 15 S3, 8 S4). This is
the N_def of [gqm.md §3.1](../test-management/gqm.md), which excludes `cat:environment`.

### 3.2 By category and severity

| Category | S1 | S2 | S3 | S4 | Total |
|---|---|---|---|---|---|
| validation | 0 | 2 | 4 | 0 | 6 |
| authorisation | 0 | 0 | 1 | 1 | 2 |
| data-integrity | 2 | 3 | 1 | 0 | 6 |
| information-disclosure | 0 | 1 | 0 | 2 | 3 |
| api-design | 0 | 0 | 2 | 3 | 5 |
| usability | 0 | 1 | 2 | 2 | 5 |
| accessibility | 0 | 2 | 5 | 0 | 7 |
| performance | 0 | 0 | 0 | 0 | 0 |
| reliability | 0 | 1 | 0 | 0 | 1 |
| dependency | 0 | 0 | 0 | 0 | 0 |
| environment | 0 | 1 | 0 | 0 | 1 |
| **Total** | 2 | 11 | 15 | 8 | **36** |

The Pareto analysis of these counts (plain and severity-weighted) is in [pareto.md](pareto.md). `performance` and
`dependency` are empty. All four k6 runs met their targets ([../area3/performance.md](../area3/performance.md) §2.3),
and the only dependency advisory (DEP-01) was triaged as not a defect (§6).

### 3.3 By area (who found it)

| Area (technique) | Source records | Unique DEFs reported | Of which found only by this area | Owner of DEFs (`area` field) |
|---|---|---|---|---|
| Area 1 — white-box unit / mutation | 5 | 5 | 1 | 1-whitebox-ci |
| Area 2 — API / generated data | 16 | 16 | 10 | 2-api |
| E2E — use cases (all members) | 8 | 8 | 2 | e2e |
| Area 3a — usability / accessibility | 10 | 10 | 8 | 3-ux-sec-perf |
| Area 3b — security / performance / recovery | 8 | 8 | 5 | 3-ux-sec-perf |
| Environment set-up | 1 | 1 | 1 | 1-whitebox-ci |
| **Total** | **48** | 36 unique (9 found by 2-3 areas) | 27 | — |

"Source records" counts each sub-team record, including duplicates. "Unique DEFs reported" counts each DEF once per
area that reported it. Nine DEFs were found by two or three areas: DEF-01, -03, -04, -05, -12, -14, -16, -26 and -33.

Owner area as used in defects.json (`area` field; rule in §1 item 6):

| `area` (owner) | DEFs |
|---|---|
| 1-whitebox-ci | 6 |
| 2-api | 12 |
| e2e | 5 |
| 3-ux-sec-perf | 13 |
| **Total** | **36** |

## 4. What the log means for the exit criteria

* **Open S1 defects.** **DEF-02**. DEF-01 was closed through PR #2 (v1.1 note). Under [exit-criteria.md §5](../test-management/exit-criteria.md)
  *any* open S1 gives **No-go**, and a conditional go is never allowed with an open S1. Merging the DEF-01 pull
  request does not close DEF-02. By code reading, the DEF-01 change checks only *later* bookings, while DEF-02's
  victim booking is *earlier*. This is still a hypothesis: re-run SC-10 after the merge to confirm or refute it.
* **EC-1b** (no open S1/S2 with `rule:BR-01` or `rule:BR-04`). After the DEF-01 merge the open ones are DEF-02,
  DEF-03, DEF-08, DEF-09 and DEF-13. For DEF-08, DEF-09 and DEF-13 the BR link comes from the source records. EC-1b
  is therefore **not met**, even after DEF-01 is fixed.
* **P1 items without a fix in progress.** DEF-02, DEF-03, DEF-04 and DEF-05 were triaged fix-now by rule 4. Under the
  P1 definition they must be fixed before the final run or get an explicit, recorded deferral decision from the team.
  This log does not take that decision. DEF-06 (ENV-01) is contained by the documented workaround.
* **EC-6** (no internals in error bodies) fails while DEF-05 is open.
* **EC-5.** The access matrix has one mismatch, AC-12, which is DEF-14. EC-5 judges browser rows by *effect*
  ([exit-criteria.md §4](../test-management/exit-criteria.md)): the clerk's consume submit is refused and stock does
  not change (AC-11). By that definition AC-12 is not an unexpected allow of a state change. Note also that Area 3
  ran 20 matrix cells, not the 40 planned in EC-5.

## 5. Merge decisions

### 5.1 Merged records (same root cause)

| DEF | Merged source records | Why they are one defect | Differences between the records and how they were resolved |
|---|---|---|---|
| DEF-01 | D-A1-01, D-A2-08, D-UC-01 | Same sequence (purchase → partial consume of the same stock entry → undo the purchase), same observation (undo accepted, remaining stock deleted, stock 0 vs. active journal −4) and same cause: the dependency predicate of `UndoBooking` (L1505). It was seen at three levels: unit (service call), API (HTTP 204) and UI (stock journal) | All three rated it S2/P1. Raised to **S1**, because defect-management §1.1 uses this exact confirmed A-02 as its S1 example. D-A2-08 cites L1497, but the predicate is at L1505 (L1496 is the correlated-undo query). The log cites L1505 |
| DEF-03 | D-A1-02, D-A2-16, D-UC-04 | Same server cause: `ConsumeProduct` checks the amount against the product/location total instead of the selected entry (L410–421), and the FIFO loop ends with a remainder but still reports success | D-UC-04 adds a client-side cause (`consume.js` RefreshForm resets `max` to the location sum). It stays in this DEF as the second part of the fix: on its own it only lets a request reach a server that should reject it, so the observed failure needs the server cause. Priority P2 (Area 1) vs. P1 (the others) → **P1** (rule 4, High risk PR-05) |
| DEF-04 | D-A1-04, D-A2-07 | Same input class (tare-weight consume with gross > tare + stock) and the same line, `abs()` at L398 | Area 1 had S3/P2, Area 2 S2/P1 → **S2/P1**: BR-03 is violated and the stock amount is wrong (S2 definition); High risk PR-03 (rule 4) |
| DEF-05 | D-A2-02, D-UC-06, D-SEC-01 | Same cause: `app.php:121` hard-codes `displayErrorDetails = true` and `ExceptionController` copies trace, file and line into every API error. D-UC-06 itself asks the coordinator to merge it with the security finding | Severities S2/S3/S3 → **S2**, the example named in §1.1 ("stack traces and paths in error bodies, A-03"). Correction: D-SEC-01 cites SC-04 as a "404" case, but SC-04 observed HTTP 200 with an empty body (DEF-26). SC-04 is therefore listed only under DEF-26 |
| DEF-12 | D-A1-03, D-A2-05 | Same cause: `LocationExists()` sits inside `if ($bestBeforeDate == null)` (L146–151), so with a due date any location id is stored | D-A2-05 also reports that `shopping_location_id` is never checked. This is the same method, the same missing referential check and the same fix block, and Area 2 recorded both as one defect, so it was kept together. If the team splits it, a separate S3 validation issue results. S3 (Area 1) vs. S2 (Area 2) → **S2** (FR-03 violated, invalid value stored with a stock change) |
| DEF-14 | D-UC-05, D-SEC-02 | Same cause: `StockController` page actions (Consume L37, Journal L62, Purchase L317) render without `User::CheckPermission`, so the clerk gets a usable `/consume` form | D-UC-05's second symptom, the 403 shown as "probably this item already exists", comes from DEF-16's cause (`consume.js:135`). It is recorded there as a symptom and does not form a third DEF. S4 (Area 3) vs. S3 (E2E) → **S3**, because S4 is reserved for cosmetic issues |
| DEF-16 | D-UC-03, D-UX-01 | Same code line (`consume.js:135` `ShowGenericError(...)` for every error) and the same scenario (stale page, server-side BR-01 rejection) | Both S3/P2; no conflict |
| DEF-26 | D-A2-11, D-SEC-07 | Same cause: the CORS catch-all `$app->any('/api/{routes:.+}')` (`routes.php:274`) answers every method and unknown path with an empty 200 | S3/P3 (Area 2) vs. S4/P3 (Area 3) → **S3**, because a mistyped purchase looks successful (misleading, not cosmetic). Priority → **P2** by rule 6 (one-line local fix) |
| DEF-33 | D-UC-08, D-UX-06 | Same string in `numberpicker.js:72` ("This must between …") | D-UX-06 also notes that the text does not explain the stock limit. Same string, same fix; both S4/P3 |

### 5.2 Related records kept separate (different root cause)

| Pair | Why not merged |
|---|---|
| DEF-02 (D-SEC-03) vs. DEF-01 | Different mechanism. DEF-02 needs two identical purchases merged by `CompactStockEntries`, followed by an undo that deletes the shared row and so hits an *earlier* booking. DEF-01 is about a *later* consume that is not counted. The source itself says "related to, but different from, D-A1-01". The two fixes differ, too |
| DEF-08 (D-PERF-01) vs. DEF-07 (D-A2-09) | Both produce duplicate journal entries on a retry, but DEF-08's cause is the missing DB transaction (a partial write) and DEF-07's is the missing idempotency key. Fixing either one leaves the other open. Area 2's observation "CR-04, no DB transaction" and weakness W-06 are the same as DEF-08 and are not counted again |
| DEF-13 (D-A2-01) vs. DEF-05 | The HTTP 500 (an uncaught `TypeError`) is an input-validation defect. The stack trace and path *inside* that 500 body belong to DEF-05 |
| DEF-24 (D-A2-10) vs. DEF-05 | The charset rejection has its own cause (`BaseApiController.php:160`). Its stack trace is DEF-05 |
| DEF-15 (D-UC-02) vs. DEF-16 | Different file and callback: `purchase.js:242-246` only logs to the console (no message at all); `consume.js:135` shows the wrong message |
| DEF-19 (D-UX-04) vs. DEF-14 | D-UX-04 is caused on the client (`grocy.js:868` sets no `aria-disabled`/`tabindex`) and is an accessibility defect. The missing server-side page guard that it also mentions is DEF-14's cause |
| DEF-34 (D-A2-14) vs. O-A1-02 | O-A1-02 (a tare consume with unchanged gross posts 0 and returns a transaction id without a booking, UT-BR03-20) is the unit-level view of D-A2-14 case (b). Area 1 did not raise it as a defect, so it is cited only as supporting evidence |
| DEF-30 (D-SEC-05) vs. Area 2 W-04 | W-04 is the same query-string API-key observation. Area 2 classed it as a design weakness, not a contract violation. It is referenced in DEF-30 and not counted twice |

### 5.3 Severity / priority changes against the source records

| DEF | Source rating(s) | Log | Reason |
|---|---|---|---|
| DEF-01 | S2/P1 (×3) | **S1**/P1 | §1.1 S1 example "a confirmed A-02 (undo leaves stock 0 with active journal −4)" |
| DEF-02 | S2/P1 | **S1**/P1 | S1 definition: shared record silently corrupted (stock lost, journal and stock disagree). These are the source's own words |
| DEF-03 | S2/P2, S2/P1, S2/P1 | S2/**P1** | Rule 4 (S2, High risk PR-05, local fix) |
| DEF-04 | S3/P2, S2/P1 | **S2/P1** | S2 definition (BR-03 violated, wrong stock) and rule 4 |
| DEF-05 | S2/P1, S3/P2, S3/P2 | **S2/P1** | §1.1 S2 example (A-03) and rule 4 |
| DEF-06 | — (ENV-01 had no rating) | S2/P1 | W1/W2 blocked on a fresh Windows install, with a workaround (not S1). High risk PR-14 |
| DEF-07 | S3/P2 | **S2**/P2 | §1.1 S2 example "duplicate booking on retry (A-01)". Rule 5 → P2 |
| DEF-08 | S2/P1 | S2/**P2** | Rule 5 names "transaction wrapping across services for CR-04" as a design change → defer, P2. Because it sits on High risk PR-09, the team must accept the deferral explicitly |
| DEF-09, DEF-10, DEF-11 | S2/P1 | S2/**P2** | Rule 6 (Medium risk PR-10). The EC-4 screen fix already covers `/consume` |
| DEF-12 | S3/P2, S2/P1 | **S2/P2** | S2 definition (FR-03 violated). Rule 6, primary risk PR-13 Medium |
| DEF-13 | S2/P1 | S2/**P2** | Rule 6, primary risk PR-13 Medium. The PR-07 part is removed by fixing DEF-05 |
| DEF-14 | S3/P2 (E2E), S4/P3 (Area 3) | **S3/P2** | S4 is cosmetic only. Rule 6 by analogy (S3 on High risk PR-06) |
| DEF-26 | S3/P3, S4/P3 | **S3/P2** | Misleading rather than cosmetic. Rule 6 |

All other DEFs keep their source severity and priority.

## 6. Findings not logged as defects

| Ref | Finding | Decision and reason |
|---|---|---|
| DEP-01 | `moment` 2.30.1 has advisory GHSA-4p3w-j4w9-5jqw / CVE-2026-17495 (moderate). It affects server-side `moment.locale()`; Grocy uses moment only in the browser, and only as a getter ([../area3/security.md §5](../area3/security.md), `evidence/area3/security/audit/summary.md`) | **Not a defect** (Area 3's classification: no reachable impact). This is the EC-8 triage record: "recorded as not reachable with a reason". Upgrade to ≥ 2.31.0 recommended. This is why the `dependency` category is empty |
| O-A1-01 | Undo of a `self-production` booking is refused (UT-BR04-08) | Limitation. FR-09 names only purchase and consume |
| O-A1-02 | A tare consume with unchanged gross returns a transaction id without a booking (UT-BR03-20) | Supporting evidence of DEF-34 (§5.2) |
| O-A1-03 | `WebhookRunner` catches an un-imported `RequestException` (code reading only; label printing is out of scope) | Not executed, so not a confirmed defect. Noted as a side-effect risk inside a future transaction (rca.md RCA-02) |
| W-01, W-03, W-05 (Area 2) | 400 used for every error; no upper bound for amounts; the BR-02 freezer rule needs an explicit location | Design weaknesses that do not violate the documented contract ([../area2/endpoint-weaknesses.md](../area2/endpoint-weaknesses.md)). W-05 behaves as specified |
| CR-08 | The rejection text says "unopened stock" although opened stock counts | Code-reading observation from the risk register. No sub-team raised it as a defect, so it is not invented here |
| — | Performance: k6 R1–R4, attempt 3 on an idle machine (p95 13.2 / 13.3 / 59.1 / 320.0 ms, 0 unexpected failures in 16,663 steady-state requests; the earlier contended attempt 2 is kept as evidence only) | All targets met, so no performance defect. The `api_keys.last_used` write on every GET is recorded by Area 3 as an observation |
| New risk (proposal) | DEF-26 and DEF-36 (API response format and robustness) match no register risk | Propose "PR-16 API error contract / robustness" at the next register review |

## 7. Evidence per defect

| ID | Evidence (paths relative to the repository root) |
|---|---|
| DEF-01 | `docs/sqe/evidence/area1/defect-probe.txt`; `docs/sqe/evidence/area1/known-defect-tests.txt`; `docs/sqe/evidence/area2/defect-details/runxfail-handwritten.txt` (API-ST-04, API-XW-03); `docs/sqe/evidence/e2e/junit-e2e.xml` (UC-02-EXC3 `observed`); `docs/sqe/evidence/e2e/screenshots/UC-02-EXC3_D-UC-01_undo-after-consume.png` |
| DEF-02 | `docs/sqe/evidence/area3/security/controls/raw/SC-10.json`; `docs/sqe/evidence/area3/security/controls/results.md` |
| DEF-03 | `docs/sqe/evidence/area1/defect-probe.txt`; `docs/sqe/evidence/area1/known-defect-tests.txt`; `docs/sqe/evidence/area2/defect-details/runxfail-handwritten.txt` (API-RR-13); `docs/sqe/evidence/e2e/junit-e2e.xml` (UC-04-EXC2 `observed`); `docs/sqe/evidence/e2e/screenshots/UC-04-EXC2_D-UC-04_specific-entry-over-consume.png` |
| DEF-04 | `docs/sqe/evidence/area1/defect-probe.txt`; `docs/sqe/evidence/area1/known-defect-tests.txt`; `docs/sqe/evidence/area2/defect-details/runxfail-handwritten.txt` (API-DT-BR03-C4); `docs/sqe/evidence/area2/probe/probe-results.json` ("BR-03 consume flour gross=1300") |
| DEF-05 | `docs/sqe/evidence/area2/defect-details/runxfail-handwritten.txt` (API-SEC-02/03/04/10); `docs/sqe/evidence/area3/security/controls/raw/SC-03.json`; `docs/sqe/evidence/area3/security/access-matrix/raw/AC-10.json`; `docs/sqe/evidence/e2e/junit-e2e.xml` (UC-06-EXC3-D `observed`); `docs/sqe/evidence/area3/performance/recovery/w1_observed_run.json` (raw SQLSTATE in a 400) |
| DEF-06 | `docs/sqe/01-setup.md` (Prerequisites, SQLite row); `docs/sqe/test-management/defect-management.md` (§6.2 RCA, §8 CAPA-01); `docs/sqe/evidence/area1/defect-probe.txt` (header: SQLite 3.53.4 used for the runs) |
| DEF-07 | `docs/sqe/evidence/area2/defect-details/runxfail-handwritten.txt` (API-DUP-01, API-DUP-02); `docs/sqe/evidence/area2/probe/probe-results.json` ("duplicate purchase twice") |
| DEF-08 | `docs/sqe/evidence/area3/performance/recovery/pytest-output.txt` (3 passed, 2 xfailed); `docs/sqe/evidence/area3/performance/recovery/runxfail-detail.txt`; `docs/sqe/evidence/area3/performance/recovery/w1_observed_run.json`; `docs/sqe/evidence/area3/performance/recovery/w2_observed_run.json`; `docs/sqe/evidence/area3/performance/recovery/w1_observed_cleanup.json` |
| DEF-09 | `docs/sqe/evidence/area3/usability/playwright/d-ux-05-amount-width-purchase.json`; `docs/sqe/evidence/area3/usability/playwright/d-ux-05-amount-width-consume.json`; `docs/sqe/evidence/area3/usability/playwright/test-results/w2-consume-reject-correct--b3384-ge-then-corrected-and-saved-chromium/w2-rejected-7.png`; `docs/sqe/evidence/area3/usability/screen-fix.diff` |
| DEF-10 | `docs/sqe/evidence/area3/usability/before/merged-findings.json` (#1, #2); `docs/sqe/evidence/area3/usability/before/axe/purchase.json`; `docs/sqe/evidence/area3/usability/before/lighthouse/purchase.report.html`; `docs/sqe/evidence/area3/usability/before-vs-after.md` |
| DEF-11 | `docs/sqe/evidence/area3/usability/before/merged-findings.json` (#3, #4, #6); `docs/sqe/evidence/area3/usability/before/axe/stockjournal.json`; `docs/sqe/evidence/area3/usability/before-vs-after.md` |
| DEF-12 | `docs/sqe/evidence/area1/defect-probe.txt`; `docs/sqe/evidence/area1/known-defect-tests.txt`; `docs/sqe/evidence/area2/defect-details/runxfail-handwritten.txt` (API-RR-07: state changed 0.0 -> 1.0); `docs/sqe/evidence/area2/run-final/test-results/case-log.json` (API-EP-ADD-SLOC-I-NON-EXISTING-STORE) |
| DEF-13 | `docs/sqe/evidence/area2/run-final/test-results/case-log.json` (API-EP-ADD-AMT-I-TYPE-*, API-EP-*-PID-I-TYPE-NON-NUMERIC-STRING, API-EP-CON-SPOIL-I-TYPE-ARRAY); `docs/sqe/evidence/area2/defect-details/runxfail-handwritten.txt` (API-SEC-04); `docs/sqe/area2/api-coverage.md` (500 seen on 4 operations) |
| DEF-14 | `docs/sqe/evidence/area3/security/access-matrix/results.md`; `docs/sqe/evidence/area3/security/access-matrix/raw/AC-12.json`; `docs/sqe/evidence/area3/security/access-matrix/screenshots/AC-12.png`; `docs/sqe/evidence/e2e/junit-e2e.xml` (UC-06-EXC1-D: OK button enabled for clerk=true); `docs/sqe/evidence/e2e/screenshots/UC-06-EXC1-D_D-UC-05_clerk-consume-message.png` |
| DEF-15 | `docs/sqe/evidence/e2e/junit-e2e.xml` (UC-05-EXC2: POST /add statuses=[400]; toasts=0; amount field valid=true); `docs/sqe/evidence/e2e/screenshots/UC-05-EXC2_D-UC-02_silent-rejection.png` |
| DEF-16 | `docs/sqe/evidence/e2e/junit-e2e.xml` (UC-03-EXC3-D); `docs/sqe/evidence/e2e/screenshots/UC-03-EXC3-D_D-UC-03_misleading-error.png`; `docs/sqe/evidence/area3/usability/playwright/w2-server-rejection-message.json`; `docs/sqe/evidence/area3/usability/playwright/test-results/w2-consume-reject-correct--dc3a1-mount-known-defect-D-UX-01--chromium/w2-server-rejection-toast.png`; `docs/sqe/evidence/area3/security/access-matrix/screenshots/AC-11.png` |
| DEF-17 | `docs/sqe/evidence/area3/usability/playwright/d-ux-02-purchase-empty-product-tab.json` |
| DEF-18 | `docs/sqe/evidence/area3/usability/playwright/w1-keyboard-focus-order.json` (controlsRemovedFromTabOrder) |
| DEF-19 | `docs/sqe/evidence/area3/usability/playwright/d-ux-04-not-allowed-menu-keyboard.json`; `docs/sqe/evidence/area3/usability/playwright/test-results/keyboard-findings-D-UX-04--778ce-chable-operable-by-keyboard-chromium/d-ux-04-after-enter.png`; `docs/sqe/evidence/area3/usability/playwright/fix-consume-not-allowed-menu-keyboard.json` |
| DEF-20 | `docs/sqe/evidence/area3/usability/before/axe/consume.json`; `docs/sqe/evidence/area3/usability/before/axe/consume--product-picked.json`; `docs/sqe/evidence/area3/usability/before/merged-findings.json` (#5) |
| DEF-21 | `docs/sqe/evidence/area2/run-final/test-results/case-log.json` (32 xfailed cases, e.g. `rejected request changed state: bookings 2->3 ... stock_amount 0.0->2.0`) |
| DEF-22 | `docs/sqe/evidence/area2/run-final/test-results/case-log.json` (API-BVA-ADD-PRICE-MIN-BELOW, API-BVA-ADD-BBD-DMAX-ABOVE, API-BVA-ADD-LABEL-MIN-BELOW, API-BVA-ADD-LABEL-MAX-ABOVE, API-EP-ADD-SLOC-I-BELOW-RANGE) |
| DEF-23 | `docs/sqe/evidence/area2/run-final/test-results/case-log.json` (API-EP-CON-TTYPE-V-ENUM-INVENTORY-CORRECTION, API-EP-CON-TTYPE-I-NOT-IN-ENUM, API-EP-CON-TTYPE-I-PURCHASE-TYPE-NOT-ALLOWED-FOR-CONSUME) |
| DEF-24 | `docs/sqe/evidence/area2/run-final/test-results/case-log.json` (API-CT-ADD-JSON-CHARSET, API-CT-CON-JSON-CHARSET) |
| DEF-25 | `docs/sqe/evidence/area2/defect-details/runxfail-handwritten.txt` (API-RR-09: 200: stock_amount 2.0 for amount 2.5); `docs/sqe/evidence/area2/probe/probe-results.json` ("add stock_label_type=2 amount=2.5") |
| DEF-26 | `docs/sqe/evidence/area2/run-final/test-results/case-log.json` (API-METH-*-PUT); `docs/sqe/evidence/area2/defect-details/runxfail-handwritten.txt` (API-SEC-08: 200 ''); `docs/sqe/evidence/area3/security/controls/raw/SC-04.json`; `docs/sqe/evidence/area3/security/controls/results.md` |
| DEF-27 | `docs/sqe/evidence/area1/defect-probe.txt`; `docs/sqe/evidence/area1/known-defect-tests.txt` |
| DEF-28 | `docs/sqe/evidence/area3/usability/before/merged-findings.json` (#7-#14); `docs/sqe/evidence/area3/usability/before-vs-after.md` |
| DEF-29 | `docs/sqe/evidence/area3/security/controls/raw/SC-06.json`; `docs/sqe/evidence/area3/security/zap/alerts-table.md`; `docs/sqe/evidence/area3/security/zap/alerts.json` |
| DEF-30 | `docs/sqe/evidence/area3/security/controls/raw/SC-09.json`; `docs/sqe/evidence/area3/security/controls/storage-check.json`; `docs/sqe/evidence/area3/security/controls/source-probes.md` |
| DEF-31 | `docs/sqe/evidence/area3/security/controls/raw/SC-01.json`; `docs/sqe/evidence/area3/security/controls/raw/SC-02.json`; `docs/sqe/evidence/area3/security/controls/source-probes.md`; `docs/sqe/evidence/area3/security/zap/alerts-table.md` |
| DEF-32 | `docs/sqe/evidence/e2e/run-final.txt`; `docs/sqe/evidence/e2e/junit-e2e.xml` (UC-01-EXC2) |
| DEF-33 | `docs/sqe/evidence/e2e/screenshots/UC-03-EXC1_amount-above-stock.png`; `docs/sqe/evidence/area3/usability/playwright/w2-rejection-correction.json` (inlineMessage) |
| DEF-34 | `docs/sqe/evidence/area2/defect-details/runxfail-handwritten.txt` (API-RR-08, API-RR-10); `docs/sqe/evidence/area1/testdox.txt` (UT-BR03-20, O-A1-02) |
| DEF-35 | `docs/sqe/evidence/area2/run-final/test-results/case-log.json` (API-EP-ENT-PID-I-NON-EXISTING-PRODUCT, API-EP-ENT-PID-I-INACTIVE-PRODUCT, API-EP-ENT-PID-I-BELOW-RANGE, API-BVA-ENT-PID-MIN-BELOW); `docs/sqe/area2/api-coverage.md` (400 on GET entries never observed) |
| DEF-36 | `docs/sqe/evidence/area2/defect-details/runxfail-handwritten.txt` (API-SEC-06) |

## 8. Change log

| Version | Date | Change | By |
|---|---|---|---|
| 1.0 | 2026-11-29 | Consolidated 48 records into DEF-01…DEF-36: merges, severity re-check, triage per rule table, counts, exit-criteria impact | Test management (consolidation) |
| 1.1 | 2026-11-29, after CP-3 | Status and notes only: DEF-01 closed (fixed, verified) through PR #2; "Issue" column added with placeholders; notes on the fix branch, the status count, the open S1s, EC-1b and the k6 figures (attempt 3) updated. `defects.json` still shows DEF-01 as `in-progress` and is not changed by this version | Coordinator (AI agent for M1 23I-0053) |
