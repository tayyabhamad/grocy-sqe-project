#!/usr/bin/env python3
"""Measure the Area 2 API coverage criteria from a real test run.

    python tests/team/api/tools/api_coverage.py [--results tests/team/api/test-results] [--out docs/sqe/area2/api-coverage.md]

Inputs (nothing is hand-counted):
  * the spec  (openapi/stock-workflows.openapi.yaml)          - what SHOULD be covered
  * generated/test_data.json                                    - the designed cases per input
  * test-results/api-calls.json   (written by conftest.py)      - every HTTP call the tests made
  * test-results/case-results.json                              - outcome of every test
A case counts as EXECUTED when its test ran (passed, failed, xfailed or xpassed);
a call counts only if made by a test itself (purpose=test), not by set-up, fixtures or read-back.
"""
import argparse
import collections
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from support.data import load_spec, load_data, SPEC_PATH, DATA_PATH  # noqa: E402

API_DIR = pathlib.Path(__file__).resolve().parents[1]
REPO = API_DIR.parents[2]
EXECUTED = {"passed", "failed", "xfailed", "xpassed"}
GOOD = {"passed", "xfailed"}
ROLES = ["manager", "clerk"]


def pct(a, b):
    return f"{(100.0 * a / b):.1f} %" if b else "n/a"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default=str(API_DIR / "test-results"))
    ap.add_argument("--out", default=str(REPO / "docs" / "sqe" / "area2" / "api-coverage.md"))
    ap.add_argument("--json", default=None, help="also write the numbers as JSON")
    ap.add_argument("--label", default="")
    a = ap.parse_args(argv)
    res = pathlib.Path(a.results)
    spec, data = load_spec(SPEC_PATH), load_data(DATA_PATH)
    calls = [c for c in json.loads((res / "api-calls.json").read_text(encoding="utf-8")) if c["purpose"] == "test"]
    outcomes = json.loads((res / "case-results.json").read_text(encoding="utf-8"))
    by_case = {}
    for o in outcomes:
        if o["case_id"]:
            by_case.setdefault(o["case_id"], o)

    ops = []
    for path in spec["paths"]:
        for method, op in spec["paths"][path].items():
            ops.append((method.upper(), path, op))

    rows, numbers = [], {}

    def criterion(key, name, covered, total, detail, passed=None):
        numbers[key] = {"name": name, "covered": covered, "total": total,
                        "percent": round(100.0 * covered / total, 1) if total else None, "passed_or_xfailed": passed}
        rows.append((name, f"{covered} / {total}", pct(covered, total), "" if passed is None else f"{passed} / {covered}", detail))

    # C1 endpoints, C2 methods
    hit = collections.defaultdict(set)
    statuses = collections.defaultdict(collections.Counter)
    auth_seen = collections.defaultdict(set)
    role_seen = collections.defaultdict(dict)
    for c in calls:
        hit[c["template"]].add(c["method"])
        statuses[(c["method"], c["template"])][c["status"]] += 1
        auth_seen[(c["method"], c["template"])].add(c["auth"])
        if c["auth"] == "valid":
            role_seen[(c["method"], c["template"])].setdefault(c["role"], set()).add(c["status"])
    paths = sorted(spec["paths"])
    criterion("C1", "C1 Endpoint coverage (path templates called)", sum(p in hit for p in paths), len(paths),
              "every path of the spec called by at least one test")
    documented = [(m, p) for m, p, _ in ops]
    criterion("C2", "C2 Method coverage (documented method x path)", sum(m in hit[p] for m, p in documented), len(documented),
              "documented operation called with its own method")
    probed = sum(any(m2 not in [m for m, p2 in documented if p2 == p] for m2 in hit[p]) for p in paths)
    criterion("C2b", "C2b Undocumented-method probe per path", probed, len(paths), "a non-documented method sent to every path (expect 405)")

    # C3 status codes per operation (contract codes = documented responses except 500)
    st_cov = st_tot = 0
    st_detail = []
    for m, p, op in ops:
        doc = sorted(int(c) for c in op["responses"] if c != "500")
        seen = set(statuses[(m, p)])
        cov = [s for s in doc if s in seen]
        st_cov += len(cov)
        st_tot += len(doc)
        extra = sorted(s for s in seen if str(s) not in op["responses"])
        obs500 = 500 in seen
        st_detail.append((op["operationId"], doc, sorted(seen), cov, extra, obs500))
    criterion("C3", "C3 Documented status codes observed (per operation)", st_cov, st_tot,
              "200/204, 400, 401, 403 as documented for each operation; 500 tracked separately")

    # C4 inputs valid + invalid, C5 BVA, C6 required, C7 content type
    inputs = []
    for opid, o in data["operations"].items():
        for i in o["inputs"]:
            inputs.append((opid, i))
    inp_cov = inp_pass = 0
    inp_detail = []
    bva_tot = bva_cov = bva_pass = 0
    for opid, i in inputs:
        cs = [c for c in data["cases"] if c["operation"] == opid and c["input"] == i["input"] and c["technique"] in ("EP", "BVA")]
        ex = [c for c in cs if by_case.get(c["id"], {}).get("outcome") in EXECUTED]
        v = [c for c in ex if c["valid"]]
        inv = [c for c in ex if not c["valid"]]
        ok = bool(v) and bool(inv)
        if not v and i["in"] == "body" and inv and not i["required"]:
            ok = True  # optional field: the "omitted" valid class is covered by the BASE case
        inp_cov += ok
        good = all(by_case[c["id"]]["outcome"] in GOOD for c in ex)
        inp_pass += ok and good
        bva = [c for c in cs if c["technique"] == "BVA"]
        bva_tot += len(bva)
        bva_cov += sum(by_case.get(c["id"], {}).get("outcome") in EXECUTED for c in bva)
        bva_pass += sum(by_case.get(c["id"], {}).get("outcome") in GOOD for c in bva)
        inp_detail.append((opid, i["input"], i["in"], len(v), len(inv), len(bva), ok,
                           sum(by_case[c["id"]]["outcome"] == "xfailed" for c in ex)))
    criterion("C4", "C4 Inputs with >=1 valid AND >=1 invalid class executed", inp_cov, len(inputs),
              f"path params + body fields; {len(data['skipped_inputs'])} input(s) excluded (see below)", inp_pass)
    criterion("C5", "C5 3-point BVA values executed", bva_cov, bva_tot, "below / at / above every limit", bva_pass)
    req = [c for c in data["cases"] if c["technique"] == "REQ"]
    req_ex = [c for c in req if by_case.get(c["id"], {}).get("outcome") in EXECUTED]
    criterion("C6", "C6 Required-field omission", len(req_ex), len(req), "each required body field omitted once",
              sum(by_case[c["id"]]["outcome"] in GOOD for c in req_ex))
    ct = [c for c in data["cases"] if c["technique"] == "CT"]
    ct_ex = [c for c in ct if by_case.get(c["id"], {}).get("outcome") in EXECUTED]
    criterion("C7", "C7 Content-type / malformed-JSON variants", len(ct_ex), len(ct),
              "text/plain, missing, json+charset, malformed, empty - per operation with a body",
              sum(by_case[c["id"]]["outcome"] in GOOD for c in ct_ex))

    # C8 authentication, C9 authorisation per role
    a_cov = sum(len({"none", "invalid", "valid"} & auth_seen[(m, p)]) for m, p, _ in ops)
    criterion("C8", "C8 Authentication none / invalid / valid per operation", a_cov, 3 * len(ops), "API key header variants")
    r_cov = r_ok = 0
    role_detail = []
    for m, p, op in ops:
        for role in ROLES:
            seen = role_seen[(m, p)].get(role, set())
            exp = op.get("x-sqe-roles", {}).get(role)
            r_cov += bool(seen)
            r_ok += bool(seen) and exp in seen
            role_detail.append((op["operationId"], role, exp, sorted(seen)))
    criterion("C9", "C9 Authorisation per role (manager, clerk) per operation", r_cov, len(ROLES) * len(ops),
              "role observed with a valid key; 'passed' = expected status observed", r_ok)

    total_tests = collections.Counter(o["outcome"] for o in outcomes)
    tech = collections.Counter(c["technique"] for c in data["cases"])

    out = [f"# API coverage - Area 2{(' (' + a.label + ')') if a.label else ''}", "",
           "Generated by `tests/team/api/tools/api_coverage.py` from the recorded traffic of a real run",
           f"(`{len(calls)}` HTTP calls made by tests; set-up / fixture / read-back calls are not counted).",
           f"Spec: `{SPEC_PATH.name}` (sha256 `{data['spec']['sha256'][:12]}`), generated cases: {data['summary']['cases']} "
           f"({', '.join(f'{k} {v}' for k, v in sorted(tech.items()))}).",
           f"Test outcomes of this run: {', '.join(f'{k} {v}' for k, v in sorted(total_tests.items()))}.", "",
           "| Criterion | Covered | % | Passed or known-defect xfail | What is counted |", "|---|---|---|---|---|"]
    out += [f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} |" for r in rows]
    out += ["", "## C3 - status codes per operation", "",
            "| Operation | Documented (contract) | Observed in tests | Covered | Observed but undocumented | 500 seen |", "|---|---|---|---|---|---|"]
    for opid, doc, seen, cov, extra, obs500 in st_detail:
        out.append(f"| {opid} | {doc} | {seen} | {len(cov)}/{len(doc)} | {extra or '-'} | {'yes (D-A2-01)' if obs500 else 'no'} |")
    out += ["", "## C4 / C5 - inputs", "", "| Operation | Input | In | Valid classes run | Invalid classes run | BVA points | Covered | of which xfail (known defect) |",
            "|---|---|---|---|---|---|---|---|"]
    for d in inp_detail:
        out.append(f"| {d[0]} | `{d[1]}` | {d[2]} | {d[3]} | {d[4]} | {d[5]} | {'yes' if d[6] else 'NO'} | {d[7]} |")
    if data["skipped_inputs"]:
        out += ["", "Excluded inputs (not counted in C4):", ""]
        out += [f"* `{s['operation']}.{s['input']}` - {s['reason']}" for s in data["skipped_inputs"]]
    out += ["", "## C9 - authorisation matrix", "", "| Operation | Role | Expected | Observed |", "|---|---|---|---|"]
    out += [f"| {d[0]} | {d[1]} | {d[2]} | {d[3]} |" for d in role_detail]
    outp = pathlib.Path(a.out)
    outp.parent.mkdir(parents=True, exist_ok=True)
    outp.write_text("\n".join(out) + "\n", encoding="utf-8")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps({"criteria": numbers, "outcomes": dict(total_tests)}, indent=1), encoding="utf-8")
    for r in rows:
        print(f"{r[0]:62s} {r[1]:>9s} {r[2]:>8s}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
