# Test progress report — template

This is the **structure** of a progress report against [test-plan.md](test-plan.md). The
coordinator writes the actual reports by copying this file. Planned reports:

| Report | When | Covers |
|---|---|---|
| PR #1 | CP3, 04:30 (after execution run 1) | S0–S3 |
| PR #2 | End of the working day (after S5) | S4–S5, day totals |
| PR #3 | After F1/F2 (teammates' commits, final run) | Follow-up, final values |

Fill every field. Write "none" rather than leaving a field empty. Values come from the tools and
the issue tracker, never from memory.

---

## Test progress report #«n»

| Field | Value |
|---|---|
| Report no. / date / time | #«n» / «YYYY-MM-DD» / «hh:mm» (T0 + «h:mm») |
| Period covered | «sessions, e.g. S0–S3» |
| Plan version | SQE-TP-01 v«x.y» |
| Commit under test | `«sha»` (local) / `«sha»` (CI) |
| Environment | PHP «version», SQLite «`sqlite_version()`» local / «version» CI |
| Author | «coordinator» |
| **Overall status** | «Green / Amber / Red»: «one sentence why» |

Status rule: **Green** = on plan at this control point. **Amber** = behind by ≤ 30 min, or an exit
criterion is at risk. **Red** = behind by > 30 min, an S1 is open, or a suite is suspended.

### 1. Summary

* «3–5 bullet points: what was done, the most important finding, the biggest deviation, the decision needed»

### 2. Planned vs actual per area

| Area | Owner | Planned E to date (ph) | Actual to date (ph) | Variance (ph) | Tasks done / planned | Tests designed / planned | Executed / designed | Pass | Fail | Blocked | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 Shared foundation | All | «from estimation.md» | «» | «» | «»/3 | — | — | — | — | — | «G/A/R» |
| 1 Static, white-box, mutation, CI | M1 23I-0053 | «» | «» | «» | «»/6 | «» | «» | «» | «» | «» | «G/A/R» |
| 2 API, integration, data gen | M2 24P-3039 | «» | «» | «» | «»/5 | «» | «» | «» | «» | «» | «G/A/R» |
| 3 UC-05/06, usability/a11y, security, perf | M3 24I-3061 | «» | «» | «» | «»/4 | «» | «» | «» | «» | «» | «G/A/R» |
| TM Test management | Shared | «» | «» | «» | «»/4 | — | — | — | — | — | «G/A/R» |
| R Reporting | Coordinator | «» | «» | «» | «»/3 | — | — | — | — | — | «G/A/R» |
| **Total** | | «» | «» | «» | | «» | «» | «» | «» | «» | |

Use-case automation:

| UC | Owner | Planned by | Automated? | Last run result |
|---|---|---|---|---|
| UC-01 Receive purchased stock | M1 | S2 | «yes/no» | «pass/fail/—» |
| UC-02 Undo a stock booking | M1 | S2 | «» | «» |
| UC-03 Consume stock | M2 | S2 | «» | «» |
| UC-04 Consume with options | M2 | S2 | «» | «» |
| UC-05 Tare-weight weigh-in | M3 | S2 | «» | «» |
| UC-06 Role-restricted handling | M3 | S2 | «» | «» |

Control points:

| Control point | Planned (T0+) | Actual (T0+) | Met? | Note |
|---|---|---|---|---|
| CP1 entry criteria | 01:30 | «» | «» | «» |
| CP2 mid-point | 03:30 | «» | «» | «» |
| CP3 progress report #1 | 04:30 | «» | «» | «» |
| CP4 go/no-go final run | 05:15 | «» | «» | «» |

### 3. Defects

| Measure | S1 | S2 | S3 | S4 | Total |
|---|---|---|---|---|---|
| New this period | «» | «» | «» | «» | «» |
| Open (incl. deferred) | «» | «» | «» | «» | «» |
| Fixed, awaiting verification | «» | «» | «» | «» | «» |
| Verified / closed this period | «» | «» | «» | «» | «» |
| Reopened this period | «» | «» | «» | «» | «» |

Notable defects (S1/S2 and anything linked to PR-04, A-01, A-02, A-03, CR-xx):

| Issue | Title | Sev / Prio | Category | Risk | Triage decision | Status |
|---|---|---|---|---|---|---|
| #«n» | «» | «S? / P?» | «cat:…» | «PR-nn» | «fix now / defer / won't fix / not a defect» | «status:…» |

Assumption and code-review confirmations:

| Item | Confirmed / refuted / open | Evidence (test id, issue) |
|---|---|---|
| A-01 duplicate booking on retry | «» | «» |
| A-02 undo of a partly consumed purchase | «» | «» |
| A-03 error details in API errors | «» | «» |
| CR-01 … CR-09 | «one row each when the state changes» | «» |

### 4. GQM metric snapshot

Definitions in [gqm.md](gqm.md). Copy the table from gqm.md §4 and fill in this report's column.

| Metric | Target | This report | Previous | Trend |
|---|---|---|---|---|
| M1.1 Requirements coverage | 100 % | «» | «» | «↑/↓/=» |
| M1.3 Defect density | — | «» | «» | «» |
| M1.4 Test pass rate | reported | «» | «» | «» |
| M2.1 / M2.2 Stmt / branch coverage (BRC) | 100 % / 100 % | «» | «» | «» |
| M2.4 MSI (BRC) | ≥ 80 % | «» | «» | «» |
| M3.1 Access-matrix conformance | 100 % | «» | «» | «» |
| M3.3 / M3.4 p95 / failure rate | ≤ 1000 ms / < 1 % | «» | «» | «» |
| M3.6 Serious + critical axe violations | 0 | «» | «» | «» |
| M4.1 Reopen rate | < 10 % | «» | «» | «» |

Exit-criteria outlook:

| Criterion | On track? | Note |
|---|---|---|
| EC-1 (RC-1) | «yes / at risk / no» | «» |
| EC-2 | «» | «» |
| EC-3 (RC-2) | «» | «» |
| EC-4 | «» | «» |
| EC-5 (RC-3) | «» | «» |

### 5. Risk update

| Risk | Previous L × I = score (level) | New L × I = score (level) | Reason (defect, test result, mitigation) | Depth change |
|---|---|---|---|---|
| «PR-nn / PJ-nn» | «» | «» | «» | «e.g. H → VH: add 1-switch sequences» |

New risks: «ID, description, L, I, owner, or "none"». Closed risks: «ID, reason, or "none"».

### 6. Deviations and control actions

| # | Deviation (what differs from plan) | Impact | Control action | Owner | Due | Status |
|---|---|---|---|---|---|---|
| 1 | «e.g. Area 3 is 40 min behind at CP2» | «EC-3 at risk» | «de-scope step 2; move Lighthouse to F2» | «» | «» | «» |

Control-action catalogue (choose one, and name it in the table):

| Action | Use when |
|---|---|
| Re-prioritise by risk score | Lower-risk work is being done before higher-risk work |
| Apply de-scope step n (test-plan §9.3) | > 30 min behind at a control point |
| Re-assign a task between members | One track is blocked while another has slack |
| Move to follow-up (F1–F3) | The work is not needed for EC measurement on the day |
| Suspend / resume a suite (test-plan §12) | A suspension trigger fired, or the resumption condition holds |
| Raise a CAPA ([defect-management.md](defect-management.md) §8) | A defect cluster or an environment cause repeats |
| Change a target or criterion | **Only** with a plan change-log entry and all three members' agreement, never to make a failing result pass |

### 7. Plan for the next period

| Session | Planned work | Owner | Expected output |
|---|---|---|---|
| «S?/F?» | «» | «» | «» |

### 8. Decisions needed

* «decision, options, recommended option, by whom, by when, or "none"»

### 9. Changes to the plan (feed the test-plan change log)

| Change | Version it goes into |
|---|---|
| «» | «v1.x» |
