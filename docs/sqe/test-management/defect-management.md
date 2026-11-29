# Defect management process

| Item | Value |
|---|---|
| Version | 1.1 — 2026-11-29: CAPA register (§8) and Pareto table (§9) filled after CP-3. Process rules unchanged |
| Tracker | GitHub Issues of the project repository, one issue per defect (one root cause) |
| Applies to | Product defects in Grocy (in-scope code and anything W1/W2 reach), environment defects (e.g. ENV-01), and defects in our own test assets |
| Metrics fed | Defect density, reopen rate, defects per technique ([gqm.md](gqm.md) M1.3, M4.1, M4.4); EC-1b ([exit-criteria.md](exit-criteria.md)) |

## 1. Labels

### 1.1 Type, severity, priority

| Label | Meaning |
|---|---|
| `type:defect` | The product or environment deviates from the test basis, the API spec or an accepted assumption (A-01…A-03) |
| `type:test-defect` | Our test, oracle, data or script is wrong. Excluded from defect density, counted for process improvement |
| `severity:S1` **Critical** | The shared record is silently corrupted (stock and journal disagree, stock created or lost), **or** stock changes without permission, **or** W1/W2 is blocked with no workaround. Example: a confirmed A-02 (undo leaves stock 0 with active journal −4) |
| `severity:S2` **Major** | A business rule or FR is violated but a workaround exists; **or** a security weakness without a direct data change (stack traces and paths in error bodies, A-03); **or** an accessibility barrier that stops keyboard or screen-reader users finishing a W1/W2 task. Examples: wrong default due date (BR-02); duplicate booking on retry (A-01); silent partial consume with `stock_entry_id` (CR-01) |
| `severity:S3` **Minor** | Wrong or misleading behaviour in a secondary aspect with an easy workaround; a moderate accessibility issue; a performance target missed by a small margin. Example: the rejection message says "unopened" although opened stock counts (CR-08) |
| `severity:S4` **Trivial** | Cosmetic: layout, wording, a minor axe finding, a typo |
| `priority:P1` | Decide and act **before the final run**. It blocks an exit criterion or sits on a Very-high/High risk. Fix now if the triage rules allow; otherwise get an explicit deferral decision |
| `priority:P2` | Fix within the project if time remains after all P1s; otherwise defer with a documented workaround |
| `priority:P3` | Record only. Candidate for the upstream backlog. The team does not file upstream issues without agreement |

Severity describes the **effect**. Priority describes the **urgency for this project**. They are
set independently: an S2 can be P1 when it blocks EC-1, and an S1 found after F2 is still S1.

### 1.2 Status and resolution

The GitHub open/closed state is authoritative. Status labels refine the open states. `status:closed`
is also applied on close, so label filters work.

| Label | Meaning |
|---|---|
| `status:new` | Logged with the template; not yet triaged |
| `status:triaged` | Severity, priority, category and decision set (§3) |
| `status:in-progress` | Someone is fixing it (assignee set) |
| `status:fixed` | Fix and regression test committed (`Fixes #n` in the commit message) |
| `status:verified` | Retest passed on a freshly reset instance, by someone other than the fixer for S1/S2 |
| `status:closed` | Closed with a resolution label |
| `status:reopened` | Failed verification, or recurred in a later run |
| `resolution:fixed` · `resolution:deferred` · `resolution:wont-fix` · `resolution:not-a-defect` · `resolution:duplicate` | Outcome. A **deferred** defect stays **open** (status `triaged`) so it stays visible as residual risk |

### 1.3 Category and trace labels

| Label | Use for | Typical risks |
|---|---|---|
| `cat:validation` | Input accepted or rejected wrongly; limits; type juggling | PR-01, PR-13 |
| `cat:authorisation` | Permission checks, role matrix | PR-06 |
| `cat:data-integrity` | Stock and journal inconsistent; wrong amounts; duplicate or partial bookings | PR-03, PR-04, PR-05, PR-08, PR-09 |
| `cat:business-logic` | Wrong rule outcome without an integrity loss (e.g. due date) | PR-02 |
| `cat:information-disclosure` | Internals in responses (traces, paths, versions) | PR-07 |
| `cat:usability` | Misleading messages, confusing flows | PR-10 |
| `cat:accessibility` | WCAG violations (axe impact recorded in the body) | PR-10 |
| `cat:performance` | Latency or throughput thresholds | PR-11 |
| `cat:reliability` | Behaviour after a crash or storage failure | PR-09 |
| `cat:dependency` | Vulnerable or outdated third-party package | PR-12 |
| `cat:environment` | Platform or tool version faults (ENV-01). Reported separately from product density | PR-14 |
| `rule:BR-01` … `rule:BR-04` | Business rule affected (EC-1b query) | — |
| `area:1` · `area:2` · `area:3` | Area that found it | — |

The FR, UC, PR and CR identifiers go into the issue body fields (§5), not into labels. This keeps
the label set small.

Label set-up commands, for the coordinator to run once. They are listed here and not executed as
part of this document:

```bash
for s in S1 S2 S3 S4; do gh label create "severity:$s" --color B60205; done
for p in P1 P2 P3; do gh label create "priority:$p" --color D93F0B; done
for st in new triaged in-progress fixed verified closed reopened; do gh label create "status:$st" --color 0E8A16; done
for r in fixed deferred wont-fix not-a-defect duplicate; do gh label create "resolution:$r" --color C5DEF5; done
for c in validation authorisation data-integrity business-logic information-disclosure usability accessibility performance reliability dependency environment; do gh label create "cat:$c" --color 5319E7; done
for b in BR-01 BR-02 BR-03 BR-04; do gh label create "rule:$b" --color FBCA04; done
for a in 1 2 3; do gh label create "area:$a" --color BFD4F2; done
gh label create "type:defect" --color D73A4A; gh label create "type:test-defect" --color E4E669
```

## 2. Life-cycle

```mermaid
stateDiagram-v2
    state "In progress" as InProgress
    [*] --> New : logged with template
    New --> Triaged : severity, priority, category, decision set
    New --> Closed : not a defect or duplicate
    Triaged --> InProgress : decision fix now
    Triaged --> Triaged : decision defer (stays open, residual risk)
    Triaged --> Closed : decision wont-fix (rationale recorded)
    InProgress --> Fixed : fix and regression test committed
    Fixed --> Verified : retest passes on reset instance
    Fixed --> Reopened : retest fails
    Verified --> Closed : resolution fixed
    Closed --> Reopened : recurs in a later run
    Reopened --> InProgress : re-assigned
    Closed --> [*]
```

Time targets for the working day:

| Step | Target |
|---|---|
| Log after observing | ≤ 10 min, with evidence attached |
| Triage | S1 immediately; others ≤ 30 min, or at the next control point at the latest |
| Verify after `status:fixed` | In the same or the next session (S4/S5) |

## 3. Triage decision rules

The area owner proposes the triage. For S1/S2 a second member confirms it (four-eyes rule). Apply
the first matching row:

| # | Condition | Decision | Labels |
|---|---|---|---|
| 1 | Behaviour matches the test basis, the OpenAPI spec or an accepted assumption; or the test/oracle is wrong | **Not a defect** (log a `type:test-defect` if a test fix is needed) | `resolution:not-a-defect` |
| 2 | Same root cause as an existing issue | **Duplicate**; link it and add the evidence there | `resolution:duplicate` |
| 3 | Caused by the platform or a tool version (`cat:environment`) | **Fix the environment** (CAPA, §8), not the product; report separately | `cat:environment` |
| 4 | S1; **or** S2 on a Very-high/High risk where the fix is local (≤ 30 min, one method or config line) and a regression test is feasible | **Fix now**, P1 | `priority:P1` |
| 5 | S2/S3 whose fix needs an upstream design change (e.g. idempotency keys for A-01, transaction wrapping across services for CR-04) or will not fit the time box | **Defer**: document a workaround and a residual-risk entry in the risk register | `resolution:deferred`, P2/P3 |
| 6 | S2/S3 local fix, but on a Medium/Low risk | **Fix if time remains** after all P1s, otherwise defer as in row 5 | P2 |
| 7 | S4 outside the W1/W2 screens, or behaviour explicitly accepted by all three members | **Won't fix**, with the reason | `resolution:wont-fix` |

Rules for fixing upstream Grocy code:
* Make the smallest change that removes the cause, in its own commit referencing the issue.
  The regression test stays in the suite.
* The original behaviour stays reproducible on the baseline commit `146f73a`, so the report can
  show both before and after.
* A fix never changes a test's expected result to match the product. Only a confirmed test defect
  (row 1) changes a test.

## 4. Verification and closure

1. Reset the instance (`grocyctl.py reset <name>`).
2. Run the test that exposed the defect, then the suite of the affected area.
3. For `cat:data-integrity`, also check the reconciliation invariant ([risk-register.md §4](risk-register.md)).
4. Record the commit SHA and the test id in the issue, set `status:verified`, then close with
   `resolution:fixed`.
5. If it fails: `status:reopened`, with the new evidence. This counts in the reopen rate (M4.1).

## 5. Defect report template

To be added by the coordinator as `.github/ISSUE_TEMPLATE/sqe-defect.md`. It is kept here until then.

```markdown
**Title:** [Area n][FR-xx/BR-xx] <observable symptom, not the suspected cause>

| Field | Value |
|---|---|
| Found by (level / technique / test id) | e.g. API / BVA / test_consume_amount_above_stock |
| Linked risk / CR / assumption | PR-nn / CR-nn / A-nn |
| Requirement / use case | FR-xx, BR-xx, UC-xx |
| Environment | instance + port, commit SHA, PHP version, `sqlite_version()`, OS / CI |
| Preconditions | reset done? seed version, extra data created |
| Reproducibility | always / intermittent (n of m) |
| Location (if known) | file:line |
| Severity / Priority / Category | set at triage |

**Steps to reproduce**
1. …

**Expected result** (with source: FR/BR id, OpenAPI path, assumption)

**Actual result**

**Evidence** (response body trimmed to the relevant part, screenshot or Playwright trace, k6/ZAP/axe extract)

**Workaround** (if any)
```

Name the role, not the key, in steps ("manager API key"). The seeded keys are throw-away test
values, but there is no reason to copy them into issues.

## 6. Root-cause analysis (RCA)

**When:** every S1 and S2, every reopened defect, and any category that the Pareto analysis (§9)
puts in the vital few.

**Method:**
1. **5 Whys.** Ask "why?" from the symptom until the answer is a cause the team can change
   (process, design or environment). Mark each answer **fact** (with evidence) or **hypothesis**
   (with how it will be checked).
2. **Ishikawa (fishbone).** Check the 6 categories below so that no contributing cause is
   overlooked. Each defect gets one **primary** cause category; this is the second Pareto
   dimension.

| Category | Prompts for this project |
|---|---|
| **Method** | Missing technique for the risk level; review skipped; requirement interpreted differently; no smoke before a long run |
| **Machine / Environment** | PHP/SQLite/OS versions; single-process built-in server; ports; CI runner image; Docker service start-up |
| **Material / Data** | Seed data; golden DB; generated EP/BVA data; date-dependent values; uniqid-based ids |
| **Man / People** | Misunderstood business rule; time pressure; unfamiliar tool (Infection, k6, ZAP, Sonar) |
| **Measurement** | Wrong oracle or assertion; coverage filter excluding lines; flaky timing; retries hiding failures |
| **Mother nature / Requirements** | Spec silent or ambiguous (A-01…A-03); upstream design decision; undocumented supported versions |

### 6.1 RCA record template

| Field | Value |
|---|---|
| RCA id / issue | RCA-nn / #n |
| Problem statement | what, where, when, how much (observable) |
| 5 Whys | Why 1 … Why 5, each marked fact/hypothesis |
| Fishbone | contributing causes per category |
| Root cause (primary category) | … |
| Linked CAPA | CAPA-nn |

### 6.2 Worked example: ENV-01 (environment defect)

**Problem.** On Windows, `grocyctl.py up` fails during migration: migration 0210 and later product
inserts abort with "VIEWs and/or subqueries nested too deep".

| Why | Answer | Fact / hypothesis |
|---|---|---|
| 1. Why did the instance not come up? | Migration 0210 and product inserts fail with the SQLite error above | Fact (observed during set-up) |
| 2. Why does SQLite raise it? | The PHP 8.5.13 Windows build links SQLite 3.54.1. With SQLite 3.53.4 the same migration and inserts succeed | Fact (DLL swap fixes it, `01-setup.md`) |
| 3. Why is Grocy sensitive to the version? | Grocy derives the stock state through views built on views, so one statement reaches a deep nesting level that 3.54.1 rejects | **Hypothesis H1**: check the view definitions of migration 0210 |
| 4. Why did we meet it only at set-up time? | Our set-up checked the PHP version and extensions, but not the version of libraries linked into PHP. Grocy has no upstream test suite that would run migrations on new SQLite versions | Fact (set-up checklist; test basis §7). Whether Grocy documents a supported SQLite range is **hypothesis H2** |
| 5. Why was there no check? | The environment checklist was never meant to cover linked library versions: no version gate before the migration | **Root cause (Method)** |

```mermaid
flowchart LR
    M["Method: no version gate for linked libraries, no migration smoke before seeding"] --> E
    MA["Machine / Environment: PHP 8.5.13 Windows bundles SQLite 3.54.1, CI uses distro SQLite"] --> E
    D["Material / Data: deeply nested stock views in migration 0210 (H1)"] --> E
    P["Man / People: assumed the bundled library is compatible, each member sets up afresh"] --> E
    ME["Measurement: SQLite version not logged in run reports"] --> E
    R["Mother nature / Requirements: supported SQLite range not documented (H2)"] --> E
    E(("ENV-01: migration 0210 fails"))
```

## 7. CAPA — corrective and preventive actions

### 7.1 Template

| Field | Content |
|---|---|
| CAPA id | CAPA-nn |
| Linked defect(s) / RCA | #n / RCA-nn |
| Problem statement | from the RCA |
| Root cause | from the RCA (primary category) |
| Containment (immediate) | What stops the damage now (workaround, suspend a suite) |
| Corrective action | Removes the cause of **this** defect |
| Preventive action | Stops recurrence here and similar defects elsewhere |
| Owner / due | member / session or date |
| Effectiveness check | How and when we confirm the action worked (a measurable check) |
| Status | proposed / in progress / done / verified effective |

## 8. CAPA register

| Field | CAPA-01 (ENV-01) |
|---|---|
| Linked | ENV-01 = DEF-06 (the GitHub issue number is in the "Issue" column of [defect-log.md](../defects/defect-log.md)), RCA §6.2, risk PR-14 |
| Containment | Replace `php\libsqlite3.dll` with `sqlite3.dll` 3.53.4 on Windows: **done** (`01-setup.md`) |
| Corrective | Pin SQLite 3.53.4 in the prerequisites and document the swap: **done** (`01-setup.md`, Prerequisites table) |
| Preventive (proposed) | (1) `grocyctl.py up` prints `sqlite_version()` and stops with a clear message on a known-bad version before migrating. (2) Every run report and CI log records `sqlite_version()`. (3) The F1 commit checklist checks the version (test-plan §9.2) |
| Owner / due | M1 / before the teammates' fresh set-ups in F1 (no date fixed at the time of writing) |
| Effectiveness check | Each teammate's fresh set-up in F1 reaches a seeded instance on the first attempt, or stops with the guard's message instead of a migration error; the CI log shows the version |
| Status | Containment and corrective done; preventive **proposed** |

| CAPA id | Linked | Containment | Corrective | Preventive | Owner / due | Effectiveness check | Status |
|---|---|---|---|---|---|---|---|
| CAPA-02 | DEF-01 (A-02), [RCA-01](../defects/rca.md), PR-04 | "Do not undo a purchase after part of it was consumed; use an inventory correction" (until the fix) | **Done.** `UndoBooking` counts every later active booking on an entry created by a purchase or a positive inventory correction as dependent; other types keep the upstream rule. Commit `186e453`, PR #2, merged 16:08 as `4640da8` | Proposed: a 1-switch state test "create → later booking → undo the creator" for every stock-creating type; a review rule for NULL comparisons in SQL predicates; a business-rule mutator kept on the guard; "stock = active journal" asserted after every state change | M1 (with M2) / done before CP-3 | CI red on the test commit (run 46255357440), green after the fix (runs 46255454680, 46255454682); UT-BR04-25, API-ST-04, API-XW-03 and UC-02-EXC3 pass; 0 reopens. **Pending:** the four-eyes confirmation by a member other than the fixer (F1) | Corrective done and verified by CI; preventive proposed |
| CAPA-03 | DEF-08 (CR-04), [RCA-02](../defects/rca.md), PR-09 | W1: undo the orphan purchase booking (verified). W2: no verified clean-up; after a 400 containing `SQLSTATE`, reconcile journal and stock before retrying | **Deferred** (triage rule 5): wrap all `stock_log` and `stock` writes of one booking in one DB transaction, and stop `CompactStockEntries` from opening a nested one | Proposed: every state-changing `StockService` method is one unit of work (review rule); the fault-injection recovery tests stay in CI; an idempotency key (DEF-07); generic error text (DEF-05); a periodic reconciliation check | M3 with M1 / deferred; needs the team's explicit acceptance (High risk) | The two `*_is_atomic_and_retry_is_clean` tests go from strict xfail to pass; 0 orphan bookings; EC-9(b) = 0 | Containment (W1 only) documented; corrective deferred |

## 9. Pareto analysis

**Purpose.** Find the few defect categories (and root-cause categories) that account for most
defects, and point CAPA effort at them.

**Method.**
1. Take all confirmed defects using the counting rules of [gqm.md §3.1](gqm.md#31-what-counts-as-a-defect-n_def).
   Environment defects are shown as their own bar.
2. Classify each by its `cat:` label (dimension A) and by its RCA primary cause category
   (dimension B, if an RCA was done).
3. Count per class. Also compute a **severity-weighted** count with weights S1 = 10, S2 = 5,
   S3 = 2, S4 = 1, so that many trivial findings do not hide one critical defect.
4. Sort descending. Compute the percentage and the cumulative percentage.
5. The **vital few** are the smallest set of classes whose cumulative percentage reaches ≥ 80 %.
   These get an RCA and a CAPA if they do not have one yet.
6. Chart: bars per class plus a cumulative line (spreadsheet, or Mermaid `xychart-beta`) in the
   completion report.

| Rank | Category | Count | % | Cumulative % | Weighted count | Weighted % | Vital few? |
|---|---|---|---|---|---|---|---|
| 1 | accessibility | 7 | 19.4 % | 19.4 % | 20 | 17.7 % | yes |
| 2 | data-integrity | 6 | 16.7 % | 36.1 % | 37 | 32.7 % | yes |
| 3 | validation | 6 | 16.7 % | 52.8 % | 18 | 15.9 % | yes |
| 4 | usability | 5 | 13.9 % | 66.7 % | 11 | 9.7 % | yes |
| 5 | api-design | 5 | 13.9 % | **80.6 %** | 7 | 6.2 % | yes |
| 6 | information-disclosure | 3 | 8.3 % | 88.9 % | 7 | 6.2 % | no |
| 7 | authorisation | 2 | 5.6 % | 94.4 % | 3 | 2.7 % | no |
| 8 | reliability | 1 | 2.8 % | 97.2 % | 5 | 4.4 % | no |
| 9 | environment (ENV-01, own bar) | 1 | 2.8 % | 100.0 % | 5 | 4.4 % | no |
| — | performance, dependency | 0 | 0 % | — | 0 | 0 % | — |
| **Total** | | **36** | 100 % | | **113** | 100 % | |

Weights S1 = 10, S2 = 5, S3 = 2, S4 = 1 (this section). Category `api-design` is not in the §1.3 label list; the
consolidation used it for response-format and contract defects (DEF-24, -26, -34, -35, -36). With the weights, the
vital few are the same five categories (cumulative 82.3 %), but data-integrity leads with 32.7 %. The full
analysis, charts and interpretation (also with weights 4/3/2/1) are in [pareto.md](../defects/pareto.md); the RCA
primary cause of all three RCAs so far (ENV-01, RCA-01, RCA-02) is **Method**.

Data extraction (read-only):

```bash
gh issue list --state all --label type:defect --limit 500 --json number,labels \
  --jq '[.[] | .labels[].name | select(startswith("cat:"))] | group_by(.) | map({cat: .[0], n: length}) | sort_by(-.n)'
```

## 10. Change log

| Version | Date | Change | By |
|---|---|---|---|
| 1.0 | 2026-11-29 | Labels, life-cycle, triage rules, template, RCA/CAPA (CAPA-01 for ENV-01), Pareto method | Test management (shared) |
| 1.1 | 2026-11-29, after CP-3 | CAPA-01 owner and link completed; CAPA-02 (DEF-01, done) and CAPA-03 (DEF-08, deferred) added from rca.md; Pareto table filled from the consolidated log (process weights 10/5/2/1) | Coordinator (AI agent for M1 23I-0053) |
