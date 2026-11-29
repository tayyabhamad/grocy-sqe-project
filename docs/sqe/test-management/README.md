# Test management — index

Test-management documents for the SE3002 final project. System under test: Grocy 4.7.1 stock
module, workflows W1 Purchase and W2 Consume (+ undo). They build on
[`../00-test-basis.md`](../00-test-basis.md) (requirements, rules, roles, assumptions) and
[`../01-setup.md`](../01-setup.md) (environment, seed, reset). Test management is shared by
23I-0053, 24P-3039 and 24I-3061. The coordinator role was held by the AI coding agent working for Member 1
([`../ai-use-record.md`](../ai-use-record.md)).

**Status (v1.1, 2026-11-29, after CP-3 at 16:10):**
* Execution of the working day is complete.
* **Release recommendation: HOLD (No-go)**, because of the open S1 DEF-02.
* RC-1 not met, RC-2 met for p95 and failures, RC-3 not met.
* Follow-up F1–F3 (teammates' commits, final run on the submission commit, viva preparation) still to come.

## Plan and control (written before execution, actuals filled after CP-3)

| Document | What it contains | State |
|---|---|---|
| [test-plan.md](test-plan.md) | IEEE-829-style plan: scope, test items and business-rule code (BRC), approach by risk level, test levels with tools and owners, roles, environment (incl. ENV-01), test data, hour-level schedule for the working day + follow-up (F1–F3), entry/exit/suspension/resumption criteria, deliverables, contingencies, **change log** | v1.1: change-log entry for what changed during execution; sign-off pending (F1) |
| [risk-register.md](risk-register.md) | 15 product + 5 project risks with L × I scoring, levels, technique and depth per level, owners, mitigations; code-reading evidence CR-01…CR-09; 5 × 5 matrix; reconciliation invariant | v1.1: residual risk per risk (§4), re-score table and matrix after testing (§6), PR-16 proposed |
| [estimation.md](estimation.md) | Three-point (PERT) estimate per task and area, totals and ranges, capacity check against the 5–6 h window | v1.1: actuals as AI-agent wall-clock hours, human effort ≈ 0.33 ph, variance and why it is large (§5.1) |
| [exit-criteria.md](exit-criteria.md) | EC-1…EC-9 with metric, target, method and tool; headline release criteria RC-1 (functional), RC-2 (performance), RC-3 (security); access matrix; go/no-go rule | v1.1: Actual and Met? per criterion, RC actual vs target (§1.1), decision No-go |
| [gqm.md](gqm.md) | Goals G1–G4, questions, exact formulas and data sources (requirements coverage, defect density with the KLOC rule, pass rate, coverage, MSI, reopen rate, NF metrics) | v1.1: all values filled; KLOC basis 1.585 (`StockService.php`) |
| [defect-management.md](defect-management.md) | GitHub Issues labels (S1–S4, P1–P3, status, resolution, category), life-cycle diagram, triage rules, report template, RCA (5 Whys + Ishikawa), CAPA template and register, Pareto method | v1.1: CAPA-01…03, Pareto table |
| [progress-report-template.md](progress-report-template.md) | Structure of a progress report: planned vs actual per area, control points, defects, GQM snapshot, risk update, control actions | template (unchanged) |

## Results (written after execution)

| Document | What it contains |
|---|---|
| [traceability.md](traceability.md) | Requirements traceability matrix FR-01…FR-11, BR-01…BR-04 → unit, API, E2E, NF tests, risks and defects; requirements coverage 15/15, fully passing 1/15; reverse view per suite |
| [progress-report.md](progress-report.md) | Progress report #1 against the plan, organised by the three checkpoints CP-1 14:45, CP-2 15:45, CP-3 16:10 (and why checkpoints rather than weeks): planned vs actual per area, control actions taken, defects, GQM snapshot with interpretation, risk update |
| [completion-report.md](completion-report.md) | Test completion report: tested / not tested, deviations, results per level, open defects, residual risk per risk ID, exit-criteria status, **release-or-hold recommendation** with the release criteria actual vs target |

Defects themselves are in [`../defects/`](../defects/): [defect-log.md](../defects/defect-log.md) (36 unique
DEFs), [rca.md](../defects/rca.md), [pareto.md](../defects/pareto.md).

**Key decisions in one place**

* Risk level sets the test depth; quality characteristic sets the technique family ([test-plan.md §4.2](test-plan.md#42-depth-by-risk-level)).
* The highest risk was PR-04: undo consistency (A-02, Very high, 25). A-02 was confirmed (DEF-01) and fixed through
  PR #2, but a second undo defect (DEF-02, S1) keeps PR-04 at 25.
* The release criteria were fixed before execution and **no target was changed** afterwards. Values that could
  not be measured are marked "not measured", with the reason.
* The day plan was 17.1 ph against 15–18 ph of capacity. The AI agent finished the working-day work in 2 h 25 min
  of elapsed time (5.68 timed agent-hours, ≈ 0.33 human ph). The human follow-up (teammates' commits, viva
  preparation; 3.6 ph estimated) has not started ([estimation.md §5](estimation.md#5-actuals-and-variance-to-be-completed-at-f2)).

Version 1.1 — 2026-11-29 (1.0 — 2026-11-29, before execution).
