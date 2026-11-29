# Use-case test automation — flows, assertions, results

**Tool:** Playwright 1.65.1 (`@playwright/test`), Chromium, TypeScript · **SUT:** Grocy 4.7.1, instance
`e2e` on `http://127.0.0.1:18082` · **Config:** `tests/team/e2e/playwright.config.ts` (workers 1,
retries 0, list + HTML + JUnit + JSON reporters, screenshot + trace on failure, browser TZ = UTC).

## Structure
```
tests/team/e2e/
  playwright.config.ts        reporters -> docs/sqe/evidence/e2e/
  tsconfig.json               strict type-check: npx tsc -p e2e/tsconfig.json
  support/env.ts              base URL / instance / python from env vars, seeded ids, test users
  support/grocyctl.ts         reset (golden DB) + info via tests/team/scripts/grocyctl.py
  support/fixtures.ts         auto fixture freshDb (reset BEFORE EVERY TEST), api, seed check
  support/api.ts              REST client: preconditions + postcondition read-back only
  support/ui.ts               login, product picker (bootstrap-combobox), amount, toasts, journal, evidence screenshots, request recorder
  member1-23I-0053/uc01.spec.ts, uc02.spec.ts
  member2-24P-3039/uc03.spec.ts, uc04.spec.ts
  member3-24I-3061/uc05.spec.ts, uc06.spec.ts
```

## Commands
```bash
python -I tests/team/scripts/grocyctl.py up e2e 18082          # Linux CI: python3
cd tests/team
npx playwright test -c e2e/playwright.config.ts                # whole suite
npx playwright test -c e2e/playwright.config.ts -g "UC-03-"    # one use case
npx playwright show-report ../../docs/sqe/evidence/e2e/html-report
```

## Final run (evidence)
| Item | Value |
|---|---|
| Date / duration | 2026-11-29, 150.9 s (Windows 11, PHP 8.5.13, Chromium from Playwright 1.65.1) |
| Raw output | `docs/sqe/evidence/e2e/run-final.txt` (exit code 0) |
| Reports | `html-report/index.html`, `junit-e2e.xml` (41 tests, 0 failures, 0 errors), `results-e2e.json` |
| Result | **41 / 41 as expected** — 35 passed, **6 expected failures** (`test.fail()`, one per defect D-UC-01…06), 0 unexpected, 0 flaky, 0 skipped |
| Evidence screenshots | `docs/sqe/evidence/e2e/screenshots/*.png` (named by test ID and defect ID) |

Earlier run `run-1-first-full-run.txt` (same 41 tests, also exit 0) is kept for transparency: in that
run UC-02-EXC3 failed at its "wait for any toast" step because the helper looked for class `.toast`
(Grocy configures toastr with `toastClass: 'alert'`), i.e. it failed *before* reaching the defect
assertions. The selector was fixed (`ui.anyToast`) and the suite re-run; in the final run every
`test.fail()` test fails at its **expected-behaviour assertion** with the observed values recorded
(column "Result" below, taken from `results-e2e.json`).

## Flow → test → assertions → result

UI = asserted in the browser; POST = postcondition read back through the API.

### UC-01 Receive purchased stock (Member 1)
| Flow | Test ID | Assertions | Result |
|---|---|---|---|
| Main | UC-01-MAIN | UI: defaults Warehouse / Never overdue (2999-12-31); toast "Added 10 Pieces of SQE Keyboard to stock"; form reset. POST: stock 10; 1 entry {10, Warehouse, 2999-12-31, price 25}; 1 purchase booking, undone 0, same stock_id, user manager | Passed |
| Alt 1 default due date | UC-01-ALT1 | UI: due = server today + 7, location Fridge; toast. POST: entry due today + 7 at Fridge; booking purchase 2 | Passed |
| Alt 2 freezer | UC-01-ALT2 | UI: due switches 7 → 30 days after choosing Freezer. POST: entry at Freezer, due today + 30 | Passed |
| Alt 3 total price | UC-01-ALT3 | UI: price hint "per Piece". POST: unit price 25 (=100/4) in entry and booking | Passed |
| Exc 1 amount 0 | UC-01-EXC1 | UI: field invalid, "0.0001" message, no toast, no `/add` request. POST: stock 0, no entry, no booking | Passed |
| Exc 2 inactive product | UC-01-EXC2 | UI: not in picker, no suggestion, picker error "This product is not in stock", "You have to select a product", no request. API cross-check 400 "Product does not exist or is inactive". POST: no booking/entry | Passed (wording → D-UC-07) |

### UC-02 Undo a stock booking (Member 1)
| Flow | Test ID | Assertions | Result |
|---|---|---|---|
| Main | UC-02-MAIN | UI: "Booking successfully undone"; row muted, struck through, "Undone on", button disabled (also after reload). POST: undone 1 + timestamp; stock 0; no entries | Passed |
| Alt 1 undo consume | UC-02-ALT1 | UI: toast, "Undone on". POST: consume undone, purchase active, stock 5 on the same stock_id | Passed |
| Alt 2 toast undo (purchase) | UC-02-ALT2 | UI: "Transaction successfully undone". POST: booking undone, stock 0 | Passed |
| Alt 3 toast undo (consume) | UC-02-ALT3 | UI: "Transaction successfully undone". POST: consume undone, stock 5 | Passed |
| Exc 1 already undone | UC-02-EXC1 | UI: error "Booking does not exist or was already undone", no success toast; disabled after reload. POST: undone 1, stock 0 | Passed |
| Exc 2 dependent booking | UC-02-EXC2 | UI: error "Booking has subsequent dependent bookings, undo not possible". POST: active, stock 10 = 6 Warehouse + 4 Pantry | Passed |
| Exc 3 partly consumed | UC-02-EXC3 | expected: purchase stays active, stock 6, error toast | **Expected failure D-UC-01** — observed: `purchase booking undone=1, stock_amount=0, consume booking 4 undone=0` |

### UC-03 Consume stock (Member 2)
| Flow | Test ID | Assertions | Result |
|---|---|---|---|
| Main | UC-03-MAIN | UI: default Warehouse, max 5, "Removed 2 Pieces of SQE Mouse from stock", journal row "-2 Pieces / Consume". POST: stock 3, entry 3, booking −2 spoiled 0 Warehouse user manager | Passed |
| Alt 1 whole stock | UC-03-ALT1 | UI: 5 valid, toast, product no longer offered. POST: stock 0, no entries, booking −5 | Passed |
| Alt 2 FIFO | UC-03-ALT2 | UI: toast. POST: bookings [(early, −3), (late, −1)] one transaction; remaining late entry 2 | Passed |
| Exc 1 6 > 5 | UC-03-EXC1 | UI: invalid "0.0001 and 5", no toast, no request (screenshot). POST: stock 5, no consume booking | Passed (text typo → D-UC-08) |
| Exc 2 amount 0 | UC-03-EXC2 | UI: invalid, no request. POST: unchanged | Passed |
| Exc 3 stale page | UC-03-EXC3 | UI: error toast; details "Amount to be consumed cannot be > current unopened stock amount". POST: stock 2, bookings identical | Passed |
| Exc 3 message | UC-03-EXC3-D | expected: visible toast names the reason | **Expected failure D-UC-03** — observed toast "Error while saving, probably this item already exists" |

### UC-04 Consume with options (Member 2)
| Flow | Test ID | Assertions | Result |
|---|---|---|---|
| Main location | UC-04-MAIN | UI: locations "Warehouse (Default location)", "Pantry"; max 3 at Pantry; toast. POST: {W-early 2, W-late 2, P 1}; booking −2 at Pantry, P's stock_id | Passed |
| Alt 1 specific entry | UC-04-ALT1 | UI: FIFO entry listed first; max 2 for W-late; toast "Removed 1 Piece…". POST: {2, 1, 3}; booking stock_id W-late | Passed |
| Alt 2 spoiled | UC-04-ALT2 | UI: checkbox, toast, journal "Spoiled". POST: booking spoiled 1, stock 4 | Passed |
| Exc 1 above location | UC-04-EXC1 | UI: invalid "0.0001 and 3", no request. POST: unchanged; API cross-check 400 | Passed |
| Exc 2 above entry | UC-04-EXC2 | expected: rejected, nothing booked | **Expected failure D-UC-04** — observed `max after typing=4.0000`, request sent, toast "Removed 3 Pieces…", bookings [−2], stock 5 |

### UC-05 Tare-weight weigh-in (Member 3)
| Flow | Test ID | Assertions | Result |
|---|---|---|---|
| Main purchase 1500 | UC-05-MAIN | UI: tare hint, unit disabled, min 1200, "Added 300 Grams…". POST: stock 1300, purchases [1000, 300] | Passed |
| Alt 1 consume 900 | UC-05-ALT1 | UI: hint + exact checkbox, min 200, "Removed 300 Grams…". POST: stock 700, booking −300 | Passed |
| Alt 2 exact 250 | UC-05-ALT2 | UI: checkbox on, hint hidden, "Removed 250 Grams…". POST: stock 750 | Passed |
| Alt 3 gross = tare | UC-05-ALT3 | UI: 200 valid, "Removed 1000 Grams…". POST: stock 0, no entries | Passed |
| Exc 1 purchase 1100 | UC-05-EXC1 | UI: invalid "1,200", no request. POST: unchanged | Passed |
| Exc 2 purchase 1200 | UC-05-EXC2 | POST /add = 400 and stock unchanged (asserted, pass); expected visible message | **Expected failure D-UC-02** — observed `POST /add statuses=[400]; toasts=0; amount field valid=true` |
| Exc 3 consume 150 | UC-05-EXC3 | UI: invalid "200", no request. POST: unchanged | Passed |
| Exc 4 consume 1300 | UC-05-EXC4 | UI: invalid "1,200", no request. POST: unchanged | Passed |

### UC-06 Role-restricted stock handling (Member 3)
| Flow | Test ID | Assertions | Result |
|---|---|---|---|
| Main clerk purchase | UC-06-MAIN | UI: toast. POST: stock 5, booking user clerk | Passed |
| Alt 1 overview | UC-06-ALT1 | UI: amounts 5/5, consume buttons + menu disabled, purchase menu enabled. POST: unchanged | Passed |
| Alt 2 manager consumes | UC-06-ALT2 | UI: toast, journal "Colin Clerk" / "Maya Manager". POST: stock 3, consume on clerk's stock_id by manager | Passed |
| Exc 1 clerk consume UI | UC-06-EXC1 | UI: browser request status [403], error toast, details "Permission missing: STOCK_CONSUME". POST: stock 5, no consume booking | Passed |
| Exc 1 message | UC-06-EXC1-D | expected: form not usable / message mentions permission | **Expected failure D-UC-05** — observed `OK button enabled for clerk=true`, toast "…probably this item already exists…" |
| Exc 2 clerk undo | UC-06-EXC2 | UI: "Permission missing: STOCK_EDIT". POST: booking active, stock 5 | Passed |
| Exc 3 clerk API | UC-06-EXC3 | API: 403 + exact error_message for consume and undo. POST: unchanged | Passed |
| Exc 3 disclosure | UC-06-EXC3-D | expected: no stack trace / paths in the 403 body | **Expected failure D-UC-06** — observed `keys=error_message,error_details; has stack_trace=true; body length=6066` |

## Design decisions worth knowing
* **Isolation:** golden-DB reset before every test → order-independent tests; hence `workers: 1`.
* **Two-sided assertions:** UI result *and* API read-back, because a UI can show success while the shared record is wrong (exactly what D-UC-04 shows).
* **"No request was sent"** is proven with a request recorder, not inferred from the missing toast.
* **Selectors:** element ids from the Grocy views (`#product_id_text_input`, `#display_amount`, `#save-consume-button`, `#stock-booking-<id>-row`) and visible texts; ARIA roles for dialogs — robust against cosmetic/accessibility changes.
* **Dates:** expected dates from `/api/system/time`, browser time zone forced to the server's (UTC).
* **Defect checks** use `test.fail()`, record the observed behaviour as an annotation + screenshot first, then assert the expected behaviour; when a defect is fixed the suite turns red on purpose.
