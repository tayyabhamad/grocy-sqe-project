# Test effort estimation — three-point (PERT)

| Item | Value |
|---|---|
| Version | 1.1 — 2026-11-29: actuals filled after CP-3 (estimate values unchanged from 1.0) |
| Unit | person-hours (ph) |
| Method | Three-point estimate per work-breakdown task; PERT expected value and standard deviation; rolled up per area |
| Used by | [test-plan.md §9](test-plan.md#9-schedule) (schedule, de-scope order), [risk-register.md](risk-register.md) PJ-01 |
| Actuals | Filled after CP-3 from the commit times and the coordinator's session timeline. **The actuals are elapsed wall-clock hours of the AI coding agent per area, not person-hours**: the work was done by Claude Code with six parallel sub-agents ([ai-use-record.md](../ai-use-record.md)). Human effort (Member 1's approvals and decisions) was ≈ 20 min = 0.33 ph. The follow-up tasks (TM.4, R.2 final run, R.3) had not started |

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
| 0.1 | Test basis: system, W1/W2, FR/BR, roles, assumptions | Day | All | 0.50 | 0.75 | 1.25 | 0.79 | 0.13 | 0.53 h jointly for 0.1–0.3 (13:45–14:17, incl. a 5-min kick-off; test basis committed 14:18) | see area 0 (§4.1) |
| 0.2 | Environment install + ENV-01 diagnosis/workaround | Day | M1 + coordinator | 0.50 | 1.00 | 3.00 | 1.25 | 0.42 | in 0.1 (≈ 13:50–14:17, incl. the ENV-01 diagnosis and the SQLite 3.53.4 DLL swap; test tooling committed 14:24) | see area 0 |
| 0.3 | Isolated instances, seed, golden-DB reset (`grocyctl.py`) | Day | M1 | 0.25 | 0.50 | 1.00 | 0.54 | 0.13 | in 0.1 | see area 0 |
| **1** | **Area 1 — static, white-box, mutation, CI (M1 23I-0053)** | | | | | | | | | |
| 1.1 | SonarQube analysis + issue triage | Day | M1 | 0.25 | 0.50 | 1.25 | 0.58 | 0.17 | 0.20 h (CI baseline 14:31–14:43); the tsconfig re-measurement is booked to 1.5 | −0.38 |
| 1.2 | White-box design: CFG, MCC/MC-DC tables for BR-01…BR-04 | Day | M1 | 0.50 | 0.75 | 1.50 | 0.83 | 0.17 | 1.02 h jointly for 1.2–1.4 (Area 1 agent, 61 min) | −2.11 for 1.2–1.4 (E 3.13), −67 % |
| 1.3 | PHPUnit 13 tests + Xdebug statement/branch coverage of the BRC | Day | M1 | 0.75 | 1.25 | 2.50 | 1.38 | 0.29 | in 1.2 | in 1.2 |
| 1.4 | Infection 0.35 + 2 custom mutators + survivor analysis | Day | M1 | 0.50 | 0.75 | 2.00 | 0.92 | 0.25 | in 1.2 (4 custom operators were built, not 2) | in 1.2 |
| 1.5 | CI quality gate (GitHub Actions, SonarQube service container) | Day | M1 | 0.25 | 0.50 | 1.50 | 0.63 | 0.21 | 0.65 h (integration 15:29–16:08: gate, Sonar re-measurement, blocked PR #1, fix PR #2 incl. the DEF-01 fix, merge) | +0.03 (+4 %) |
| 1.6 | UC-01, UC-02 in Playwright | Day | M1 | 0.25 | 0.50 | 1.00 | 0.54 | 0.13 | 0.53 h jointly for 1.6, 2.5 and 3.1 (one use-case agent, 32 min, all six UCs) | −1.09 for the three (E 1.63), −67 % |
| **2** | **Area 2 — API, integration, data generation (M2 24P-3039)** | | | | | | | | | |
| 2.1 | OpenAPI subset for the in-scope endpoints | Day | M2 | 0.25 | 0.50 | 0.75 | 0.50 | 0.08 | 0.75 h jointly for 2.1–2.4 (Area 2 agent, 45 min) | −2.21 for 2.1–2.4 (E 2.96), −75 % |
| 2.2 | EP/BVA test-data generator | Day | M2 | 0.25 | 0.50 | 1.00 | 0.54 | 0.13 | in 2.1 | in 2.1 |
| 2.3 | pytest functional API tests FR-01…FR-11 | Day | M2 | 0.50 | 1.00 | 2.00 | 1.08 | 0.25 | in 2.1 | in 2.1 |
| 2.4 | Integration and negative tests (W1→W2, 403, A-01, A-02 sequences, A-03 bodies) | Day | M2 | 0.50 | 0.75 | 1.50 | 0.83 | 0.17 | in 2.1 | in 2.1 |
| 2.5 | UC-03, UC-04 in Playwright | Day | M2 | 0.25 | 0.50 | 1.00 | 0.54 | 0.13 | in 1.6 | in 1.6 |
| **3** | **Area 3 — use cases, usability/a11y, security, performance (M3 24I-3061)** | | | | | | | | | |
| 3.1 | UC-05, UC-06 in Playwright | Day | M3 | 0.25 | 0.50 | 1.00 | 0.54 | 0.13 | in 1.6 | in 1.6 |
| 3.2 | Usability (task scenarios, Lighthouse) + axe-core; fix and retest one screen | Day | M3 | 0.50 | 1.00 | 1.75 | 1.04 | 0.21 | 0.75 h (usability/a11y agent, 45 min) | −0.29 (−28 %) |
| 3.3 | Security: access matrix, ZAP passive, `composer`/`yarn audit` | Day | M3 | 0.50 | 1.00 | 1.75 | 1.04 | 0.21 | 0.85 h jointly for 3.3–3.4 (security/performance agent, 51 min, incl. three ZAP attempts and three k6 attempts) | −1.32 for 3.3–3.4 (E 2.17), −61 % |
| 3.4 | Performance (k6, 5 VUs) + failure-and-recovery test | Day | M3 | 0.75 | 1.00 | 2.00 | 1.13 | 0.21 | in 3.3 | in 3.3 |
| **TM** | **Test management (shared)** | | | | | | | | | |
| TM.1 | Test plan, risk register, exit criteria, GQM | Day | Shared | 0.50 | 0.75 | 1.25 | 0.79 | 0.13 | 0.40 h (test-management agent, 24 min, committed 14:53); the same 24 min also produced this estimate (part of TM.2) and the defect process (part of TM.3) | not computed: the 24 min span three tasks |
| TM.2 | Estimation and progress control (progress reports #1, #2) | Day | Coordinator | 0.25 | 0.50 | 0.75 | 0.50 | 0.08 | estimate: in TM.1. Progress control: the three checkpoints plus [progress-report.md](progress-report.md), written after CP-3 and not timed | not computable |
| TM.3 | Defect management: logging, triage, RCA/CAPA, Pareto | Day | Shared | 0.25 | 0.50 | 1.00 | 0.54 | 0.13 | logging: inside each area agent's time. Consolidation (defect log, RCA, Pareto, traceability): a separate agent step, not timed | not computable |
| TM.4 | Teammates' verification and commit of own area (3 sessions, F1) | FU | Each member | 1.50 | 2.25 | 4.50 | 2.50 | 0.50 | not started (F1 after this session; the Area 2/3 work is still uncommitted) | — |
| **R** | **Reporting** | | | | | | | | | |
| R.1 | Completion report draft (S5) | Day | Coordinator | 0.25 | 0.50 | 1.00 | 0.54 | 0.13 | done after CP-3 ([completion-report.md](completion-report.md)); not timed when written | — |
| R.2 | Final run, fill-in of placeholders, report finalisation (F2) | FU | Coordinator | 0.25 | 0.50 | 1.00 | 0.54 | 0.13 | placeholders filled in the same step as R.1; the final run on the submission commit has not started | — |
| R.3 | Viva preparation and knowledge transfer (F3) | FU | All | 0.50 | 1.00 | 2.00 | 1.08 | 0.25 | not started (F3) | — |

Values are rounded to 2 decimals. Sums below use the unrounded values, so a column may differ
by 0.01 from the sum of its rounded rows.

## 4. Totals, ranges and capacity check

### 4.1 Per area

| Area | O | M | P | E | SD √ΣSD² | ΣSD (pessimistic) | E ± 2 SD | Actual | Variance | Variance % |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 Shared foundation | 1.25 | 2.25 | 5.25 | 2.58 | 0.45 | 0.67 | 1.68–3.49 | 0.53 | −2.05 | −79 % |
| 1 Area 1 (M1) | 2.50 | 4.25 | 9.75 | 4.88 | 0.51 | 1.21 | 3.85–5.90 | 1.87 for 1.1–1.5 (1.6 is in the UC row) | −2.46 against E 4.33 for 1.1–1.5 | −57 % |
| 2 Area 2 (M2) | 1.75 | 3.25 | 6.25 | 3.50 | 0.36 | 0.75 | 2.78–4.22 | 0.75 for 2.1–2.4 (2.5 in the UC row) | −2.21 against E 2.96 | −75 % |
| 3 Area 3 (M3) | 2.00 | 3.50 | 6.50 | 3.75 | 0.38 | 0.75 | 2.99–4.51 | 1.60 for 3.2–3.4 (3.1 in the UC row) | −1.61 against E 3.21 | −50 % |
| UC 1.6 + 2.5 + 3.1 (one agent) | 0.75 | 1.50 | 3.00 | 1.63 | 0.22 | 0.38 | 1.19–2.06 | 0.53 | −1.09 | −67 % |
| TM Test management | 2.50 | 4.00 | 7.50 | 4.33 | 0.54 | 0.83 | 3.26–5.41 | ≥ 0.40 for the working day (consolidation not timed); TM.4 not started | not computable | — |
| R Reporting | 1.00 | 2.00 | 4.00 | 2.17 | 0.31 | 0.50 | 1.55–2.78 | not timed (R.1); R.2 final run and R.3 not started | not computable | — |
| **Total project** | **11.00** | **19.25** | **39.25** | **21.21** | **1.06** | **4.71** | **19.09–23.33** | **Working day: 5.68 timed agent-hours** (lower bound) over **2.42 h elapsed** (13:45–16:10); human ≈ 0.33 ph. Follow-up: not started | Working day: −11.40 agent-h against E 17.08 ph; human −16.75 ph. Total: not computable until the follow-up is done | −67 % (agent-h); −98 % (human ph) |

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
| Actual effort, working day | **5.68 agent wall-clock hours** timed (a lower bound: the defect consolidation and the reports are not timed), over **2.42 h elapsed** (13:45–16:10), because the six area agents ran in parallel. **Human effort ≈ 0.33 ph** (Member 1: ≈ 20 min of approvals and decisions). These are not person-hours of testing work |
| Actual effort, follow-up | **Not measured yet**: TM.4, the F2 final run and R.3 happen after this session |
| Total actual vs E (21.21 ph) | **Not computable yet** (follow-up missing). Working day only: 5.68 agent-h against 17.08 ph = −11.40 (−67 %); human 0.33 ph against 17.08 ph = −16.75 (−98 %) |
| Total actual within E ± 2 SD (19.09–23.33)? | **No.** The working-day actual alone is far below the lower bound, and the unit differs |
| De-scope steps applied | **None.** No control point was behind, so the trigger (> 30 min behind) never fired. Some planned measurements were done differently or not at all, but for another reason: the plan was written in parallel with the area work. They are recorded as deviations (test-plan v1.1), not as de-scoping |
| Largest variance (task, cause) | **1.2–1.4 white-box design, PHPUnit and mutation: −2.11 h (−67 %)**. In 61 min the agent wrote and ran 118 default tests plus 5 known-defect tests, then analysed 24 surviving mutants. Its time went into the tool runs (PHPUnit with Xdebug path coverage; Infection ≈ 5 min per run), not into writing. Largest share: area 0 (−79 %), where the ENV-01 diagnosis (P = 3 h) fitted into a 27-min window together with the whole install. **The only task near its estimate is 1.5 CI (+4 %)**: it is bound by GitHub runner and SonarQube container time, which an agent cannot compress |
| Lesson for the next estimate | For AI-assisted work, estimate two quantities separately. (a) **Machine time**, which is dominated by tool and CI runs: Infection, k6 steady states, ZAP, Lighthouse, GitHub Actions. (b) **Human time to review, run and understand the output**, which the agent does not shorten. (b) is now the critical path: TM.4 and R.3 (E 3.58 ph) are untouched, and PJ-04 (viva knowledge transfer) rises to Very high. Re-estimate (b) at F1 with the same PERT method |

### 5.1 Why the variance is so large, and what it does and does not mean

The estimate and the actuals measure different things, so the percentages show the scale of the difference.
They do not show whether the estimate was accurate.

1. **Different unit.** E is the effort of three students working by hand (person-hours). The actual is the
   elapsed time of an AI coding agent (Claude Code). It wrote the tests, scripts and documents at machine speed,
   ran the tools itself, and needed ≈ 20 min of decisions from Member 1. One agent-hour is not one person-hour.
2. **Parallelism.** Six area agents ran at the same time (≈ 14:45–15:45). The 5.68 timed agent-hours
   therefore fit into 2.42 h of elapsed time. The elapsed time is set by the longest agent (Area 1, 61 min) plus
   the serial parts before and after it (set-up 32 min, Sonar baseline 12 min, integration 39 min).
3. **The size drivers lost their effect.** Tool familiarity (wide O–P on 1.4, 1.5, 3.3, 3.4), the known ENV-01
   blocker (P = 3 h on 0.2) and Playwright selector instability were the main reasons for the spread in §2.
   They cost the agent minutes, not hours.
4. **What did not speed up was machine time.** The one task on its estimate, 1.5 CI (+4 %), is bound by GitHub
   runners and the SonarQube service container. Inside the areas, the agents' time went mostly into tool runs:
   Infection (≈ 5 min per run), the k6 runs of 70 s each plus the repeats, three ZAP attempts and the Lighthouse
   audits. The estimate excluded "waiting for CI queues", but the actual includes the CI runs.
5. **The human part is still open, and the estimate is still valid for it.** TM.4 (teammates' verification and
   commits, E 2.50 ph) and R.3 (viva preparation, E 1.08 ph) are about the members' own understanding and
   accounts, and the agent cannot do them for them. They have not started. The day's small actual effort
   therefore moves work into the follow-up: the members must now learn work they did not do (PJ-04).
6. **No hidden scope cut.** The low actual is not explained by skipped work. The de-scope order was never used.
   The planned items that were not executed are listed as deviations ([test-plan.md §16](test-plan.md#16-change-log)
   v1.1, [completion-report.md §4](completion-report.md#4-deviations-from-the-plan)).

**How actuals are collected.** The plan expected each member to record start and end times per WBS task at
every control point, and the coordinator to sum them at F2. On the day, the work was done by agents, so the
actuals above were taken from the commit times in the repository and from the coordinator's session timeline
(start and end of each agent). Tasks that one agent did together are booked together, and are not split by
guesswork. For F1–F3, each member records their own start and end times, as originally planned. Work outside
the WBS goes to a new row "X — unplanned" with its cause, so it shows up as variance and is not hidden in
another task.

## 6. Change log

| Version | Date | Change | By |
|---|---|---|---|
| 1.0 | 2026-11-29 | Initial three-point estimate, roll-up and capacity check | Test management (shared) |
| 1.1 | 2026-11-29, after CP-3 | Actuals and variance filled (agent wall-clock per area, human effort separately); UC tasks reported as one row; §5 completed; §5.1 explains the variance | Coordinator (AI agent for M1 23I-0053) |
