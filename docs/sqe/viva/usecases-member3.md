# Viva guide — Member 3 (24I-3061): UC-05 Tare-weight weigh-in, UC-06 Clerk vs manager

Specs: `docs/sqe/usecases/UC-05-tare-weight-handling.md`, `UC-06-role-restricted-stock-handling.md`.
Tests: `tests/team/e2e/member3-24I-3061/uc05.spec.ts`, `uc06.spec.ts`. Run only mine:
`cd tests/team && npx playwright test -c e2e/playwright.config.ts e2e/member3-24I-3061`.

## How every test works
Golden DB restored before each test, login through the form, flow in the browser, **UI assertions**
(tare hint, fixed unit, min/max, toast, disabled buttons, error dialogs) and **postconditions via API**
(`stock_amount`, bookings, `undone`, HTTP status of the browser's own requests).

## UC-05 — tare weight (SQE Flour Jar: tare 200 g, net stock 1000 g → full jar 1200 g)
Formulas (BR-03): purchase posts **gross − tare − stock** and needs gross **>** tare + stock; consume posts **tare + stock − gross** and needs gross **≥** tare; with *Consume exact amount* the entered value is the net amount.
| Test | Input | Key assertions |
|---|---|---|
| UC-05-MAIN | purchase gross 1500 | tare hint visible, unit disabled, `min=1200`; toast "Added 300 Grams…"; stock 1300; purchase bookings [1000, 300] |
| UC-05-ALT1 | consume gross 900 | tare hint + exact-amount checkbox visible, `min=200`; "Removed 300 Grams…"; stock 700; booking −300 |
| UC-05-ALT2 | exact amount 250 | hint hidden; "Removed 250 Grams…"; stock 750 |
| UC-05-ALT3 | consume gross 200 (= tare) | valid boundary; "Removed 1000 Grams…"; stock 0, no entries |
| UC-05-EXC1 | purchase 1100 | invalid "cannot be lower than 1,200"; no request; unchanged |
| UC-05-EXC2 | purchase 1200 (= tare + stock) | server 400 and stock unchanged ✔; **D-UC-02**: no message at all. `test.fail()` |
| UC-05-EXC3 | consume 150 | invalid (min 200); no request; unchanged |
| UC-05-EXC4 | consume 1300 | invalid (max 1,200); no request; unchanged |

## UC-06 — roles (clerk = STOCK_PURCHASE only, manager = STOCK)
| Test | What happens | Key assertions |
|---|---|---|
| UC-06-MAIN | Clerk buys 5 keyboards | toast; stock 5; booking user_id = clerk |
| UC-06-ALT1 | Clerk opens stock overview | amounts 5/5 shown; row consume buttons + Consume menu disabled; Purchase menu enabled; nothing changed |
| UC-06-ALT2 | Manager consumes 2 of the clerk's stock | allowed; stock 3; consume uses clerk's stock_id, user = manager; journal shows "Colin Clerk" and "Maya Manager" |
| UC-06-EXC1 | Clerk submits `/consume` | browser's request got **403**; error toast; details "Permission missing: STOCK_CONSUME"; stock 5; no consume booking |
| UC-06-EXC1-D | same, visible message | **D-UC-05**: OK button enabled, text "probably this item already exists". `test.fail()` |
| UC-06-EXC2 | Clerk clicks Undo in journal | "Permission missing: STOCK_EDIT"; booking active; stock 5 |
| UC-06-EXC3 | Clerk calls consume/undo API with own key | 403 + exact `error_message`; nothing changed |
| UC-06-EXC3-D | body of that 403 | **D-UC-06** (A-03): stack trace + absolute paths in `error_details`. `test.fail()` |

## Likely examiner questions
* **Why is gross = 1200 the interesting value?** It is the exact boundary of BR-03: the client's `min` attribute is inclusive (1200 allowed) but the server requires *strictly greater*. Boundary-value analysis finds exactly this mismatch (D-UC-02); 1100 (below) is blocked by the client, 1500 (above) works.
* **Why is BR-03 a decision rule with ≥ 2 conditions?** Tare handling on/off × page (purchase/consume) × exact-amount flag × gross versus tare/tare+stock; the decision table in the UC-05 spec maps each combination to a test.
* **Why test permissions through the UI and the API?** The UI only greys out menu items; the real protection is `User::CheckPermission` in the API controller. EXC1/EXC2 show what the clerk sees, EXC3 shows the server refuses even when the UI is bypassed (FR-10 says HTTP 403).
* **How do you know the 403 came from the browser's own request?** The test listens to the page's responses for `/consume` and asserts the status list is `[403]`.
* **Is D-UC-06 a duplicate of the security suite?** Possibly — it is noted in the defect file for the coordinator to merge; our test is the use-case-level evidence.
* **Why does the clerk's purchase get arranged via API in ALT1/ALT2/EXC2?** The clerk's UI purchase is already the MAIN flow; for the other flows it is only a precondition, and arranging it with the clerk's API key keeps `user_id` = clerk.
