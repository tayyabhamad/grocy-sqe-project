# Viva guide — Area 3b Performance and recovery (Member 3, 24I-3061)

Full report: `docs/sqe/area3/performance.md`. Evidence: `docs/sqe/evidence/area3/performance/`.
Defect: `D-PERF-01` in `docs/sqe/defects/found-area3-secperf.md`.

## 1. What each artefact shows

| Artefact | What it shows | Where |
|---|---|---|
| Targets table | p95 limit + acceptable failure % per workload, written **before** the first run, with reasons | `area3/performance.md` §1.2 |
| `stock-read.js` | k6 script: ramp 10 s (excluded) + 60 s steady (measured, tag `phase:steady`), check on status + body, thresholds on the steady sub-metrics | `tests/team/performance/k6/` |
| `run_k6_runs.py` | runs R1–R4, resets `perf` before each, saves raw `--summary-export` + console, computes steady p95 / RPS / failure %, records environment and background load | `tests/team/performance/` |
| `results.md` + 4 × (`.summary.json`, `.console.txt`) | the real numbers of the 4 runs | `evidence/area3/performance/k6/` |
| `aborted-attempt-1/` | first attempt that crashed after R1 (runner print bug) — kept for honesty, not used | same folder |
| Recovery tests | storage failure in the middle of a purchase / consume, state inspection, restore, retry, final-state assertions | `tests/team/performance/recovery/` |
| `pytest-output.txt`, `junit.xml`, `w1_*/w2_*.json`, `runxfail-detail.txt` | test result + the persisted state before / during / after each scenario | `evidence/area3/performance/recovery/` |

## 2. Commands to demo

```bash
python -I tests/team/scripts/grocyctl.py up perf 18085          # start + seed (or reset) the perf instance
python -I tests/team/performance/run_k6_runs.py                  # all 4 runs (~5 min), or --only R3
../tools/k6.exe run -e VUS=5 -e P95_MS=1500 -e MAX_FAIL=0.01 tests/team/performance/k6/stock-read.js
python -m venv tests/team/performance/.venv && tests/team/performance/.venv/Scripts/python -m pip install -r tests/team/performance/requirements.txt
tests/team/performance/.venv/Scripts/python -m pytest tests/team/performance/recovery -v
tests/team/performance/.venv/Scripts/python -m pytest tests/team/performance/recovery -k atomic --runxfail   # shows the failing assertion
```

## 3. Key numbers (memorise)

| Run | VUs | RPS | p95 | Failures | Limit |
|---|---|---|---|---|---|
| R1 | 1 | 17.68 | 164.1 ms | 0 / 1061 | 500 ms, 0.1 % |
| R2 | 1 | 28.47 | 122.2 ms | 0 / 1708 | 500 ms, 0.1 % |
| R3 | 5 | 77.67 | 78.7 ms | 0 / 4660 | 1500 ms, 1 % |
| R4 | 5 | 29.92 | 645.1 ms | 0 / 1795 | 1500 ms, 1 % |

All PASS. Recovery: 3 passed, 2 xfailed (D-PERF-01). Lock test: waited 2.14 s, then 200, one booking.

## 4. How to explain the results

* **Why this operation?** `GET /api/stock/products/{id}` is called by both the purchase and the consume
  screen (purchase.js L26/L272, consume.js L42/L178/L329/L374) before the user can continue, and it reads the
  shared record. It is read-only for stock data, so four runs start from identical data. The write path is
  covered by the recovery test.
* **Why the limits?** 1 VU: interactive lookup, ~half of the 1 s "flow" limit because a screen calls it twice
  → 500 ms; any failure is a bug → 0.1 %. 5 VUs: single-process server queues requests, so ~3× budget
  (1500 ms, still < 2 s) and 1 % failures (time-outs under queueing would show up here).
* **Only the steady stage is measured**: every request is tagged `phase:ramp` or `phase:steady` by elapsed
  time; thresholds and our numbers use the `{phase:steady}` sub-metrics; the 10 s ramp is a warm-up.
* **Little's law check**: N = X·R → R3 5/77.67 = 64 ms vs measured mean 63.5 ms; R4 5/29.92 = 167 ms vs
  165.7 ms. This proves the numbers are internally consistent and that requests queue on one worker.
* **Why does 5 VUs have more RPS than 1 VU?** With 1 VU the single worker idles while the client handles
  the response and opens a new TCP connection (`Connection: close`); with 5 VUs those gaps overlap, so the
  worker stays busy (≈ 13 ms service time ⇒ ≈ 77 req/s capacity).
* **Why do the two runs differ (R3 vs R4)?** The PC was shared with other team suites; before R4 CPU load was
  77 % and 13 PHP processes ran (vs 35 % / 6 for R3). A single-process server amplifies contention: one slow
  request delays the whole queue. Same build, data and script — the difference is environmental; we report
  both runs and conclude only that the limits hold even in the worst run.
* **Recovery**: the test double is a fault-injecting SQLite trigger on `stock`; the booking row in `stock_log`
  is written first and stays committed, so the failure leaves an orphan booking; the retry is correct for the
  stock but duplicates the journal. Root cause: no transaction around the two writes. Fix: one DB
  transaction per booking (+ idempotency key).

## 5. Likely questions and answers

1. **Q: What is p95 and why not the average?** A: The response time that 95 % of requests are faster than.
   Averages hide the slow tail users feel; R4's average was 166 ms but p95 645 ms.
2. **Q: What is an "unexpected failure" here?** A: Any non-200, a body without `product.id == 1` and a numeric
   `stock_amount`, or a transport error/time-out. The read has no legitimate rejections, so every failure counts.
3. **Q: How did you make sure the ramp-up is not measured?** A: Requests are tagged by elapsed scenario time
   (`exec.scenario.startTime`); metrics and thresholds use `http_req_duration{phase:steady}` and the counter
   `steady_requests`; RPS = steady requests / 60 s. For 1 VU no request falls in the ramp (the VU starts when the ramp reaches 1).
4. **Q: Were all runs from the same starting data?** A: Yes — `grocyctl.py reset perf` restores the golden
   seeded DB before each run; the server process was started once for all runs.
5. **Q: Why is the PHP built-in server a problem?** A: It is single-process on Windows (no
   `PHP_CLI_SERVER_WORKERS`), closes every connection and is not meant for production; results describe this
   test setup, not a PHP-FPM deployment. We stated that as a threat to validity.
6. **Q: The two runs of the same workload differ by 8× in p95 — are the results valid?** A: They are real
   and both are within the limit. The variance is explained by recorded background load (77 % CPU, 13 PHP
   processes before R4). We do not average them away; we would repeat on an idle machine for a capacity claim.
7. **Q: Is 0 % failures suspicious?** A: No — read-only endpoint, 5 clients, 30 s timeout; the server queues
   rather than refuses. The raw `unexpected_failures{phase:steady}` counts (passes = 0) are in each `.summary.json`.
8. **Q: What did the recovery test simulate exactly?** A: The storage dependency failing between the two
   writes of a booking: a trigger aborts writes to `stock`, but the `stock_log` insert already succeeded. It
   mimics a disk/IO error mid-request without modifying Grocy's code.
9. **Q: What is the test double, in test-double vocabulary?** A: A *stub/saboteur* (fault injector): it
   replaces the dependency's normal answer with a failure. The second double (exclusive lock held by another
   connection) simulates a transient outage.
10. **Q: Why xfail(strict=True) and not just a failing test?** A: The test keeps asserting the *correct*
    expectation; strict means that if the defect is fixed the test XPASSes and the suite fails, forcing us to
    remove the marker. The companion `observed_behaviour` test documents what Grocy does now.
11. **Q: Is the final state after the retry correct?** A: The stock amount is (3 after purchase; 3 after
    consume), and there is one `stock` row — but the journal has two bookings for one business action, so the
    "no duplicate records" assertion fails: defect D-PERF-01.
12. **Q: How would you fix D-PERF-01?** A: Wrap `stock_log` + `stock` writes (and `CompactStockEntries`) of one
    booking in `beginTransaction()/commit()` with `rollBack()` on exception; optionally an idempotency key so
    a retried request is not booked twice (assumption A-01).
13. **Q: Can a user repair the damage today?** A: Yes, a manager (STOCK_EDIT) can undo the orphan booking;
    our observed test does it and shows journal and stock agree again (`w1_observed_cleanup.json`).
14. **Q: Why did the lock test pass?** A: PDO's SQLite driver waits up to 60 s (busy timeout); the lock was
    released after 2 s, the request took 2.14 s and produced exactly one booking.
15. **Q: Anything surprising in the performance code path?** A: Every authenticated GET also writes
    `api_keys.last_used` (ApiKeyService), so a "read" takes SQLite's write lock — an optimisation candidate.
