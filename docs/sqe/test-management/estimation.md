# Test effort estimation — three-point (PERT)

| Item | Value |
|---|---|
| Version | 1.0 — 2026-11-29 (before execution) |
| Unit | person-hours (ph) |
| Method | Three-point estimate per work-breakdown task; PERT expected value and standard deviation; rolled up per area |
| Used by | [test-plan.md §9](test-plan.md#9-schedule) (schedule, de-scope order), [risk-register.md](risk-register.md) PJ-01 |
| Actuals | Filled by the coordinator at F2 from the session log. Until then every actual is a placeholder |

## 1. Formulas

* Expected effort per task: **E = (O + 4M + P) / 6**
* Standard deviation per task: **SD = (P − O) / 6**
* Area or total: E adds up. SD is combined as **√(Σ SDᵢ²)**, which assumes the tasks' errors are
  independent. The plain sum **Σ SDᵢ** is also given as a pessimistic bound, for the case where
  the errors move together (e.g. one environment problem slows every task).
* Ranges: E ± 1 SD ≈ 68 %, E ± 2 SD ≈ 95 % (normal approximation of the summed beta distributions).
* Variance (actuals): **Variance = Actual − E**, **Variance % = (Actual − E) / E × 100**.

## 2. Estimation basis

The estimates are expert judgement of the area owners, broken down by task (wideband-Delphi style:
each owner proposed O/M/P for their area and the team discussed outliers in S0). They are
anchored on these size drivers and assumptions:

| Driver | Size | Effect on estimates |
|---|---|---|
| Requirements and rules | 11 FR + 4 BR = 15 items to trace | Sets the minimum number of API/E2E checks |
| White-box target (BRC) | 3 methods, ≈ 180 physical lines (L114–180, L367–421, L1487–1546), 5 compound PHP decisions (L148, L157, L1494, L1511, L1523; the largest, BR-02 L157, has 4 conditions) plus the SQL predicate at L1505 | Drives 1.2/1.3. The freezer-flag constant needs process isolation (+P) |
| API surface | 10 in-scope endpoints, 2 roles + unauthenticated + invalid key | Drives 2.3/2.4 and the 40-cell access matrix in 3.3 |
| Use cases | 6 (2 per member), each with main/alternative/exception flows | ≈ 0.5 h each with Playwright for an experienced member; P covers selector instability in the jQuery/Bootstrap widgets |
| UI screens for accessibility | 3 (`/purchase`, `/consume`, `/stockjournal`), one fix-and-retest | Drives 3.2 |
| Tool familiarity | PHPUnit, pytest and Playwright are familiar from course labs; Infection, k6, ZAP and SonarQube in CI are new | Wider O–P spread on 1.4, 1.5, 3.3, 3.4 |
| Known blocker | ENV-01 (SQLite 3.54.1) was hit during set-up | Task 0.2 has the widest spread (P = 3 h) |
| Time box | One working day, 5–6 h window, 3 members | Capacity 15–18 ph in the day (§4) |
| Excluded | Learning the course theory, waiting for CI queues, the viva itself | — |

## 3. Work breakdown with three-point estimates

Abbreviations: Day = done in the working day; FU = follow-up after the day (test-plan §9.2).

| WBS | Task | Phase | Owner | O | M | P | E | SD | Actual | Variance (A − E) |
|---|---|---|---|---|---|---|---|---|---|---|
| **0** | **Shared foundation** | | | | | | | | | |
| 0.1 | Test basis: system, W1/W2, FR/BR, roles, assumptions | Day | All | 0.50 | 0.75 | 1.25 | 0.79 | 0.13 | «TBD: actual» | «TBD» |
| 0.2 | Environment install + ENV-01 diagnosis/workaround | Day | M1 + coordinator | 0.50 | 1.00 | 3.00 | 1.25 | 0.42 | «TBD: actual» | «TBD» |
| 0.3 | Isolated instances, seed, golden-DB reset (`grocyctl.py`) | Day | M1 | 0.25 | 0.50 | 1.00 | 0.54 | 0.13 | «TBD: actual» | «TBD» |
| **1** | **Area 1 — static, white-box, mutation, CI (M1 23I-0053)** | | | | | | | | | |
| 1.1 | SonarQube analysis + issue triage | Day | M1 | 0.25 | 0.50 | 1.25 | 0.58 | 0.17 | «TBD: actual» | «TBD» |
| 1.2 | White-box design: CFG, MCC/MC-DC tables for BR-01…BR-04 | Day | M1 | 0.50 | 0.75 | 1.50 | 0.83 | 0.17 | «TBD: actual» | «TBD» |
| 1.3 | PHPUnit 13 tests + Xdebug statement/branch coverage of the BRC | Day | M1 | 0.75 | 1.25 | 2.50 | 1.38 | 0.29 | «TBD: actual» | «TBD» |
| 1.4 | Infection 0.35 + 2 custom mutators + survivor analysis | Day | M1 | 0.50 | 0.75 | 2.00 | 0.92 | 0.25 | «TBD: actual» | «TBD» |
| 1.5 | CI quality gate (GitHub Actions, SonarQube service container) | Day | M1 | 0.25 | 0.50 | 1.50 | 0.63 | 0.21 | «TBD: actual» | «TBD» |
| 1.6 | UC-01, UC-02 in Playwright | Day | M1 | 0.25 | 0.50 | 1.00 | 0.54 | 0.13 | «TBD: actual» | «TBD» |
| **2** | **Area 2 — API, integration, data generation (M2 24P-3039)** | | | | | | | | | |
| 2.1 | OpenAPI subset for the in-scope endpoints | Day | M2 | 0.25 | 0.50 | 0.75 | 0.50 | 0.08 | «TBD: actual» | «TBD» |
| 2.2 | EP/BVA test-data generator | Day | M2 | 0.25 | 0.50 | 1.00 | 0.54 | 0.13 | «TBD: actual» | «TBD» |
| 2.3 | pytest functional API tests FR-01…FR-11 | Day | M2 | 0.50 | 1.00 | 2.00 | 1.08 | 0.25 | «TBD: actual» | «TBD» |
| 2.4 | Integration and negative tests (W1→W2, 403, A-01, A-02 sequences, A-03 bodies) | Day | M2 | 0.50 | 0.75 | 1.50 | 0.83 | 0.17 | «TBD: actual» | «TBD» |
| 2.5 | UC-03, UC-04 in Playwright | Day | M2 | 0.25 | 0.50 | 1.00 | 0.54 | 0.13 | «TBD: actual» | «TBD» |
| **3** | **Area 3 — use cases, usability/a11y, security, performance (M3 24I-3061)** | | | | | | | | | |
| 3.1 | UC-05, UC-06 in Playwright | Day | M3 | 0.25 | 0.50 | 1.00 | 0.54 | 0.13 | «TBD: actual» | «TBD» |
| 3.2 | Usability (task scenarios, Lighthouse) + axe-core; fix and retest one screen | Day | M3 | 0.50 | 1.00 | 1.75 | 1.04 | 0.21 | «TBD: actual» | «TBD» |
| 3.3 | Security: access matrix, ZAP passive, `composer`/`yarn audit` | Day | M3 | 0.50 | 1.00 | 1.75 | 1.04 | 0.21 | «TBD: actual» | «TBD» |
| 3.4 | Performance (k6, 5 VUs) + failure-and-recovery test | Day | M3 | 0.75 | 1.00 | 2.00 | 1.13 | 0.21 | «TBD: actual» | «TBD» |
| **TM** | **Test management (shared)** | | | | | | | | | |
| TM.1 | Test plan, risk register, exit criteria, GQM | Day | Shared | 0.50 | 0.75 | 1.25 | 0.79 | 0.13 | «TBD: actual» | «TBD» |
| TM.2 | Estimation and progress control (progress reports #1, #2) | Day | Coordinator | 0.25 | 0.50 | 0.75 | 0.50 | 0.08 | «TBD: actual» | «TBD» |
| TM.3 | Defect management: logging, triage, RCA/CAPA, Pareto | Day | Shared | 0.25 | 0.50 | 1.00 | 0.54 | 0.13 | «TBD: actual» | «TBD» |
| TM.4 | Teammates' verification and commit of own area (3 sessions, F1) | FU | Each member | 1.50 | 2.25 | 4.50 | 2.50 | 0.50 | «TBD: actual» | «TBD» |
| **R** | **Reporting** | | | | | | | | | |
| R.1 | Completion report draft (S5) | Day | Coordinator | 0.25 | 0.50 | 1.00 | 0.54 | 0.13 | «TBD: actual» | «TBD» |
| R.2 | Final run, fill-in of placeholders, report finalisation (F2) | FU | Coordinator | 0.25 | 0.50 | 1.00 | 0.54 | 0.13 | «TBD: actual» | «TBD» |
| R.3 | Viva preparation and knowledge transfer (F3) | FU | All | 0.50 | 1.00 | 2.00 | 1.08 | 0.25 | «TBD: actual» | «TBD» |

Values are rounded to 2 decimals. Sums below use the unrounded values, so a column may differ
by 0.01 from the sum of its rounded rows.

## 4. Totals, ranges and capacity check

### 4.1 Per area

| Area | O | M | P | E | SD √ΣSD² | ΣSD (pessimistic) | E ± 2 SD | Actual | Variance | Variance % |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 Shared foundation | 1.25 | 2.25 | 5.25 | 2.58 | 0.45 | 0.67 | 1.68–3.49 | «TBD: actual» | «TBD» | «TBD» |
| 1 Area 1 (M1) | 2.50 | 4.25 | 9.75 | 4.88 | 0.51 | 1.21 | 3.85–5.90 | «TBD: actual» | «TBD» | «TBD» |
| 2 Area 2 (M2) | 1.75 | 3.25 | 6.25 | 3.50 | 0.36 | 0.75 | 2.78–4.22 | «TBD: actual» | «TBD» | «TBD» |
| 3 Area 3 (M3) | 2.00 | 3.50 | 6.50 | 3.75 | 0.38 | 0.75 | 2.99–4.51 | «TBD: actual» | «TBD» | «TBD» |
| TM Test management | 2.50 | 4.00 | 7.50 | 4.33 | 0.54 | 0.83 | 3.26–5.41 | «TBD: actual» | «TBD» | «TBD» |
| R Reporting | 1.00 | 2.00 | 4.00 | 2.17 | 0.31 | 0.50 | 1.55–2.78 | «TBD: actual» | «TBD» | «TBD» |
| **Total project** | **11.00** | **19.25** | **39.25** | **21.21** | **1.06** | **4.71** | **19.09–23.33** | «TBD: actual» | «TBD» | «TBD» |

### 4.2 By phase

| Phase | Tasks | O | M | P | E | SD √ΣSD² | ΣSD |
|---|---|---|---|---|---|---|---|
| Working day | 0.x, 1.x, 2.x, 3.x, TM.1–TM.3, R.1 | 8.75 | 15.50 | 31.75 | **17.08** | 0.89 | 3.83 |
| Follow-up | TM.4, R.2, R.3 | 2.25 | 3.75 | 7.50 | **4.13** | 0.57 | 0.88 |

### 4.3 Capacity check for the working day

The capacity is 3 members × the 5–6 h window = **15–18 ph**. The day estimate is E = 17.08 ph.

| Window | Capacity | P(day work ≤ capacity), independent (SD 0.89) | Pessimistic (SD 3.83) | Consequence |
|---|---|---|---|---|
| 6 h | 18 ph | Φ((18 − 17.08)/0.89) = Φ(1.03) ≈ **85 %** | Φ(0.24) ≈ **59 %** | Plan fits with moderate confidence; control points decide |
| 5 h | 15 ph | Φ(−2.34) ≈ **1 %** | Φ(−0.54) ≈ **29 %** | About 2 ph must be cut: de-scope steps 1–4 of [test-plan §9.3](test-plan.md#93-de-scope-order-time-box-contingency) |

What follows from the numbers:
1. The full project (21.2 ph) cannot fit in the window. Viva prep, the final fill-in and the
   teammates' commit sessions (4.1 ph) are **planned** follow-up work, not overrun.
2. Even the day scope runs close to capacity. That is why PJ-01 is a High risk (L4 × I4) and why
   the de-scope order is agreed before the day starts.
3. The largest uncertainties are 0.2 (environment, SD 0.42), TM.4 (teammates' availability,
   SD 0.50) and 1.3/1.4 (white-box and mutation, SD 0.29/0.25). These are the tasks to watch at
   CP2 and CP3.

## 5. Actuals and variance (to be completed at F2)

| Measure | Value |
|---|---|
| Actual effort, working day | «TBD: from session log» ph |
| Actual effort, follow-up | «TBD: from session log» ph |
| Total actual vs E (21.21 ph) | «TBD» ph, «TBD» % |
| Total actual within E ± 2 SD (19.09–23.33)? | «TBD: yes/no» |
| De-scope steps applied | «TBD: none / steps …» |
| Largest variance (task, cause) | «TBD» |
| Lesson for the next estimate | «TBD» |

**How actuals are collected.** At every control point, each member records start/end times per
WBS task in the progress report ([template](progress-report-template.md) §2). The coordinator sums
them at F2. Time spent on work outside the WBS is booked to a new row "X — unplanned" with a cause,
so it shows up as variance and is not hidden in another task.

## 6. Change log

| Version | Date | Change | By |
|---|---|---|---|
| 1.0 | 2026-11-29 | Initial three-point estimate, roll-up and capacity check | Test management (shared) |
| «TBD» | «TBD» | Actuals and variance filled | Coordinator |
