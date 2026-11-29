# Pareto analysis of the consolidated defects

| Item | Value |
|---|---|
| Version | 1.0 — 2026-11-29 |
| Data | All 36 DEFs of [defect-log.md](defect-log.md) by their `cat:` label (dimension A of [defect-management.md §9](../test-management/defect-management.md)). The environment defect ENV-01 (DEF-06) is shown as its own bar, as §9 step 1 requires. The observation DEP-01 (not a defect) is not counted |
| Method | Count per category, sorted descending; percentage and cumulative percentage. The **vital few** are the smallest set of categories whose cumulative share reaches ≥ 80 %. Ties are broken by the severity-weighted count |
| Weights | Severity-weighted count with **S1 = 4, S2 = 3, S3 = 2, S4 = 1** (this analysis). defect-management.md §9 specifies 10 / 5 / 2 / 1; §3 shows that both weightings give the same vital few |
| Empty categories | `performance` (all k6 targets met) and `dependency` (DEP-01 triaged as not a defect) have 0 defects and are omitted from the charts |

## 1. Pareto by defect count

| Rank | Category | Count | % | Cumulative % | S1 / S2 / S3 / S4 | Vital few? |
|---|---|---|---|---|---|---|
| 1 | accessibility | 7 | 19.4 % | 19.4 % | 0 / 2 / 5 / 0 | yes |
| 2 | data-integrity | 6 | 16.7 % | 36.1 % | 2 / 3 / 1 / 0 | yes |
| 3 | validation | 6 | 16.7 % | 52.8 % | 0 / 2 / 4 / 0 | yes |
| 4 | usability | 5 | 13.9 % | 66.7 % | 0 / 1 / 2 / 2 | yes |
| 5 | api-design | 5 | 13.9 % | **80.6 %** | 0 / 0 / 2 / 3 | yes |
| 6 | information-disclosure | 3 | 8.3 % | 88.9 % | 0 / 1 / 0 / 2 | no |
| 7 | authorisation | 2 | 5.6 % | 94.4 % | 0 / 0 / 1 / 1 | no |
| 8 | reliability | 1 | 2.8 % | 97.2 % | 0 / 1 / 0 / 0 | no |
| 9 | environment | 1 | 2.8 % | 100.0 % | 0 / 1 / 0 / 0 | no |
| — | performance, dependency | 0 | 0 % | — | — | — |
| | **Total** | **36** | 100 % | | 2 / 11 / 15 / 8 | |

data-integrity and validation are tied at 6; data-integrity ranks first because its weighted count is higher (19 vs. 14).
Without the environment defect (35 product defects, the N_def of [gqm.md §3.1](../test-management/gqm.md)), the same
five categories reach 82.9 %.

Chart 1: bars are the counts. The line is the cumulative count, which on this axis is the cumulative percentage
scaled by 0.36 (36 = 100 %). The flat line marks 80 % (28.8 defects).

```mermaid
xychart-beta
    title "Defects by category, n = 36 (line = cumulative, 36 = 100 percent)"
    x-axis ["accessibility", "data-integrity", "validation", "usability", "api-design", "information-disclosure", "authorisation", "reliability", "environment"]
    y-axis "Defects" 0 --> 36
    bar [7, 6, 6, 5, 5, 3, 2, 1, 1]
    line [7, 13, 19, 24, 29, 32, 34, 35, 36]
    line [28.8, 28.8, 28.8, 28.8, 28.8, 28.8, 28.8, 28.8, 28.8]
```

Chart 2: the same data in percent. Bars show each category's share, the line shows the cumulative %, and the flat line marks 80 %.

```mermaid
xychart-beta
    title "Defects by category, percent of 36 (line = cumulative percent)"
    x-axis ["accessibility", "data-integrity", "validation", "usability", "api-design", "information-disclosure", "authorisation", "reliability", "environment"]
    y-axis "Percent" 0 --> 100
    bar [19.4, 16.7, 16.7, 13.9, 13.9, 8.3, 5.6, 2.8, 2.8]
    line [19.4, 36.1, 52.8, 66.7, 80.6, 88.9, 94.4, 97.2, 100]
    line [80, 80, 80, 80, 80, 80, 80, 80, 80]
```

## 2. Pareto by severity-weighted count (S1 = 4, S2 = 3, S3 = 2, S4 = 1)

The weighting **changes the order**: data-integrity moves from rank 2 to rank 1, and accessibility drops to rank 2.

| Rank | Category | Count | Weighted | % of 79 | Cumulative % | Vital few? |
|---|---|---|---|---|---|---|
| 1 | data-integrity | 6 | 19 (2×4 + 3×3 + 1×2) | 24.1 % | 24.1 % | yes |
| 2 | accessibility | 7 | 16 (2×3 + 5×2) | 20.3 % | 44.3 % | yes |
| 3 | validation | 6 | 14 (2×3 + 4×2) | 17.7 % | 62.0 % | yes |
| 4 | usability | 5 | 9 (1×3 + 2×2 + 2×1) | 11.4 % | 73.4 % | yes |
| 5 | api-design | 5 | 7 (2×2 + 3×1) | 8.9 % | **82.3 %** | yes |
| 6 | information-disclosure | 3 | 5 (1×3 + 2×1) | 6.3 % | 88.6 % | no |
| 7 | authorisation | 2 | 3 (1×2 + 1×1) | 3.8 % | 92.4 % | no |
| 8 | reliability | 1 | 3 (1×3) | 3.8 % | 96.2 % | no |
| 9 | environment | 1 | 3 (1×3) | 3.8 % | 100.0 % | no |
| | **Total** | **36** | **79** | 100 % | | |

```mermaid
xychart-beta
    title "Severity-weighted defects by category, percent of 79 (line = cumulative percent)"
    x-axis ["data-integrity", "accessibility", "validation", "usability", "api-design", "information-disclosure", "authorisation", "reliability", "environment"]
    y-axis "Percent of weighted count" 0 --> 100
    bar [24.1, 20.3, 17.7, 11.4, 8.9, 6.3, 3.8, 3.8, 3.8]
    line [24.1, 44.3, 62.0, 73.4, 82.3, 88.6, 92.4, 96.2, 100]
    line [80, 80, 80, 80, 80, 80, 80, 80, 80]
```

### 2.1 Only the major defects (S1 + S2, n = 13)

| Category | S1 + S2 | % | Cumulative % | DEFs |
|---|---|---|---|---|
| data-integrity | 5 | 38.5 % | 38.5 % | DEF-01, DEF-02 (both S1), DEF-03, DEF-04, DEF-07 |
| accessibility | 2 | 15.4 % | 53.8 % | DEF-10, DEF-11 |
| validation | 2 | 15.4 % | 69.2 % | DEF-12, DEF-13 |
| information-disclosure | 1 | 7.7 % | 76.9 % | DEF-05 |
| usability | 1 | 7.7 % | 84.6 % | DEF-09 |
| reliability | 1 | 7.7 % | 92.3 % | DEF-08 |
| environment | 1 | 7.7 % | 100.0 % | DEF-06 |

## 3. Sensitivity check with the process weights (S1 = 10, S2 = 5, S3 = 2, S4 = 1)

data-integrity 37 (32.7 %), accessibility 20 (17.7 %; cumulative 50.4 %), validation 18 (15.9 %; 66.4 %),
usability 11 (9.7 %; 76.1 %), api-design 7 (6.2 %; **82.3 %**), then information-disclosure 7, reliability 5,
environment 5, authorisation 3 (total 113). The order of the first four categories and the vital few are the same
as with 4-3-2-1. The heavier S1 weight only widens data-integrity's lead (32.7 % vs. 24.1 %).

## 4. Interpretation

**No classic 80/20 by count.** The largest category holds only 19 % of the defects, and five of the nine non-empty
categories are needed to pass 80 %. The defects are spread out, not concentrated in one category. They do, however,
cluster in three **places in the code**, and each place matches one or two of the vital-few categories:

| Cluster | Categories | DEFs | Where the causes sit |
|---|---|---|---|
| Stock bookkeeping in the service layer | data-integrity + reliability | 7: DEF-01, -02, -03, -04, -07, -08, -25 | all in `services/StockService.php` (UndoBooking, CompactStockEntries, ConsumeProduct limit check and tare `abs()`, per-call `uniqid()`, no transaction, label-per-unit loop) |
| API input and response handling | validation + api-design | 11: DEF-12, -13, -21…-24, -26, -27, -34, -35, -36 | mostly `controllers/Api/StockApiController.php`, `BaseApiController.php`, `routes.php`, `BaseAuthMiddleware.php`; DEF-12 and DEF-27 are guards inside StockService |
| Shared UI components | accessibility + usability | 12: DEF-09…-11, -15…-20, -28, -32, -33 | shared layout and components (`views/layout/default.blade.php`, product picker, number picker, `public/js/grocy.js`) and the error callbacks in `purchase.js` / `consume.js` |

**Weighting shows where the risk is.** Most defects by count are accessibility and validation problems, but the
**most damaging** ones are in data integrity: both S1s, and 5 of the 13 major defects, corrupt or misreport the shared
record (stock vs. journal). This agrees with the risk register: PR-04 (Very high) and PR-03/PR-05/PR-08/PR-09 (High)
all turned into confirmed defects. Grocy's quality problem is therefore not one bad function. It has three systematic gaps:

1. **No guarded consistency between journal and stock.** Undo, compaction and partial writes each break the rule
   "stock = active journal", and nothing in Grocy checks it. *Improve:* make each booking one transaction (CAPA-03);
   fix the undo guard (CAPA-02, in progress) and the compaction-undo interaction (DEF-02); in tests, assert the
   reconciliation invariant after every state change, as the unit suite already does.
2. **No validation layer at the API boundary.** Types, ranges, references, key names, content-type parameters and
   unknown routes are each handled ad hoc (or not at all) in every action. *Improve:* one request-validation step
   against the OpenAPI contract (reject present-but-invalid fields with 400, catch `\Throwable`, one JSON error
   schema, `OPTIONS`-only catch-all). This targets the shared cause of the 11 validation/api-design DEFs, rather than
   patching them one by one.
3. **Accessibility and feedback built per screen, not per component.** Fixing the shared markup once removes the
   barrier from every screen: the `/consume` screen fix took axe from 11 violated rules to 0 on that screen, while the
   untouched screens stayed unchanged ([before-vs-after.md](../evidence/area3/usability/before-vs-after.md)).
   *Improve:* move that fix into the layout and components, and show the server's `error_message` in the error
   callbacks (DEF-15, DEF-16).

**Detection view (supporting M4.4).** API testing produced the most records (16 of 48) and the most defects that no
other area found (10). The automated accessibility audits found 8 defects unique to Area 3a. The white-box suite
found only 5 defects, but 4 of them are S1/S2 (DEF-01, -03, -04, -12; plus DEF-27). The E2E suite mostly confirmed
defects at UI level: 8 records, of which 2 were unique. Its value was that it showed the user-visible effect,
such as "Removed 3 Pieces" while only 2 were booked.

**RCA cause categories (dimension B).** There are only three RCAs so far: ENV-01 (defect-management.md §6.2) and
RCA-01 / RCA-02 ([rca.md](rca.md)). All three have the primary category **Method**, a missing check, test or design
rule rather than a people or tool problem. With n = 3 this is an indication, not a Pareto result.
