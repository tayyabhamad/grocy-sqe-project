# Test management — index

Test-management documents for the SE3002 final project. System under test: Grocy 4.7.1 stock
module, workflows W1 Purchase and W2 Consume (+ undo). They build on
[`../00-test-basis.md`](../00-test-basis.md) (requirements, rules, roles, assumptions) and
[`../01-setup.md`](../01-setup.md) (environment, seed, reset). Test management is shared by
23I-0053, 24P-3039 and 24I-3061.

| Document | What it contains | Fill-in at the end |
|---|---|---|
| [test-plan.md](test-plan.md) | IEEE-829-style plan: scope, test items and business-rule code (BRC), approach by risk level, test levels with tools and owners, roles, environment (incl. ENV-01), test data, hour-level schedule for the working day + follow-up (F1–F3), entry/exit/suspension/resumption criteria, deliverables, contingencies, **change log** | Change-log entries, sign-off |
| [risk-register.md](risk-register.md) | 15 product + 5 project risks with L × I scoring, levels, technique and depth per level, owners, mitigations, status; code-reading evidence CR-01…CR-09; 5 × 5 matrix; reconciliation invariant | Residual risk, re-scores |
| [estimation.md](estimation.md) | Three-point (PERT) estimate per task and area, totals and ranges, capacity check against the 5–6 h window | Actual effort, variance |
| [exit-criteria.md](exit-criteria.md) | EC-1…EC-9 with metric, target, method and tool; headline release criteria RC-1 (functional), RC-2 (performance), RC-3 (security); access matrix; go/no-go rule | Actual, Met? |
| [gqm.md](gqm.md) | Goals G1–G4, questions, exact formulas and data sources (requirements coverage, defect density with the KLOC rule, pass rate, coverage, MSI, reopen rate, NF metrics) | All values |
| [progress-report-template.md](progress-report-template.md) | Structure of progress reports #1–#3: planned vs actual per area, control points, defects, GQM snapshot, risk update, control actions | Copied and filled by the coordinator |
| [defect-management.md](defect-management.md) | GitHub Issues labels (S1–S4, P1–P3, status, resolution, category), life-cycle diagram, triage rules, report template, RCA (5 Whys + Ishikawa), CAPA template and CAPA-01 (ENV-01), Pareto method | Pareto table, further CAPAs |

**Key decisions in one place**

* Risk level sets the test depth; quality characteristic sets the technique family ([test-plan.md §4.2](test-plan.md#42-depth-by-risk-level)).
* The highest risk is PR-04: undo of a partly consumed purchase (A-02, Very high, 25). It is investigated first.
* Release criteria are fixed before execution. Placeholders `«TBD: …»` mark every value that depends on a test run.
* The day plan is 17.1 ph against 15–18 ph of capacity; 4.1 ph are planned follow-up work ([estimation.md §4](estimation.md#4-totals-ranges-and-capacity-check)).

Version 1.0 — 2026-11-29.
