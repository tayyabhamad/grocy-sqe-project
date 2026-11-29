# Area 1 — Cyclomatic complexity by hand: `StockService::UndoBooking`

Owner: Member 1 (23I-0053). Function: `services/StockService.php` L1485–1668, `UndoBooking($bookingId, $skipCorrelatedBookings = false)`.
It implements **BR-04** (booking state Active → Undone, refusal for Undone bookings and for bookings with
subsequent dependent bookings) and **FR-09** for both workflows (undo of purchase = W1, undo of consume = W2).

Why this function: it is the single business-rule function shared by W1 and W2, it holds the A-02 suspected
defect (D-A1-01), and every one of its branches is reachable with synthetic fixtures (it is at 100 % line and
branch coverage, see `coverage.md`), so the basis paths below can each be mapped to a real test.

## 1. Control-flow graph

Convention: one node per basic block **and one node per simple condition** (compound conditions such as
`A || (B && C)` are expanded, because short-circuit evaluation gives each simple condition its own branch —
this is also how php-code-coverage/Xdebug and SonarQube count). `T`/`F` = true/false edge. All `throw`
and `return` nodes go to the single exit node `X`.

```mermaid
flowchart TD
    n1["n1 L1487 fetch logRow (id, undone = 0)"] --> n2{"n2 L1488 logRow == null"}
    n2 -- T --> n3["n3 L1490 throw 'does not exist or already undone'"]
    n2 -- F --> n4{"n4 L1494 !skipCorrelated"}
    n4 -- T --> n5{"n5 L1494 !empty(correlation_id)"}
    n4 -- F --> n10
    n5 -- T --> n6["n6 L1496 fetch correlated bookings"]
    n5 -- F --> n10
    n6 --> n7{"n7 L1497 foreach: next booking?"}
    n7 -- yes --> n8["n8 L1499 UndoBooking(id, true)"]
    n8 --> n7
    n7 -- no --> n9["n9 L1502 return"]
    n10{"n10 L1505-1506 hasSubsequentBookings"} -- T --> n11["n11 L1508 throw 'subsequent dependent bookings'"]
    n10 -- F --> n12{"n12 L1511 type == purchase"}
    n12 -- T --> n15["n15 L1514-1521 delete stock rows, mark undone"]
    n12 -- F --> n13{"n13 L1511 type == inventory-correction"}
    n13 -- T --> n14{"n14 L1511 amount > 0"}
    n13 -- F --> n16
    n14 -- T --> n15
    n14 -- F --> n16
    n16{"n16 L1523 type == consume"} -- T --> n19["n19 L1526-1545 re-create stock row, mark undone"]
    n16 -- F --> n17{"n17 L1523 type == inventory-correction"}
    n17 -- T --> n18{"n18 L1523 amount < 0"}
    n17 -- F --> n20
    n18 -- T --> n19
    n18 -- F --> n20
    n20{"n20 L1547 type == transfer_to"} -- T --> n21{"n21 L1549-1550 target stock row == null"}
    n20 -- F --> n27
    n21 -- T --> n22["n22 L1552 throw"]
    n21 -- F --> n23{"n23 L1555-1556 newAmount == 0"}
    n23 -- T --> n24["n24 L1558 delete row"]
    n23 -- F --> n25["n25 L1563 update amount"]
    n24 --> n26["n26 L1569 mark undone"]
    n25 --> n26
    n27{"n27 L1574 type == transfer_from"} -- T --> n28{"n28 L1577-1578 source stock row == null"}
    n27 -- F --> n32
    n28 -- T --> n29["n29 L1580-1591 create row"]
    n28 -- F --> n30["n30 L1595 update amount"]
    n29 --> n31["n31 L1601 mark undone"]
    n30 --> n31
    n32{"n32 L1606 type == product-opened"} -- T --> n33["n33 L1609-1620 reset open flag, mark undone"]
    n32 -- F --> n34{"n34 L1622 type == stock-edit-new"}
    n34 -- T --> n35["n35 L1625 mark undone"]
    n34 -- F --> n36{"n36 L1630 type == stock-edit-old"}
    n36 -- T --> n37{"n37 L1633-1635 stock row == null"}
    n36 -- F --> n42["n42 L1666 throw 'cannot be undone'"]
    n37 -- T --> n38["n38 L1637 throw"]
    n37 -- F --> n39{"n39 L1640-1642 opened_date == null"}
    n39 -- T --> n40["n40 L1644 open = false"]
    n39 -- F --> n41["n41 L1647-1662 restore row, mark undone"]
    n40 --> n41
    n3 --> X(("X exit"))
    n9 --> X
    n11 --> X
    n15 --> X
    n19 --> X
    n22 --> X
    n26 --> X
    n31 --> X
    n33 --> X
    n35 --> X
    n38 --> X
    n41 --> X
    n42 --> X
```

## 2. Counting

**Nodes N = 43** (n1 … n42 plus the exit X).

**Edges E = 63**:

| From | Edges | # | From | Edges | # |
|---|---|---|---|---|---|
| n1 | →n2 | 1 | n21 | →n22, →n23 | 2 |
| n2 | →n3, →n4 | 2 | n22 | →X | 1 |
| n3 | →X | 1 | n23 | →n24, →n25 | 2 |
| n4 | →n5, →n10 | 2 | n24 | →n26 | 1 |
| n5 | →n6, →n10 | 2 | n25 | →n26 | 1 |
| n6 | →n7 | 1 | n26 | →X | 1 |
| n7 | →n8, →n9 | 2 | n27 | →n28, →n32 | 2 |
| n8 | →n7 | 1 | n28 | →n29, →n30 | 2 |
| n9 | →X | 1 | n29 | →n31 | 1 |
| n10 | →n11, →n12 | 2 | n30 | →n31 | 1 |
| n11 | →X | 1 | n31 | →X | 1 |
| n12 | →n15, →n13 | 2 | n32 | →n33, →n34 | 2 |
| n13 | →n14, →n16 | 2 | n33 | →X | 1 |
| n14 | →n15, →n16 | 2 | n34 | →n35, →n36 | 2 |
| n15 | →X | 1 | n35 | →X | 1 |
| n16 | →n19, →n17 | 2 | n36 | →n37, →n42 | 2 |
| n17 | →n18, →n20 | 2 | n37 | →n38, →n39 | 2 |
| n18 | →n19, →n20 | 2 | n38 | →X | 1 |
| n19 | →X | 1 | n39 | →n40, →n41 | 2 |
| n20 | →n21, →n27 | 2 | n40 | →n41 | 1 |
| | | | n41 | →X | 1 |
| | | | n42 | →X | 1 |
| **subtotal** | | **33** | **subtotal** | | **30** |

E = 33 + 30 = **63**.

**V(G) = E − N + 2 = 63 − 43 + 2 = 22.**

**Check with predicate (decision) nodes.** Every node with two outgoing edges is a predicate:
n2, n4, n5, n7, n10, n12, n13, n14, n16, n17, n18, n20, n21, n23, n27, n28, n32, n34, n36, n37, n39 = **21 predicates**
→ **V(G) = P + 1 = 21 + 1 = 22.** Both formulas agree.

By source construct: 13 `if`/`elseif` keywords (L1488, 1494, 1506, 1511, 1523, 1547, 1550, 1556, 1574, 1578,
1606, 1622, 1630, 1635, 1642 — 15 decisions, of which L1494, L1511 and L1523 are compound) + 1 `foreach`
(L1497) + 5 extra simple conditions from `&&`/`||` (1 in L1494, 2 in L1511, 2 in L1523)
= 15 + 1 + 5 = 21 decision points → V(G) = 22.
(If compound conditions were counted as one decision each, the "classic" decision count is 16 → 17; we use the
condition-level count because that is what both tools below report.)

## 3. Tool values

| Source | V(G) of `UndoBooking` |
|---|---|
| Hand count, E − N + 2 (this document) | **22** |
| Hand count, predicates + 1 (this document) | **22** |
| php-code-coverage 14.5.2 "CCN" (Cobertura `complexity`, `build/coverage/cobertura.xml`, run 2026-11-29) | **22** |
| SonarQube Community Build 26.11, rule `php:S1541` with threshold 1 (side project `grocy-sqe-complexity`, [baseline report](../evidence/area1/sonar-baseline/sonar-report.json), function at L1485) | **22** |

The php-code-coverage figure is read from the real coverage run saved in
`docs/sqe/evidence/area1/coverage/cobertura.xml` (`<method name="UndoBooking" ... complexity="22">`).
For comparison the same report gives AddProduct 29, ConsumeProduct 24, UndoTransaction 3. SonarQube reports the same values for AddProduct (29) and ConsumeProduct (24).

**Comparison.** The hand calculation (E − N + 2 = 63 − 43 + 2 = 22, and decision points + 1 = 21 + 1 = 22), php-code-coverage and SonarQube all give **22**. They agree because SonarQube, like our hand count, counts every `&&` / `||` condition and every loop as a decision point. Counting each compound `if` as a single decision would give 17, which is the classic McCabe decision count. The difference of 5 is exactly the 5 extra conditions inside the three compound decisions.

## 4. Basis paths (22 linearly independent paths) and the tests that execute them

Each path adds at least one edge not used by the previous ones (McCabe basis-path method). The baseline is P1.

| # | Path (decisions taken) | New edge(s) | Test ID |
|---|---|---|---|
| P1 | n2 T → throw | n2→n3 | UT-BR04-05 (unknown booking) |
| P2 | n2 F, n4 T, n5 F, n10 F, n12 T → purchase undone | n4→n5, n5→n10, n10→n12, n12→n15 | UT-BR04-01 |
| P3 | as P2 but n4 F (skip = true, via UndoTransaction) | n4→n10 | UT-BR04-14 (UndoTransaction of a purchase) |
| P4 | n4 T, n5 T, loop ×2, return | n5→n6, n7→n8, n8→n7, n7→n9 | UT-BR04-07 / UT-BR04-17 |
| P5 | n10 T → throw dependents | n10→n11 | UT-BR04-06 |
| P6 | n12 F, n13 T, n14 T → inventory + undone | n12→n13, n13→n14, n14→n15 | UT-BR04-09 |
| P7 | n12 F, n13 F, n16 T → consume undone | n13→n16, n16→n19 | UT-BR04-02 |
| P8 | n13 T, n14 F, n16 F, n17 T, n18 T → inventory − undone | n14→n16, n16→n17, n17→n18, n18→n19 | UT-BR04-10 |
| P9 | n17 T, n18 F (amount 0) … n36 F → "cannot be undone" | n18→n20 | UT-BR04-12 |
| P10 | n17 F, n20 T, n21 F, n23 T → transfer_to, row deleted | n17→n20, n20→n21, n21→n23, n23→n24 | UT-BR04-17 (inner call) |
| P11 | n23 F → transfer_to, row reduced | n23→n25 | UT-BR04-18 |
| P12 | n21 T → throw | n21→n22 | UT-BR04-19 |
| P13 | n20 F, n27 T, n28 T → transfer_from, row created | n20→n27, n27→n28, n28→n29 | UT-BR04-17 (inner call) |
| P14 | n28 F → transfer_from, row updated | n28→n30 | UT-BR04-18 |
| P15 | n27 F, n32 T → product-opened undone | n27→n32, n32→n33 | UT-BR04-20 |
| P16 | n32 F, n34 T → stock-edit-new undone | n32→n34, n34→n35 | UT-BR04-21 (inner call) |
| P17 | n34 F, n36 T, n37 F, n39 T → stock-edit-old, unopened | n34→n36, n36→n37, n37→n39, n39→n40 | UT-BR04-21 |
| P18 | n39 F → stock-edit-old, opened | n39→n41 | UT-BR04-22 |
| P19 | n37 T → throw | n37→n38 | UT-BR04-23 |
| P20 | n36 F → "cannot be undone" (self-production) | n36→n42 | UT-BR04-08 |
| P21 | n2 F, n4 F (skip = true), n10 T → throw dependents | combination n4→n10 with n10→n11 (independent of P3 + P5) | UT-BR04-24 (UndoTransaction of a purchase that was transferred later) |
| P22 | n4 T, n5 T, loop body executed **once**, return | one traversal of the cycle n7→n8→n7 (P4 traverses it twice) | **infeasible**: correlated bookings are always written and undone in pairs (transfer_from/transfer_to, stock-edit-old/new), so the loop runs exactly twice |

P1–P20 already traverse all 63 edges (all-edges coverage; Xdebug reports 47/47 branches of UndoBooking).
P21 is the 21st independent path and is tested; P22 completes the basis of 22 but cannot be executed with data the
services can produce — the same reason the custom mutant `UndoneGuardRemoval` on L1496 is equivalent (`mutation.md`).
