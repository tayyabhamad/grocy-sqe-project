#!/usr/bin/env python3
"""Regeneration loop for the viva: changed spec -> regenerate -> diff -> rerun -> what changed and why.

    python tests/team/api/tools/regen_demo.py --spec tests/team/api/openapi/demo/stock-workflows.changed.openapi.yaml
    python tests/team/api/tools/regen_demo.py --spec <examiner's spec> --out docs/sqe/evidence/area2/regeneration/live

Steps
  1. generate test data from the BASELINE spec and from the CHANGED spec (generator/generate.py)
  2. case-level diff: added / removed / changed cases (value, validity, expected status)  -> diff.md, diff.json
     plus a unified text diff of the two JSON files                                        -> test_data.diff
  3. run ONLY the generated-data tests against the CHANGED data                            -> junit.xml, console.log
  4. list every test whose outcome is a FAILURE (red) with the recorded reason              -> summary.md
The baseline files (openapi/stock-workflows.openapi.yaml, generated/test_data.json) are never modified.
"""
import argparse
import difflib
import json
import pathlib
import subprocess
import sys

API_DIR = pathlib.Path(__file__).resolve().parents[1]
REPO = API_DIR.parents[2]
sys.path.insert(0, str(API_DIR))
from generator import generate as g  # noqa: E402

KEYS = ("valid", "value", "expected_status", "class")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True, help="changed copy of the spec")
    ap.add_argument("--baseline", default=str(API_DIR / "openapi" / "stock-workflows.openapi.yaml"))
    ap.add_argument("--out", default=str(REPO / "docs" / "sqe" / "evidence" / "area2" / "regeneration" / "demo"))
    ap.add_argument("--no-run", action="store_true", help="only regenerate and diff")
    a = ap.parse_args(argv)
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    base = g.generate(g.load_spec(a.baseline), pathlib.Path(a.baseline).name)
    new = g.generate(g.load_spec(a.spec), pathlib.Path(a.spec).name)
    (out / "test_data.baseline.json").write_text(g.dump(base), encoding="utf-8")
    (out / "test_data.changed.json").write_text(g.dump(new), encoding="utf-8")
    spec_diff = difflib.unified_diff(pathlib.Path(a.baseline).read_text(encoding="utf-8").splitlines(True),
                                     pathlib.Path(a.spec).read_text(encoding="utf-8").splitlines(True),
                                     "baseline.yaml", "changed.yaml")
    (out / "spec.diff").write_text("".join(spec_diff), encoding="utf-8")
    text_diff = difflib.unified_diff(g.dump(base).splitlines(True), g.dump(new).splitlines(True),
                                     "test_data.baseline.json", "test_data.changed.json", n=2)
    (out / "test_data.diff").write_text("".join(text_diff), encoding="utf-8")

    b = {c["id"]: c for c in base["cases"]}
    n = {c["id"]: c for c in new["cases"]}
    added = sorted(set(n) - set(b), key=lambda i: n[i]["seq"])
    removed = sorted(set(b) - set(n), key=lambda i: b[i]["seq"])
    changed = [i for i in sorted(set(b) & set(n), key=lambda i: n[i]["seq"])
               if any(b[i].get(k) != n[i].get(k) for k in KEYS)]
    diff = {"baseline": base["summary"], "changed": new["summary"], "added": added, "removed": removed, "changed_cases": changed}
    (out / "diff.json").write_text(json.dumps(diff, indent=1), encoding="utf-8")
    md = [f"# Generated-data diff: `{pathlib.Path(a.baseline).name}` -> `{pathlib.Path(a.spec).name}`", "",
          f"Cases: {base['summary']['cases']} -> {new['summary']['cases']} "
          f"(added {len(added)}, removed {len(removed)}, changed {len(changed)})", "",
          "| Change | Case id | Value | Valid | Expected status | Class |", "|---|---|---|---|---|---|"]
    for i in added:
        c = n[i]
        md.append(f"| added | {i} | `{json.dumps(c['value'])}` | {c['valid']} | {c['expected_status']} | {c['class']} {c.get('note', '')} |")
    for i in removed:
        c = b[i]
        md.append(f"| removed | {i} | `{json.dumps(c['value'])}` | {c['valid']} | {c['expected_status']} | {c['class']} |")
    for i in changed:
        md.append(f"| changed | {i} | `{json.dumps(b[i]['value'])}` -> `{json.dumps(n[i]['value'])}` | "
                  f"{b[i]['valid']} -> {n[i]['valid']} | {b[i]['expected_status']} -> {n[i]['expected_status']} | {n[i]['class']} |")
    (out / "diff.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md[:4]))
    if a.no_run:
        return 0

    rc = subprocess.run([sys.executable, str(API_DIR / "tools" / "run_area2.py"), "--spec", str(pathlib.Path(a.spec).resolve()),
                         "--data", str((out / "test_data.changed.json").resolve()), "--evidence", str(out),
                         "--only-generated", "--label", "changed spec"]).returncode
    results = json.loads((out / "test-results" / "case-results.json").read_text(encoding="utf-8"))
    log = {c["id"]: c for c in json.loads((out / "test-results" / "case-log.json").read_text(encoding="utf-8"))}
    red = [r for r in results if r["outcome"] in ("failed", "xpassed")]
    lines = [f"# Rerun against the changed spec", "", f"pytest exit code: {rc}", "",
             "Outcomes: " + ", ".join(f"{k} {v}" for k, v in sorted(
                 {o: sum(r["outcome"] == o for r in results) for o in {r["outcome"] for r in results}}.items())), "",
             "## Tests that are now RED", "", "| Test case | Outcome | New / changed case? | Reason (recorded by the runner) |",
             "|---|---|---|---|"]
    for r in red:
        cid = r["case_id"]
        kind = "added" if cid in added else "changed" if cid in changed else "unchanged"
        reason = "; ".join(log.get(cid, {}).get("problems", [])) or ("XPASS(strict): known defect no longer reproduced"
                                                                       if r["outcome"] == "xpassed" else "")
        lines.append(f"| {cid} | {r['outcome']} | {kind} | {reason.replace('|', '/')[:260]} |")
    green_new = [i for i in added + changed if any(r["case_id"] == i and r["outcome"] in ("passed", "xfailed") for r in results)]
    lines += ["", "## Added / changed cases that stay green", ""] + [f"* {i}" for i in green_new]
    (out / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
