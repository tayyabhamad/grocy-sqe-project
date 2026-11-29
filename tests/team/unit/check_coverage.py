#!/usr/bin/env python3
"""Per-method coverage gate for the Area 1 unit suite (Python 3 stdlib only).

Reads the Cobertura report written by PHPUnit (build/coverage/cobertura.xml, Xdebug with
pathCoverage="true" so branch-rate is real branch coverage) and enforces LINE and BRANCH
thresholds for the in-scope business-logic methods only.

Examples (run from the repository root, after the PHPUnit coverage run):
  python3 tests/team/unit/check_coverage.py --min-line 100 --min-branch 100 \
      --methods ConsumeProduct,UndoBooking,UndoTransaction
  # per-method override  NAME[:MIN_LINE[:MIN_BRANCH]]  and justified line exclusions
  python3 tests/team/unit/check_coverage.py --min-line 100 --min-branch 100 \
      --methods AddProduct:100:86,ConsumeProduct,UndoBooking,UndoTransaction \
      --exclude-lines AddProduct:225-241,AddProduct:278-294

Exit code 0 = all methods meet their thresholds, 1 = at least one below, 2 = usage / input error.
Line exclusions only affect the LINE figure (Cobertura has no per-branch line numbers); the
branch threshold of such a method must be set explicitly (see docs/sqe/area1/ci-thresholds.md).
"""

from __future__ import annotations

import argparse
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def parse_methods(spec: str, default_line: float, default_branch: float) -> list[tuple[str, float, float]]:
    result = []
    for item in [s.strip() for s in spec.split(",") if s.strip()]:
        parts = item.split(":")
        name = parts[0]
        min_line = float(parts[1]) if len(parts) > 1 and parts[1] != "" else default_line
        min_branch = float(parts[2]) if len(parts) > 2 and parts[2] != "" else default_branch
        result.append((name, min_line, min_branch))
    return result


def parse_exclusions(spec: str | None) -> dict[str, set[int]]:
    excluded: dict[str, set[int]] = {}
    if not spec:
        return excluded
    for item in [s.strip() for s in spec.split(",") if s.strip()]:
        name, _, rng = item.partition(":")
        start, _, end = rng.partition("-")
        lines = range(int(start), int(end or start) + 1)
        excluded.setdefault(name, set()).update(lines)
    return excluded


def load_methods(report: Path, class_suffix: str) -> dict[str, dict]:
    root = ET.parse(report).getroot()
    methods: dict[str, dict] = {}
    for cls in root.iter("class"):
        if not cls.get("name", "").endswith(class_suffix):
            continue
        for m in cls.iter("method"):
            lines = [(int(l.get("number")), int(l.get("hits"))) for l in m.iter("line")]
            methods[m.get("name")] = {
                "line_rate": float(m.get("line-rate", 0)),
                "branch_rate": float(m.get("branch-rate", 0)),
                "complexity": m.get("complexity", "?"),
                "lines": lines,
            }
    return methods


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--report", default="build/coverage/cobertura.xml", help="Cobertura XML from PHPUnit")
    ap.add_argument("--class", dest="class_suffix", default="StockService", help="class name (suffix match)")
    ap.add_argument("--methods", required=True, help="comma list NAME[:MIN_LINE[:MIN_BRANCH]]")
    ap.add_argument("--min-line", type=float, default=100.0, help="default minimum line coverage %%")
    ap.add_argument("--min-branch", type=float, default=100.0, help="default minimum branch coverage %%")
    ap.add_argument("--exclude-lines", default=None, help="justified exclusions NAME:FROM-TO,...")
    args = ap.parse_args(argv)

    report = Path(args.report)
    if not report.is_file():
        print(f"ERROR: coverage report not found: {report}", file=sys.stderr)
        return 2

    methods = load_methods(report, args.class_suffix)
    excluded = parse_exclusions(args.exclude_lines)
    wanted = parse_methods(args.methods, args.min_line, args.min_branch)

    header = f"{'Method':<22} {'Lines':>9} {'Line %':>8} {'min':>5}  {'Branch %':>8} {'min':>5}  {'CCN':>4}  Result"
    print(header)
    print("-" * len(header))
    failed = False
    for name, min_line, min_branch in wanted:
        m = methods.get(name)
        if m is None:
            print(f"{name:<22} {'-':>9} {'-':>8} {min_line:>5.0f}  {'-':>8} {min_branch:>5.0f}  {'-':>4}  MISSING")
            failed = True
            continue
        lines = [(n, h) for (n, h) in m["lines"] if n not in excluded.get(name, set())]
        executable = len(lines)
        executed = sum(1 for _, h in lines if h > 0)
        line_pct = 100.0 * executed / executable if executable else 100.0
        branch_pct = 100.0 * m["branch_rate"]
        ok = line_pct + 1e-9 >= min_line and branch_pct + 1e-9 >= min_branch
        failed |= not ok
        note = f" (excl. {len(m['lines']) - executable} lines)" if name in excluded else ""
        print(
            f"{name:<22} {executed:>4}/{executable:<4} {line_pct:>7.2f}% {min_line:>5.0f}  "
            f"{branch_pct:>7.2f}% {min_branch:>5.0f}  {m['complexity']:>4}  {'PASS' if ok else 'FAIL'}{note}"
        )
    print("-" * len(header))
    print("RESULT:", "FAIL - coverage below threshold" if failed else "PASS")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
