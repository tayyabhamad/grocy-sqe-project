# Use cases UC-01 … UC-06 — index and traceability

Six use cases, two per member, derived from the requirements and business rules in
[`../00-test-basis.md`](../00-test-basis.md). Every flow (main, alternative, exception) is automated
with Playwright + Chromium; see [`automation.md`](automation.md) for flow → test → assertions → result
and [`ci.md`](ci.md) for the commands. Defects: [`../defects/found-e2e.md`](../defects/found-e2e.md).

| UC | Title | Owner | Workflow | Spec | Tests |
|---|---|---|---|---|---|
| UC-01 | Receive purchased stock | Member 1 — 23I-0053 | W1 | [UC-01](UC-01-receive-purchased-stock.md) | `tests/team/e2e/member1-23I-0053/uc01.spec.ts` |
| UC-02 | Undo a stock booking from the stock journal | Member 1 — 23I-0053 | W1 + W2 | [UC-02](UC-02-undo-stock-booking.md) | `tests/team/e2e/member1-23I-0053/uc02.spec.ts` |
| UC-03 | Consume stock | Member 2 — 24P-3039 | W2 | [UC-03](UC-03-consume-stock.md) | `tests/team/e2e/member2-24P-3039/uc03.spec.ts` |
| UC-04 | Consume with location / specific entry / spoiled | Member 2 — 24P-3039 | W2 | [UC-04](UC-04-consume-with-options.md) | `tests/team/e2e/member2-24P-3039/uc04.spec.ts` |
| UC-05 | Weigh-in purchase and consume (tare weight) | Member 3 — 24I-3061 | W1 + W2 | [UC-05](UC-05-tare-weight-handling.md) | `tests/team/e2e/member3-24I-3061/uc05.spec.ts` |
| UC-06 | Role-restricted stock handling: clerk vs manager | Member 3 — 24I-3061 | W1 + W2 | [UC-06](UC-06-role-restricted-stock-handling.md) | `tests/team/e2e/member3-24I-3061/uc06.spec.ts` |

The split is the one requested; no flow was impossible in the UI. Two adjustments, both inside the
owner's use case: UC-01-EXC2 shows the UI behaviour for an inactive product (it is not offered) and
cross-checks the server rejection through the API, and UC-06-EXC3 is an API-level exception because
FR-10 is defined as "HTTP 403" and a clerk can reach the API with his own key.

## Flow counts

| UC | Main | Alternative | Exception | Defect checks (`test.fail`) | Tests |
|---|---|---|---|---|---|
| UC-01 | 1 | 3 | 2 | – | 6 |
| UC-02 | 1 | 3 | 3 (EXC3 = D-UC-01) | 1 (EXC3) | 7 |
| UC-03 | 1 | 2 | 3 | 1 (EXC3-D, D-UC-03) | 7 |
| UC-04 | 1 | 2 | 2 (EXC2 = D-UC-04) | 1 (EXC2) | 5 |
| UC-05 | 1 | 3 | 4 (EXC2 = D-UC-02) | 1 (EXC2) | 8 |
| UC-06 | 1 | 2 | 3 | 2 (EXC1-D D-UC-05, EXC3-D D-UC-06) | 8 |
| **Total** | **6** | **15** | **17** | **6** | **41** |

## Traceability matrix (requirement / rule → flows)

| Req / rule | UC-01 | UC-02 | UC-03 | UC-04 | UC-05 | UC-06 |
|---|---|---|---|---|---|---|
| FR-01 purchase stores entry + booking | MAIN, ALT1-3 | ALT2 | – | – | MAIN | MAIN |
| FR-02 default due date | ALT1, ALT2 | – | – | – | – | – |
| FR-03 reject invalid purchase | EXC1, EXC2 | – | – | – | EXC1, EXC2 | – |
| FR-04 tare weight (gross → net) | – | – | – | – | MAIN, ALT1-3, EXC1-4 | – |
| FR-05 consume FIFO + booking | – | ALT3 | MAIN, ALT1, ALT2 | MAIN | ALT1-3 | ALT2 |
| FR-06 reject consume > stock (total / location) | – | – | EXC1, EXC3 | EXC1, EXC2 | EXC4 | – |
| FR-07 spoiled flag | – | – | – | ALT2 | – | – |
| FR-08 location / specific entry | – | – | – | MAIN, ALT1, EXC1, EXC2 | – | – |
| FR-09 undo booking / transaction | – | MAIN, ALT1-3, EXC1-3 | – | – | – | EXC2 |
| FR-10 permissions, HTTP 403 | – | – | – | – | – | MAIN, ALT1, EXC1-3 |
| FR-11 read stock (API / overview / journal) | all (read-back) | MAIN | MAIN | ALT2 | all | ALT1, ALT2 |
| BR-01 amount > 0 and ≤ stock | EXC1 | – | ALT1, EXC1, EXC2 | EXC1, EXC2 | EXC1, EXC3, EXC4 | – |
| BR-02 due-date decision (freezer) | ALT1, ALT2 | – | – | – | – | – |
| BR-03 tare decision | – | – | – | – | all flows | – |
| BR-04 booking state Active → Undone | – | MAIN, EXC1, EXC2, EXC3 | – | – | – | EXC2 |
| A-02 undo after partial consume | – | EXC3 (D-UC-01) | – | – | – | – |
| A-03 no internals in errors | – | – | – | – | – | EXC3-D (D-UC-06) |

## Conventions
* Test IDs: `UC-0n-MAIN`, `UC-0n-ALTk`, `UC-0n-EXCk`; `-D` suffix = separate defect check for a flow that otherwise passes.
* Every test restores the golden seed DB first, logs in through the UI, drives the flow in the UI, asserts the **UI result** and reads back the **postconditions** through the REST API (`stock_amount`, stock entries, bookings, `undone`).
* The API is used only for preconditions (e.g. an earlier purchase, a concurrent consume) and read-back — except UC-06-EXC3/EXC3-D, which test the API on purpose.
