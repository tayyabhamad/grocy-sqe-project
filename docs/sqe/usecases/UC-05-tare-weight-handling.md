# UC-05 — Weigh-in purchase and consume of a tare-weight product

| Field | Value |
|---|---|
| ID | UC-05 |
| Owner | Member 3 — 24I-3061 |
| Workflow | W1 Purchase and W2 Consume for a product with tare-weight handling |
| Primary actor | Inventory Manager (`manager`) |
| Secondary actor | Grocy (tare computation in browser and in `StockService`) ; a kitchen scale (the actor reads the gross weight from it) |
| Trigger | A refillable container (flour jar, 200 g tare) is refilled or used; the actor weighs the whole container |
| Goal | The net amount posted is derived from the gross weight: purchase posts gross − tare − stock, consume posts tare + stock − gross |
| Traceability | **FR-04**, **BR-03**, BR-01, FR-01, FR-05 |
| Automation | `tests/team/e2e/member3-24I-3061/uc05.spec.ts` |

## Preconditions
| ID | Precondition |
|---|---|
| PRE-1 | Actor logged in with `STOCK_PURCHASE` and `STOCK_CONSUME`. |
| PRE-2 | Seed: *SQE Flour Jar* has `enable_tare_weight_handling = 1`, `tare_weight = 200`, unit Gram, net stock **1000 g** (so the full container weighs 1200 g). |

## Postconditions
| ID | Postcondition (success) |
|---|---|
| POST-1 | Purchase: new entry and booking of **gross − 200 − 1000** g; consume: booking of **1200 − gross** g (or the entered amount with *Consume exact amount*). |
| POST-2 | `stock_amount` = 1000 ± posted amount. |
| POST-3 | Page shows the tare hint, a fixed (disabled) unit and the computed amount in the toast. |

**Failure postcondition:** stock 1000 g, only the seed booking exists.

## Main success flow (UC-05-MAIN — purchase by weighing)
1. Actor opens **Purchase** and selects *SQE Flour Jar*.
2. System shows "Tare weight handling enabled – please weigh the whole container…", fixes the unit to Gram and sets the minimum to 1200 (tare + stock).
3. Actor weighs the refilled jar and enters **1500**; presses **OK**.
4. System posts 1500 − 200 − 1000 = **300 g** and shows "Added 300 Grams of SQE Flour Jar to stock".
5. Stock 1300 g; bookings +1000 (seed), +300.

## Alternative flows
| ID | Branches at | Flow | Expected result |
|---|---|---|---|
| UC-05-ALT1 | step 1 (Consume page) | Actor weighs the jar after use: **900** g. | 1200 − 900 = 300 g consumed; "Removed 300 Grams…"; stock 700. |
| UC-05-ALT2 | ALT1 step | Actor ticks **Consume exact amount** and enters **250** (net). | Tare hint hidden; 250 g consumed; stock 750. |
| UC-05-ALT3 | ALT1 step | Actor weighs the **empty** jar: gross = tare = **200** (BR-03 boundary, `≥ tare` allowed). | Whole 1000 g consumed; stock 0; no entries. |

## Exception flows
| ID | Branches at | Flow | Expected result |
|---|---|---|---|
| UC-05-EXC1 | step 3 | Purchase gross **1100** < tare + stock. | Field invalid ("This cannot be lower than 1,200…"); no request; unchanged. |
| UC-05-EXC2 | step 3 | Purchase gross **1200** = tare + stock (BR-03 says gross must be **>** tare + stock). | Server rejects with 400 and stock is unchanged ✔, but **D-UC-02**: the page accepts the value (`min` is inclusive) and then shows **no message at all**. Test marked `test.fail()`. |
| UC-05-EXC3 | ALT1 step | Consume gross **150** < tare 200. | Field invalid ("… between 200 and 1,200 …"); no request; unchanged. |
| UC-05-EXC4 | ALT1 step | Consume gross **1300** > tare + stock. | Field invalid (max 1,200); no request; unchanged. |

## BR-03 decision table (as exercised)
| Tare handling | Page | Exact flag | Gross | Rule | Result | Test |
|---|---|---|---|---|---|---|
| on | purchase | – | 1500 | > tare + stock | post 300 | MAIN |
| on | purchase | – | 1200 | = tare + stock | reject (server) | EXC2 |
| on | purchase | – | 1100 | < tare + stock | reject (client) | EXC1 |
| on | consume | off | 900 | tare ≤ gross ≤ tare + stock | post −300 | ALT1 |
| on | consume | off | 200 | = tare | post −1000 | ALT3 |
| on | consume | off | 150 | < tare | reject | EXC3 |
| on | consume | off | 1300 | > tare + stock | reject | EXC4 |
| on | consume | on | 250 | net amount | post −250 | ALT2 |
| off | any | – | – | normal amount handling | UC-01 / UC-03 | – |
