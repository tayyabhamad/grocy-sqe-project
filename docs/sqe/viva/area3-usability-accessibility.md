# Viva guide — Area 3a: usability and accessibility (Member 3, 24I-3061)

Main write-up: `docs/sqe/area3/usability.md`. Defects: `docs/sqe/defects/found-area3-ux.md`.
Evidence: `docs/sqe/evidence/area3/usability/`.

## 1. What to show (in this order, ~5 minutes)

1. **The two task tests running** — `cd tests/team && npx playwright test -c usability/playwright.config.ts`
   (needs `python -I tests/team/scripts/grocyctl.py up ux 18083` first). Then open
   `docs/sqe/evidence/area3/usability/playwright/html-report/index.html`.
2. **T1 W1 purchase keyboard test** — open `w1-keyboard-focus-order.json`: expected vs observed Tab and
   Shift+Tab order, and the three controls with `tabindex="-1"`.
3. **T2 W2 consume rejection → correction** — screenshots `w2-rejected-7.png` (message under Amount) and
   `w2-corrected-3.png` (green toast), and `w2-rejection-correction.json`.
4. **Audits** — `before/lighthouse/consume.report.html` (score 54) next to `after/lighthouse/consume.report.html`
   (100); `before-vs-after.md`.
5. **Merged findings table** — section 3.2 of `usability.md` (16 issues, 9 both tools, 4 axe only, 3 Lighthouse only).
6. **The fix** — `screen-fix.diff`.

## 2. Commands

| Purpose | Command (from repo root unless noted) |
|---|---|
| Start / reset instance | `python -I tests/team/scripts/grocyctl.py up ux 18083` / `… reset ux` |
| Task tests + findings tests | `cd tests/team && npx playwright test -c usability/playwright.config.ts` |
| Only one test | `npx playwright test -c usability/playwright.config.ts -g "W2 consume - BR-01"` |
| All Lighthouse + axe reports | `cd tests/team && node usability/run-audits.mjs --label before` (or `after`) |
| Re-merge one run | `node usability/merge-findings.mjs ../../docs/sqe/evidence/area3/usability/before` |
| Compare runs | `node usability/merge-findings.mjs --compare <before> <after> consume` |
| Other base URL | `UX_BASE_URL=http://host:port` (tests and audits); `UX_SKIP_RESET=1` to skip the DB reset |

## 3. How to explain each test's assertions

**T1 — W1 purchase, keyboard only.**
- *Precondition by API* (`stock_amount` = 0) — the test fails fast if the seed is wrong, so a pass really
  means "0 → 10 → 15".
- `toBeFocused()` on Product, then on Amount after Enter → Grocy's own focus management works.
- `walkFocus('Tab', 6)` records `document.activeElement` after every key press; `toEqual(EXPECTED_FORWARD)` compares
  the whole sequence, so a missing, extra or swapped stop fails the test. The same for Shift+Tab (reverse order).
- Expected order = visual top-to-bottom order of the form (WCAG 2.4.3 Focus Order). Quantity unit is skipped
  because Grocy disables it for single-unit products — I checked that it is disabled, not missing.
- Submit by **Space** on the focused OK button and by **Enter** inside the amount field (WCAG 2.1.1 Keyboard).
- Confirmation = toast text `Added 10 Pieces of SQE Keyboard to stock` (FR-01's expected outcome).
- Postcondition by **API read-back** (not by UI): `stock_amount` 15 and two `purchase` bookings `[10, 5]` in
  `stock_log` — proves the UI really changed the shared record (FR-11).

**T2 — W2 consume, rejection then correction (BR-01 upper limit).**
- Waits until Amount has `max=5` (stock loaded) — otherwise the test would race the page.
- Enters 7: asserts the message under Amount is visible and matches `between … and 5` (it names the upper limit =
  current stock, i.e. tells the user what to correct to), `validity.rangeOverflow` is true, **no** consume request
  was sent (network listener) and API stock is still 5 (BR-01: rejected, stock unchanged).
- Enters 3: message disappears, toast `Removed 3 Pieces of SQE Mouse from stock`, exactly one request, API stock 2,
  one consume booking −3.

**T3–T8 — findings as tests.** `test.fail()` = "this test asserts the correct behaviour and is known to fail
because of defect D-UX-nn". Playwright reports it as passed while it keeps failing and turns red ("expected to fail
but passed") once the defect is fixed — so the defect cannot be silently forgotten. T6/T8 are positive guards for
the /consume fix.

## 4. How to explain the audits

- **Lighthouse** gives a weighted 0–100 score per category; its accessibility category runs a subset of axe-core
  rules, weighted by impact. **axe** gives the complete rule list with every failing node (selector, HTML,
  failure summary) — better for fixing, while Lighthouse is better for a headline number.
- **Logged-in Lighthouse**: Chromium is a persistent context with `--remote-debugging-port`; we log in through the
  form, then Lighthouse attaches to the same browser via the port with `disableStorageReset: true`, so the cookie is
  kept. The script checks `finalDisplayedUrl` is not `/login`.
- **De-duplication**: Lighthouse accessibility audit ids = axe rule ids, so one rule id = one issue, counted once
  even if both tools and several screens report it; the table lists which tools and screens.
- **Priority**: P1 = level-A failure on a W1/W2 control, P2 = AA or page-wide hindrance, P3 = structure/best
  practice/accepted.

## 5. Key numbers (all from saved runs)

| | Before | After |
|---|---|---|
| /consume Lighthouse accessibility | 54 | 100 |
| /consume Lighthouse best practices / SEO | 100 / 50 | 100 / 58 |
| /consume axe violated rules / nodes | 11 / 44 | 0 / 0 |
| /consume with product picked, axe rules / nodes | 10 / 58 | 0 / 0 |
| /purchase LH a11y, axe rules / nodes (control) | 64, 10 / 51 | 64, 10 / 51 |
| /stockjournal, /stockoverview (manager, clerk) LH a11y | 70, 70, 70 | 70, 70, 70 |
| Distinct merged issues (all screens) | 16 (9 both, 4 axe, 3 LH) | 16 still present on the unfixed screens |
| Playwright | 8 tests: 4 pass + 4 expected failures | |

## 6. Likely questions and answers

1. **Why these two tools?** Lighthouse is the standard Chrome audit with a comparable score and also covers best
   practices and SEO; axe-core is the de-facto rule engine (also used inside Lighthouse) and gives full node lists
   and WCAG tags. Using both and merging shows overlap and gives a single issue list.
2. **If Lighthouse uses axe, why are the results different?** Lighthouse runs only a subset of axe rules (no
   best-practice rules like `region`, `page-has-heading-one`), loads the page fresh in its own tab, and adds
   non-axe audits (SEO, best practices). That is why 4 issues are axe-only and 3 Lighthouse-only.
3. **How did you make sure an issue reported by both tools is counted once?** `merge-findings.mjs` keys issues by
   rule id across all screens; a rule found by both tools has `foundBy: "both"`. Result: 16 distinct issues.
4. **Is a score of 100 proof that /consume is accessible?** No. Automated tools detect only part of WCAG problems;
   they cannot judge whether a label is meaningful or whether a screen-reader flow makes sense. 100 means "no
   automatically detectable failure". The keyboard tests and the findings D-UX-01…06 came from task testing, not
   from the scanners — that is the point of combining both.
5. **Why did you choose /consume to fix?** Lowest accessibility score (54), most violated axe rules (11, three
   critical), it is the W2 task screen, and all its issues were fixable with additive markup/ARIA/CSS.
6. **Why did the other screens not improve?** On purpose: the brief allows one screen, and other teams run tests
   against the same code. Identical before/after numbers on the other screens prove the change is confined to
   /consume. Their fixes are in the "Proposed fix" column.
7. **Why a JavaScript patch instead of fixing the layout?** Several elements on /consume are rendered by the
   shared layout and components (logo, nav, product picker, product card). Changing those files would change every
   screen. The patch only adds attributes on this screen; the permanent fix in the shared files is documented.
   Limitation: elements created later by other scripts would not be patched.
8. **The greyed menu entries were fixed with `aria-disabled` — isn't that hiding the contrast problem?** These
   entries are features the user has no permission for, i.e. inactive components, which WCAG 1.4.3 explicitly
   exempts. The real defect was that their inactive state was not exposed and they were still keyboard operable
   (D-UX-04). axe treats `aria-disabled="true"` exactly like WCAG. The OK button, which is active, was fixed by
   changing its colour to 5.14:1.
9. **How do you know the keyboard test really uses only the keyboard?** After login the test uses only
   `page.keyboard.type/press` (Tab, Shift+Tab, Enter, Space, Ctrl+A); there is no `click()` or `fill()` in the
   purchase part. Login uses `fill` because it is not the task under test.
10. **What exactly is the "expected order" and where does it come from?** The visual top-to-bottom order of the
    purchase form in `views/purchase.blade.php`: Product, Amount, (Quantity unit), Due date, Price, Store, Location,
    Note, OK. Observed order was identical in both directions; it is stored in `w1-keyboard-focus-order.json`.
11. **Which business rule did the rejection use and why is the error "explaining"?** BR-01 (consume ≤ available
    stock). The message under Amount says "between 0.0001 and 5" — it names the upper limit 5 (the stock), so the
    user knows the allowed range. The test asserts exactly that. The wording problems are D-UX-06; the case where
    the server rejects (stale page) gives a misleading message, D-UX-01.
12. **How do you know the rejected value didn't change data?** Two independent checks: no POST to
    `/api/stock/products/2/consume` was observed (network listener) and the API read-back still returns 5.
13. **What is the most serious finding?** D-UX-05: at 1366×900 the amount box has a 3.08 px text area, so users
    cannot see the amount they type — on the field that decides the booking. And D-UX-07/08: screen-reader users
    cannot identify the Product field at all.
14. **What does `test.fail()` mean in your report — are you hiding failures?** No: it declares a known defect. The
    test asserts the correct behaviour, fails today (green as "expected failure"), and will turn red when someone
    fixes the defect, forcing the annotation to be removed. JUnit shows 8 tests, 0 failures, with a `fail` property
    naming the defect.
15. **Does it run on Linux/CI?** Yes: no Windows paths in test code (paths via `path.resolve(__dirname, …)`), base URL
    from `UX_BASE_URL`, Python from `PYTHON` (default `python3`), CI snippet in `usability.md` §5 uploads all evidence.
16. **How is the database kept deterministic?** `grocyctl.py reset ux` restores the seeded golden DB before every test
    (`test.beforeEach`) and at the start of each audit run; workers = 1.
17. **What would you do next?** Apply the proposed fixes in the shared layout/components so all screens benefit,
    add the CI gate (consume must stay at a11y 100 / 0 axe rules), and do a manual NVDA check of W1/W2.

## 7. Weak spots to be honest about

- No manual screen-reader or user study; no mobile viewport audit.
- Lighthouse's accessibility score is a weighted sum — a jump 54 → 100 does not mean "fully accessible".
- The /consume fix uses a page-scoped script for elements of shared components.
- D-UX-05 depends on the viewport width (seen at 1366 px; wider screens give the field more room).
