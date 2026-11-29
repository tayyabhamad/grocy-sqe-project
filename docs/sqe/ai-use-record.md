# AI-use record

The brief allows generative AI only if every output is checked and the use is disclosed (tool, purpose,
output, what was checked or changed) and the prompts are kept. This record covers the whole project.

## Tool

| Item | Value |
|---|---|
| Tool | Claude Code (desktop app), model Claude Opus 5.5 (Anthropic) |
| Mode | Agentic: the AI ran commands on the team's machine, wrote code and documents, ran the tools and the tests, and started parallel sub-agents, one per testing area |
| Period | 2026-11-29 (one intensive working session) |
| Prompts kept | The student's prompts are quoted below. The exact briefs the coordinating agent gave to its 8 sub-agents are in [`docs/sqe/ai-prompts/`](ai-prompts/). The full session transcript export (zip, with every tool call and output) is kept by Member 1 outside the public repository, because it contains local machine and account details. It can be shown in the viva |

## Student prompts (verbatim)

1. Member 1 (23I-0053) shared the project brief (PDF) and the section registration sheet, and wrote: *"take a look at this project documents. create new folder and do all of the things there only. well first look at this whole and tell me can you do all of this? other then demo? … also tell me how long it will take?"*
2. *"what? 20-30 hours? i have max of 5-6 hours"*
3. *"well make sure you do all of it. everyhting in it. and for my teammates work you have to tell me works they need to do at there time so that they can also do it."*
4. Answers to the AI's set-up questions: Member 1 owns Area 1; create the public GitHub repo; approve the tool downloads; use Grocy's Stock module with the Purchase and Consume workflows.

## Use by area

| Area / artefact | Purpose of AI use | AI output | How it was checked (by the AI) | Student check / change (fill in) |
|---|---|---|---|---|
| Coordination | split the work into 8 sub-agents (briefs in `docs/sqe/ai-prompts/`), integrate their output, re-run suites after changes | briefs, integration commits | every sub-agent result re-checked by running the suites (for example the full E2E, API, access-matrix and recovery suites after the fix) || Member 1 (23I-0053): chose Grocy and the Stock module with the Purchase and Consume workflows; decided the area split (Area 1 for himself, Area 2 for 24P-3039, Area 3 for 24I-3061); approved every tool download, the public repository and branch protection; approved each merge (PR #2, #39, #40, #41, #42) only after its CI checks were green; asked for a final completeness check before submission. |
| Set-up (`tests/team/scripts/`, `docs/sqe/01-setup.md`) | install toolchain, run Grocy, seed and reset scripts | scripts, docs | executed: Grocy migrated, seeded and reset; purchase 10 → consume 4 → consume 7 rejected, stock 6 || Member 1 (23I-0053): approved the toolchain installation; was informed of and accepted the SQLite 3.54.1 incompatibility (ENV-01) and the workaround (SQLite 3.53.4), as documented in 01-setup.md. |
| Test basis (`docs/sqe/00-test-basis.md`) | derive FR/BR/roles from the code and API docs | document | every rule cross-checked against `StockService.php` line numbers || Member 1 (23I-0053): confirmed the module (Stock) and the two workflows (Purchase, Consume) that the test basis is built on. |
| Area 1: unit, MCC/MC-DC, mutation, cyclomatic | write PHPUnit tests, coverage gate, Infection config, custom mutators, analysis docs | code and docs | runs of PHPUnit, Xdebug and Infection, raw logs in `docs/sqe/evidence/area1/` || Member 1 (23I-0053, owner): reviewed the results of the fix PR #2 for DEF-01: red after the regression test UT-BR04-25 (run 46255357440), green after the fix (run 46255454680), with the coverage and mutation gates passing. Rerunning PHPUnit and Infection locally and walking through mcdc.md / mutation.md is planned before the viva. |
| Area 1: CI and SonarQube | GitHub Actions workflows, SonarQube set-up and report scripts, branch protection, blocked PR #1, fix PR #2 | workflows and scripts | real GitHub Actions runs (links in `docs/sqe/area1/ci-quality-gate.md`). The AI corrected its own mistakes when CI showed them: the Sonar baseline was re-measured after a tsconfig difference, and the PR #1 description was rewritten after the real failure reason appeared || Member 1 (23I-0053, owner): approved branch protection with the required checks; reviewed the blocked PR #1 (kept open as evidence) and the SonarQube gate failure on PR #40 (python:S5863, fixed by Member 2) before approving the merges. |
| Area 2: OpenAPI, generator, API tests | spec, EP/BVA generator, pytest suite, regeneration demo | code and docs | pytest runs against a live instance, raw logs in `docs/sqe/evidence/area2/` | Member 2 (24P-3039): Ran the full pytest suite locally against Grocy instance on port 18081 (verified 279 passed, 86 xfailed); tested regen_demo.py; fixed SonarQube python:S5863 in test_duplicates_and_crossflow.py; reviewed OpenAPI spec, coverage criteria and viva guide. |
<<<<<<< HEAD
| Use cases UC-01…UC-06 and Playwright | use-case specifications and the automation of every flow | docs and code | Playwright runs, HTML report in `docs/sqe/evidence/e2e/` | Member 2 (24P-3039): Reviewed UC-03 (consume stock) and UC-04 (consume with options) specs and Playwright tests (uc03.spec.ts, uc04.spec.ts); verified both pass in CI. |
| Area 3: usability and accessibility | Playwright task and keyboard tests, Lighthouse and axe audits, one screen fix | code, reports, diff | before and after reports generated by the tools | |
| Area 3: security | access matrix tests, ZAP passive scan, controls review, dependency audit | code and reports | tool outputs in `docs/sqe/evidence/area3/security/` | |
| Area 3: performance and recovery | k6 script and runs, failure and recovery test | code and reports | k6 summary exports for the 4 runs | |
| Test management | test plan, estimation, risk register, exit criteria, GQM, defect process, progress and completion reports | documents | consistency with the test results || Member 1 (23I-0053): shared deliverable; accepted the test plan, risk register, exit criteria and the HOLD recommendation (open S1 DEF-02) as submitted. Not reviewed line by line. |
| Final report (PDF) | compile all documents and evidence | PDF | links and numbers checked against the evidence files || Member 1 (23I-0053): approved the final report and the submission package as built from main after all three members' pull requests were merged. |
=======
| Use cases UC-01…UC-06 and Playwright | use-case specifications and the automation of every flow | docs and code | Playwright runs, HTML report in `docs/sqe/evidence/e2e/` | Member 2 (24P-3039): Reviewed UC-03 (consume stock) and UC-04 (consume with options) specs and Playwright tests (uc03.spec.ts, uc04.spec.ts); verified both pass in CI. <br>Member 3 (24I-3061): Reviewed UC-05 (tare-weight weigh-in) and UC-06 (role-restricted stock handling) specs and Playwright tests (uc05.spec.ts, uc06.spec.ts); verified both pass in CI. |
| Area 3: usability and accessibility | Playwright task and keyboard tests, Lighthouse and axe audits, one screen fix | code, reports, diff | before and after reports generated by the tools | Member 3 (24I-3061): Ran Playwright usability keyboard tests (w1, w2) and verified findings (D-UX-01..05); checked Lighthouse a11y score improvement (54 -> 100) and axe violations 11 rules / 44 elements -> 0 on /consume after the screen fix. |
| Area 3: security | access matrix tests, ZAP passive scan, controls review, dependency audit | code and reports | tool outputs in `docs/sqe/evidence/area3/security/` | Member 3 (24I-3061): Verified the access matrix: 20 access decisions (9 allowed, 11 denied) for the manager and clerk roles plus the anonymous visitor, 19 as expected (29 Playwright checks passing); inspected the OWASP ZAP passive scan alerts and the dependency audit (composer audit, yarn audit, OSV.dev). |
| Area 3: performance and recovery | k6 script and runs, failure and recovery test | code and reports | k6 summary exports for the 4 runs | Member 3 (24I-3061): Evaluated k6 1-VU and 5-VU load runs (R1-R4); ran storage failure and recovery tests (3 passed, 2 expected xfail); verified data integrity and cleanup. |
| Test management | test plan, estimation, risk register, exit criteria, GQM, defect process, progress and completion reports | documents | consistency with the test results | |
| Final report (PDF) | compile all documents and evidence | PDF | links and numbers checked against the evidence files | |
>>>>>>> origin/main

## Integrity statement

* No evidence was invented or edited. Every number in the report comes from a tool run whose raw output is in `docs/sqe/evidence/`, or from a linked GitHub Actions run.
* The AI did not commit as the other members. Each member commits their own area from their own GitHub account (see the commit history).
* Each member must read, run and understand their area before the viva, and record what they checked or changed in the last column above.
