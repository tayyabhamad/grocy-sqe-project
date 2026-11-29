# SE3002 Software Quality Engineering: Final Project Report

## Automated testing of an open-source MIS: Grocy (Stock module: Purchase and Consume)

| | |
|---|---|
| Section | **B** |
| Group | **23I-0053** (Tayyab Hamad), **24P-3039**, **24I-3061** |
| Submission files | `Project_23I-0053_24P-3039_24I-3061_B.pdf` / `.zip` |
| Public repository | https://github.com/tayyabhamad/grocy-sqe-project |
| System under test | Grocy 4.7.1, https://github.com/grocy/grocy, MIT licence |
| Baseline commit | `146f73af47fe65f806b6eea0ac5f3bee7cb62cb5`, kept unmodified as the first commit of our repository |
| Date | 2026-11-29 |

## Area ownership

| Member | Area (examined in the viva) | Use cases |
|---|---|---|
| 23I-0053 | (1) Static analysis (SonarQube), white-box unit testing (MCC, MC/DC), mutation analysis, CI quality gate | UC-01 Receive purchased stock, UC-02 Undo a stock booking |
| 24P-3039 | (2) API and integration testing, OpenAPI specification and automated test-data generation | UC-03 Consume stock, UC-04 Consume with location, specific entry or spoiled flag |
| 24I-3061 | (3) Usability and accessibility, defensive security, performance and recovery | UC-05 Tare-weight weigh-in, UC-06 Role-restricted stock handling |
| All | Test management: plan, estimation, risk register, exit criteria, traceability, defects, progress, completion | |

## Headline results

| Activity | Result |
|---|---|
| SonarQube (baseline) | 26,286 ncloc, complexity 4,467, duplication 13.6 %, 15 bugs, 3 vulnerabilities, 31 smells; maintainability A, reliability E, security C |
| White-box unit | 121 PHPUnit tests; 100 % line and branch coverage of the in-scope business-logic methods; hand CFG of `UndoBooking` V(G) = 22 = SonarQube |
| Mutation | Infection with 4 custom business-rule operators. MSI rose from 92.94 % to 97.06 % after analysing all 24 survivors; 97.17 % after the fix |
| API and integration | 365 generated-data-driven tests; every API coverage criterion at 100 % except documented status codes (26/28) |
| Use cases | 6 use cases, 41 Playwright tests (main, alternative and exception flows) with postcondition read-back |
| Usability and accessibility | `/consume` fixed: Lighthouse accessibility 54 → 100, axe violations 11 rules / 44 elements → 0 |
| Security | 20 access decisions, 19 as expected; ZAP passive scan: 0 High, 4 Medium; dependency audit: 1 moderate advisory |
| Performance and recovery | k6 p95 13 ms (1 VU) and 59–320 ms (5 VUs), all within limits; recovery test exposes non-atomic writes |
| CI | GitHub Actions gate (unit, coverage, mutation, SonarQube, E2E). Blocked PR #1; documented fix PR #2 (red before the fix, green after) |
| Defects | 36 unique defects (2 S1, 11 S2, 15 S3, 8 S4) as GitHub Issues #3–#38; DEF-01 fixed and verified |
| Decision | **HOLD (No-go).** S1 defect DEF-02 is open. RC-1 not met (100 % / 100 % coverage, but 5 open S1/S2 defects on BR-01/BR-04). RC-2 partly met (p95 320 ms ≤ 1000 ms target, 0 % failures; stock invariant under load not measured). RC-3 not met (19/20 access decisions as expected). See the completion report |

## Contents

1. Scope and test basis
2. Setup and reproducibility
3. Static analysis and cyclomatic complexity
4. Test management: plan, estimation, risk register, exit criteria, traceability
5. White-box unit testing, MCC and MC/DC, mutation, CI quality gate
6. API and integration testing; OpenAPI and test-data generation
7. Use-case specification and automation
8. Usability and accessibility
9. Defensive security
10. Performance and recovery
11. Defect management: log, root-cause analysis, Pareto
12. Monitoring: progress report, GQM, completion report and the release decision
13. AI-use record

Every number in this report comes from a tool run. The raw output is in `docs/sqe/evidence/` in the repository, or in the linked GitHub Actions runs.
