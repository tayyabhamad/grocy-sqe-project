# Regeneration demo — two spec constraints changed → regenerate → diff → rerun

Goal: show that the API tests are driven by the spec. When a constraint changes, the data changes, and the tests change
with it, without editing any test code.

## The single command (repeatable live, with any changed spec)

```bash
tests/team/api/.venv/Scripts/python tests/team/api/tools/regen_demo.py \
    --spec tests/team/api/openapi/demo/stock-workflows.changed.openapi.yaml \
    --out  docs/sqe/evidence/area2/regeneration/demo
```

It (1) generates data from the baseline spec and from the changed spec, (2) writes the case-level diff
(`diff.md`, `diff.json`), the text diffs (`spec.diff`, `test_data.diff`) and both data files, (3) runs **only the
generated-data tests** against the changed data (JUnit, HTML, console log, coverage), and (4) writes `summary.md`
listing every red test with the reason the runner recorded. The committed baseline spec and
`generated/test_data.json` are never modified. Raw output of the run below: `docs/sqe/evidence/area2/regeneration/demo/`
(console: `../regen_demo-console.txt`).

## The two changes (`spec.diff`)

| # | Field | Baseline | Changed | Meaning |
|---|---|---|---|---|
| 1 | add `amount` | `exclusiveMinimum: 0` only | `+ maximum: 1000` | new business rule: at most 1000 units per purchase |
| 2 | add `price` | `minimum: 0` | `exclusiveMinimum: 0` | price 0 ("free goods") no longer allowed |

## Prediction (written before running, from the generator rules)

* Change 1 adds a limit, so it adds 3 BVA points (999.99 valid, 1000 valid, 1000.01 invalid) and the EP class
  "above-range" (1000 + 100·0.01 = 1001, invalid). The existing valid example 1e300 breaks the new maximum and is
  re-classified as invalid (its id changes from `…-V-VERY-LARGE-AMOUNT` to `…-I-VERY-LARGE-AMOUNT`). Grocy has no maximum,
  so **the 3 invalid cases fail** (200 instead of 400) and the 2 valid ones pass.
* Change 2 changes the limit kind, so the BVA ids change from `MIN-*` to `XMIN-*` and the "at" point (0) flips from
  valid to invalid. Grocy accepts price 0 and negative prices, so **XMIN-AT and XMIN-BELOW fail** and XMIN-ABOVE
  passes. The old MIN-BELOW case was an xfail for D-A2-04; its successor XMIN-BELOW has a new id that the defect
  register does not match, so it now shows as a plain failure.
* Expected: 5 failures, 3 new passing cases, everything else unchanged.

## Actual generated-data diff (`demo/diff.md`)

Cases: 246 → 250 (added 8, removed 4, changed 0)

| Change | Case id | Value | Valid | Expected status |
|---|---|---|---|---|
| added | API-EP-ADD-AMT-I-VERY-LARGE-AMOUNT | 1e+300 | False (violates maximum 1000) | 400 |
| added | API-EP-ADD-AMT-I-ABOVE-RANGE | 1001.0 | False | 400 |
| added | API-BVA-ADD-AMT-MAX-BELOW | 999.99 | True | 200 |
| added | API-BVA-ADD-AMT-MAX-AT | 1000.0 | True | 200 |
| added | API-BVA-ADD-AMT-MAX-ABOVE | 1000.01 | False | 400 |
| added | API-BVA-ADD-PRICE-XMIN-BELOW | −0.01 | False | 400 |
| added | API-BVA-ADD-PRICE-XMIN-AT | 0.0 | False | 400 |
| added | API-BVA-ADD-PRICE-XMIN-ABOVE | 0.01 | True | 200 |
| removed | API-EP-ADD-AMT-V-VERY-LARGE-AMOUNT | 1e+300 | True | 200 |
| removed | API-BVA-ADD-PRICE-MIN-BELOW | −0.01 | False | 400 |
| removed | API-BVA-ADD-PRICE-MIN-AT | 0.0 | True | 200 |
| removed | API-BVA-ADD-PRICE-MIN-ABOVE | 0.01 | True | 200 |

## Actual rerun (`demo/summary.md`, `demo/junit.xml`)

| | Baseline (final run, generated tests only) | Changed spec |
|---|---|---|
| tests | 247 | 251 |
| passed | 175 | 175 |
| xfailed (known defects) | 72 | 71 |
| **failed** | 0 | **5** |
| pytest exit code | 0 | 1 |

Red tests and why (reasons recorded by the runner, with the read-back):

| Test case | Why it fails |
|---|---|
| API-EP-ADD-AMT-I-VERY-LARGE-AMOUNT | 1e300 is now above the maximum, but Grocy books it (200, stock 0 → 1e300) |
| API-EP-ADD-AMT-I-ABOVE-RANGE | 1001 booked (200) — Grocy has no upper limit |
| API-BVA-ADD-AMT-MAX-ABOVE | 1000.01 booked (200) — the boundary is not implemented |
| API-BVA-ADD-PRICE-XMIN-BELOW | price −0.01 stored (200) — same root cause as D-A2-04, but the case id is new, so the register does not match it |
| API-BVA-ADD-PRICE-XMIN-AT | price 0 stored (200) — the new rule "price > 0" is not implemented |

Stayed green: API-BVA-ADD-AMT-MAX-BELOW (999.99), API-BVA-ADD-AMT-MAX-AT (1000), API-BVA-ADD-PRICE-XMIN-ABOVE (0.01).
The other 243 tests (242 unchanged cases plus the data-freshness check) kept exactly their baseline outcome. This was
checked by comparing `case-results.json` of both runs. The prediction matched exactly.

## How to read the result
* A red test after a spec change means **the implementation does not satisfy the new contract**. That would be
  correct behaviour for a test suite: the app has to change, or the spec change is rejected.
* A renamed case that hits an existing defect (XMIN-BELOW → D-A2-04) is handled by extending the pattern in
  `tests/team/api/known_defects.yaml` (e.g. `API-BVA-ADD-PRICE-*MIN-BELOW`). For the demo we deliberately did not, to
  show the effect.
* No test code was edited: `test_generated_cases.py` only parametrises over whatever JSON it is given (`SQE_TEST_DATA`).
