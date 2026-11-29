# UC-04 — Consume with location, specific stock entry or spoiled option

| Field | Value |
|---|---|
| ID | UC-04 |
| Owner | Member 2 — 24P-3039 |
| Workflow | W2 Consume (`/consume` options: *Location*, *Use a specific stock item*, *Spoiled*) |
| Primary actor | Inventory Manager (`manager`) |
| Secondary actor | Grocy |
| Trigger | Goods are taken from a particular place / a particular package, or are thrown away as spoiled |
| Goal | Exactly the chosen part of the stock is reduced and the booking records location, entry and spoiled flag |
| Traceability | **FR-06**, **FR-07**, **FR-08**, BR-01 |
| Automation | `tests/team/e2e/member2-24P-3039/uc04.spec.ts` |

## Preconditions
| ID | Precondition |
|---|---|
| PRE-1 | Actor logged in with `STOCK_CONSUME`. |
| PRE-2 | Arranged through the API: SQE Keyboard has 7 pieces in three entries — **W-early** 2 @ Warehouse due 2030-01-01, **W-late** 2 @ Warehouse due 2031-01-01, **P** 3 @ Pantry due 2030-06-01. (ALT2 uses the seed: SQE Mouse 5.) |

## Postconditions
| ID | Postcondition (success) |
|---|---|
| POST-1 | Only entries at the chosen location / the chosen entry are reduced; all other entries keep their amounts. |
| POST-2 | The consume booking stores `location_id`, `stock_id` and `spoiled` as chosen. |
| POST-3 | Spoiled consumes are marked "Spoiled" in the stock journal. |

**Failure postcondition:** all three entries unchanged (2/2/3), no consume booking.

## Main success flow (UC-04-MAIN — consume from a chosen location)
1. Actor opens **Consume** and selects *SQE Keyboard*.
2. System lists the locations that hold stock — "Warehouse (Default location)", "Pantry" — and pre-selects Warehouse.
3. Actor selects **Pantry**; system limits the amount to 3.
4. Actor enters **2** and presses **OK**.
5. System shows "Removed 2 Pieces of SQE Keyboard from stock"; Pantry entry 1, Warehouse entries 2 + 2; booking location = Pantry.

## Alternative flows
| ID | Branches at | Flow | Expected result |
|---|---|---|---|
| UC-04-ALT1 | step 3 | Actor ticks **Use a specific stock item** and picks the W-late entry (due 2031-01-01) instead of the FIFO default (first in the list, due 2030-01-01); consumes 1. | W-late 1, W-early 2 (untouched), P 3; booking `stock_id` = W-late (FR-08). |
| UC-04-ALT2 | step 3 | Actor ticks **Spoiled** and consumes 1 SQE Mouse. | Booking `spoiled = 1`; journal row shows "Spoiled"; stock 4 (FR-07). |

## Exception flows
| ID | Branches at | Flow | Expected result |
|---|---|---|---|
| UC-04-EXC1 | step 4 | At Pantry the actor enters **4** (≤ total 7 but > 3 at the location). | Field invalid ("… between 0.0001 and 3 …"); no request; nothing changed. The same request sent to the API is rejected with 400 "…cannot be > current unopened stock amount (if supplied, at the desired location)" (FR-06). |
| UC-04-EXC2 | ALT1 step 4 | With the W-late entry (2 pieces) selected the actor enters **3**. | Expected: rejected, nothing booked. **Defect D-UC-04**: typing in the amount field resets the limit to the location total (4), the request is sent, the server consumes only the 2 pieces of the entry and still answers 200; the page says "Removed 3 Pieces". Test marked `test.fail()`. |
