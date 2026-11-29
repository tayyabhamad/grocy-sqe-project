#!/usr/bin/env python3
"""Spec-driven test-data generator (Area 2).

Reads an OpenAPI 3.1 spec (YAML or JSON) and writes, for EVERY input of every operation
(path parameters and request-body fields), the equivalence classes and the 3-point boundary
values, plus protocol cases (required-field omission, content type, malformed JSON,
authentication, authorisation per role, wrong HTTP method).

    python tests/team/api/generator/generate.py                      # default spec -> generated/test_data.json
    python tests/team/api/generator/generate.py --spec my.yaml --out out.json
    python tests/team/api/generator/generate.py --check               # exit 1 if the output is stale

Rules (all derived from the schema; extensions are described in the spec's info.description):

Equivalence partitioning (EP), one test per class, ONE non-base value per test:
  valid   - every enum value; true/false for booleans; null for nullable fields; the
            x-sqe-valid classes; otherwise one representative (x-sqe-base / example / derived).
            "field omitted" (all optional fields absent) is covered by the operation's BASE case.
  invalid - wrong JSON type (x-sqe-invalid-types, default per type, see TYPE_INVALID);
            value outside the enum; invalid date strings for format: date; pattern violation;
            below/above the numeric range (representative = limit -/+ 100*step);
            date after formatMaximum (9999-12-31); and the x-sqe-invalid domain classes.
3-point BVA, for every limit L (minimum, exclusiveMinimum, maximum, exclusiveMaximum,
  x-sqe-dynamic-maximum, formatMinimum, formatMaximum): L-step, L, L+step with the validity
  computed from the limit kind; step = x-sqe-step or 1 (integer) / 0.01 (number) / 1 day (date).
  Values listed in x-sqe-domain-invalid satisfy the schema but not the seed data -> invalid.
Expected status: valid -> the operation's success status for the manager role
  (x-sqe-roles.manager); invalid -> class "status" or 400 (Grocy's handled-error status).

The output is deterministic (sorted, no timestamps): same spec => byte-identical JSON, so
`git diff` of generated/test_data.json shows exactly what a spec change did.
"""
import argparse
import copy
import datetime as dt
import hashlib
import json
import pathlib
import re
import sys
from decimal import Decimal

import yaml

HERE = pathlib.Path(__file__).resolve().parent
API_DIR = HERE.parent
DEFAULT_SPEC = API_DIR / "openapi" / "stock-workflows.openapi.yaml"
DEFAULT_OUT = API_DIR / "generated" / "test_data.json"
GENERATOR_VERSION = "1.0.0"

HTTP_METHODS = ["get", "post", "put", "patch", "delete"]
DEFAULT_INVALID_STATUS = 400

# Default invalid JSON-type classes per schema type (overridable with x-sqe-invalid-types).
TYPE_INVALID = {
    "integer": ["string", "decimal", "boolean", "array"],
    "number": ["string", "boolean", "array", "overflow"],
    "boolean": ["string", "array"],
    "string": [],
}
PATH_TYPE_INVALID = {"integer": ["string", "decimal"], "number": ["string"], "string": []}
TYPE_INVALID_VALUES = {
    "string": ("non-numeric-string", "abc"),
    "decimal": ("non-integer-number", 1.5),
    "boolean": ("boolean-instead-of-number", True),
    "array": ("array", [1]),
    "overflow": ("number-overflow-1e400", {"$raw": "1e400"}),
    "integer": ("number-instead-of-string", 123),
    "null": ("null", None),
}
BOOLEAN_STRING = ("string-instead-of-boolean", "yes")
DATE_INVALID = [
    ("impossible-date-feb-30", "2026-02-30"),
    ("invalid-month-13", "2026-13-01"),
    ("wrong-format-dd-mm-yyyy", "31/12/2026"),
    ("not-a-date", "not-a-date"),
    ("number-instead-of-date", 20261231),
]
PATTERN_INVALID = ("pattern-violation", "not-a-valid-id")
ENUM_INVALID = ("not-in-enum", "bogus-value")


# ------------------------------------------------------------------ spec helpers
def load_spec(path):
    text = pathlib.Path(path).read_text(encoding="utf-8")
    return yaml.safe_load(text) if str(path).endswith((".yaml", ".yml")) else json.loads(text)


def resolve(spec, obj):
    """Resolve a local $ref (#/a/b/c); other objects are returned unchanged."""
    while isinstance(obj, dict) and "$ref" in obj and len(obj) == 1:
        node = spec
        for part in obj["$ref"].lstrip("#/").split("/"):
            node = node[part]
        obj = node
    return obj


def schema_types(schema):
    t = schema.get("type", "string")
    types = t if isinstance(t, list) else [t]
    main = [x for x in types if x != "null"]
    return (main[0] if main else "null"), ("null" in types)


def slug(text):
    return re.sub(r"[^A-Z0-9]+", "-", str(text).upper()).strip("-")


def num(value, typ):
    """Decimal -> JSON value (int for integer schemas, float for number schemas)."""
    return int(value) if typ == "integer" else float(value)


def default_step(typ):
    return Decimal("1") if typ == "integer" else Decimal("0.01")


def iter_operations(spec):
    for path in sorted(spec.get("paths", {})):
        item = spec["paths"][path]
        for method in HTTP_METHODS:
            if method in item:
                yield path, method, item[method]


def success_status(op):
    roles = op.get("x-sqe-roles", {})
    if "manager" in roles:
        return int(roles["manager"])
    return int(sorted(c for c in op.get("responses", {}) if str(c).startswith("2"))[0])


def collect_inputs(spec, op):
    """All inputs of an operation: path/query parameters and request-body properties."""
    inputs = []
    for p in op.get("parameters", []):
        p = resolve(spec, p)
        inputs.append({"name": p["name"], "in": p["in"], "required": bool(p.get("required")),
                       "schema": resolve(spec, p.get("schema", {})), "ext": p})
    body = op.get("requestBody")
    if body:
        body = resolve(spec, body)
        media = body.get("content", {}).get("application/json", {})
        schema = resolve(spec, media.get("schema", {}))
        required = set(schema.get("required", []))
        for name in sorted(schema.get("properties", {})):
            prop = resolve(spec, schema["properties"][name])
            inputs.append({"name": name, "in": "body", "required": name in required, "schema": prop, "ext": prop})
    return inputs


# ------------------------------------------------------------------ class derivation
def type_invalid_classes(inp):
    schema, ext = inp["schema"], inp["ext"]
    typ, nullable = schema_types(schema)
    if "x-sqe-invalid-types" in ext:
        kinds = list(ext["x-sqe-invalid-types"])
    elif inp["in"] == "path":
        kinds = list(PATH_TYPE_INVALID.get(typ, []))
    else:
        kinds = list(TYPE_INVALID.get(typ, []))
        if not nullable and inp["in"] == "body" and typ in ("integer", "number"):
            kinds.append("null")
    out = []
    for k in kinds:
        if typ == "boolean" and k == "string":
            name, value = BOOLEAN_STRING
        elif k == "pattern":
            name, value = PATTERN_INVALID
        else:
            name, value = TYPE_INVALID_VALUES[k]
        if inp["in"] == "path":
            value = str(value)  # path parameters always travel as text
        out.append({"name": "type-" + name, "value": value, "valid": False})
    return out


def representative(inp, op):
    """A valid value for the input: base request value, else example, else derived."""
    base = op.get("x-sqe-base", {})
    where = "path" if inp["in"] == "path" else "body"
    if inp["name"] in base.get(where, {}):
        return base[where][inp["name"]]
    schema = inp["schema"]
    if "enum" in schema:
        return schema["enum"][0]
    typ, _ = schema_types(schema)
    if schema.get("format") == "date":
        return "2030-06-15"
    if typ in ("integer", "number"):
        lo = schema.get("minimum", schema.get("exclusiveMinimum", 0))
        return lo + 1
    if typ == "boolean":
        return True
    return "sqe-value"


def violated_limit(schema, value):
    """Name of the numeric/date limit the value breaks, else None (placeholders are never checked)."""
    if isinstance(value, bool) or isinstance(value, dict):
        return None
    if isinstance(value, (int, float)):
        checks = [("minimum", lambda L: value < L), ("exclusiveMinimum", lambda L: value <= L),
                  ("maximum", lambda L: value > L), ("exclusiveMaximum", lambda L: value >= L)]
        for key, bad in checks:
            if key in schema and bad(schema[key]):
                return f"{key} {schema[key]}"
    if isinstance(value, str) and schema.get("format") == "date":
        for key, bad in (("formatMinimum", lambda L: value < L), ("formatMaximum", lambda L: value > L)):
            if key in schema and schema[key] != "today" and bad(schema[key]):
                return f"{key} {schema[key]}"
    return None


def ep_classes(inp, op):
    """Equivalence classes (valid + invalid) of one input, in a fixed order."""
    schema, ext = inp["schema"], inp["ext"]
    typ, nullable = schema_types(schema)
    classes = []
    # ---- valid
    if "enum" in schema:
        classes += [{"name": f"enum-{v}", "value": v, "valid": True} for v in schema["enum"]]
    elif typ == "boolean":
        classes += [{"name": "true", "value": True, "valid": True}, {"name": "false", "value": False, "valid": True}]
    extra_valid = []
    for c in ext.get("x-sqe-valid", []):
        broken = violated_limit(schema, c["value"])
        if broken:   # a "valid" example that breaks a (new) schema limit is re-classified as invalid
            extra_valid.append({"name": c["name"], "value": c["value"], "valid": False, "note": f"violates {broken}"})
        else:
            extra_valid.append({"name": c["name"], "value": c["value"], "valid": True})
    if not classes and "x-sqe-valid" not in ext:   # an explicit empty x-sqe-valid list means "no extra valid value"
        classes.append({"name": "representative", "value": representative(inp, op), "valid": True})
    classes += extra_valid
    if nullable and inp["in"] == "body":
        classes.append({"name": "null", "value": None, "valid": True})
    # ---- invalid
    classes += type_invalid_classes(inp)
    if "enum" in schema and typ == "string":
        name, value = ENUM_INVALID
        classes.append({"name": name, "value": value, "valid": False})
    if schema.get("format") == "date":
        classes += [{"name": n, "value": v, "valid": False} for n, v in DATE_INVALID]
        if "formatMaximum" in schema:
            classes.append({"name": "date-after-maximum", "value": "9999-12-31", "valid": False})
    step = Decimal(str(ext.get("x-sqe-step", default_step(typ)))) if typ in ("integer", "number") else None
    if typ in ("integer", "number") and "enum" not in schema:
        lo = schema.get("exclusiveMinimum", schema.get("minimum"))
        hi = schema.get("exclusiveMaximum", schema.get("maximum"))
        if lo is not None:
            classes.append({"name": "below-range", "value": num(Decimal(str(lo)) - 100 * step, typ), "valid": False})
        if hi is not None:
            classes.append({"name": "above-range", "value": num(Decimal(str(hi)) + 100 * step, typ), "valid": False})
    for c in ext.get("x-sqe-invalid", []):
        entry = {"name": c["name"], "value": c["value"], "valid": False}
        if "status" in c:
            entry["status"] = c["status"]
        classes.append(entry)
    return classes


def shift_date(value, days):
    if isinstance(value, str) and value == "today":
        return {"$date": "today", "offset_days": days}
    d = dt.date.fromisoformat(value) + dt.timedelta(days=days)
    return d.isoformat()


def bva_points(inp):
    """3-point boundary values for every limit of the input."""
    schema, ext = inp["schema"], inp["ext"]
    if ext.get("x-sqe-bva") is False:
        return []
    typ, _ = schema_types(schema)
    points = []
    if typ in ("integer", "number"):
        step = Decimal(str(ext.get("x-sqe-step", default_step(typ))))
        limits = []
        # (code, value, kind) kind: min-incl / min-excl / max-incl / max-excl
        if "minimum" in schema:
            limits.append(("MIN", schema["minimum"], "min-incl"))
        if "exclusiveMinimum" in schema:
            limits.append(("XMIN", schema["exclusiveMinimum"], "min-excl"))
        if "maximum" in schema:
            limits.append(("MAX", schema["maximum"], "max-incl"))
        if "exclusiveMaximum" in schema:
            limits.append(("XMAX", schema["exclusiveMaximum"], "max-excl"))
        for code, lim, kind in limits:
            L = Decimal(str(lim))
            for label, value in (("BELOW", L - step), ("AT", L), ("ABOVE", L + step)):
                if kind == "min-incl":
                    valid = value >= L
                elif kind == "min-excl":
                    valid = value > L
                elif kind == "max-incl":
                    valid = value <= L
                else:
                    valid = value < L
                points.append({"limit": code, "limit_value": lim, "point": label, "value": num(value, typ),
                               "valid": valid, "name": f"{kind} {lim}: {label.lower()}"})
        dyn = ext.get("x-sqe-dynamic-maximum")
        if dyn:
            inclusive = dyn.get("inclusive", True)
            for label, off in (("BELOW", -step), ("AT", Decimal(0)), ("ABOVE", step)):
                valid = off <= 0 if inclusive else off < 0
                points.append({"limit": "DMAX", "limit_value": "$" + dyn["source"], "point": label,
                               "value": {"$dynamic": dyn["source"], "offset": float(off)}, "valid": valid,
                               "name": f"dynamic maximum {dyn['source']}: {label.lower()}"})
    elif schema.get("format") == "date":
        for code, key, is_max in (("DMIN", "formatMinimum", False), ("DMAX", "formatMaximum", True)):
            if key in schema:
                lim = schema[key]
                for label, off in (("BELOW", -1), ("AT", 0), ("ABOVE", 1)):
                    valid = off <= 0 if is_max else off >= 0
                    points.append({"limit": code, "limit_value": lim, "point": label, "value": shift_date(lim, off),
                                   "valid": valid, "name": f"{key} {lim}: {label.lower()}"})
    domain_invalid = {json.dumps(k): v for k, v in (ext.get("x-sqe-domain-invalid") or {}).items()}
    for p in points:
        key = json.dumps(p["value"])
        if p["valid"] and key in domain_invalid:
            p["valid"] = False
            p["domain_note"] = domain_invalid[key]
    return points


# ------------------------------------------------------------------ case construction
def base_request(op):
    base = op.get("x-sqe-base", {})
    req = {"path": copy.deepcopy(base.get("path", {}))}
    if op.get("requestBody"):
        req["body"] = copy.deepcopy(base.get("body", {}))
    return req


def with_value(op, inp, value):
    req = base_request(op)
    if inp["in"] == "path":
        req["path"][inp["name"]] = value
    else:
        req["body"][inp["name"]] = value
    return req


def make_case(ctx, technique, inp, cls_name, slug_name, value, valid, request, status=None, extra=None):
    op = ctx["op"]
    reqs = sorted(set(op.get("x-sqe-requirements", [])) | set(inp["ext"].get("x-sqe-requirements", []))) if inp else \
        sorted(op.get("x-sqe-requirements", []))
    case = {
        "id": "-".join(x for x in ["API", technique, ctx["code"], inp["ext"].get("x-sqe-code", slug(inp["name"])) if inp else None, slug_name] if x),
        "technique": technique,
        "operation": ctx["operation_id"],
        "method": ctx["method"].upper(),
        "path": ctx["path"],
        "input": inp["name"] if inp else None,
        "in": inp["in"] if inp else None,
        "class": cls_name,
        "valid": valid,
        "value": value,
        "request": request,
        "expected_status": int(status if status is not None else (ctx["success"] if valid else DEFAULT_INVALID_STATUS)),
        "requirements": reqs,
    }
    if inp and inp["ext"].get("x-sqe-stored-as") and valid:
        case["stored_as"] = inp["ext"]["x-sqe-stored-as"]
    if extra:
        case.update(extra)
    return case


def unique_slug(name, used):
    s = slug(name)
    out, i = s, 2
    while out in used:
        out = f"{s}-{i}"
        i += 1
    used.add(out)
    return out


def operation_cases(spec, path, method, op):
    ctx = {"op": op, "path": path, "method": method, "operation_id": op["operationId"],
           "code": op.get("x-sqe-code", slug(op["operationId"])), "success": success_status(op)}
    cases, inputs_summary, skipped = [], [], []
    # BASE case: all optional inputs absent (covers every "omitted" valid class)
    cases.append(make_case(ctx, "EP", None, "base request (all optional inputs omitted)", "BASE", None, True,
                           base_request(op)))
    for inp in collect_inputs(spec, op):
        ext = inp["ext"]
        if ext.get("x-sqe-skip"):
            skipped.append({"operation": ctx["operation_id"], "input": inp["name"], "reason": ext["x-sqe-skip"]})
            continue
        code = ext.get("x-sqe-code", slug(inp["name"]))
        used = set()
        n_valid = n_invalid = n_bva = 0
        for cls in ep_classes(inp, op):
            prefix = "V" if cls["valid"] else "I"
            s = unique_slug(f"{prefix}-{cls['name']}", used)
            cases.append(make_case(ctx, "EP", inp, cls["name"], s, cls["value"], cls["valid"],
                                   with_value(op, inp, cls["value"]), cls.get("status"),
                                   {"note": cls["note"]} if "note" in cls else None))
            n_valid += cls["valid"]
            n_invalid += not cls["valid"]
        for p in bva_points(inp):
            s = unique_slug(f"{p['limit']}-{p['point']}", used)
            extra = {"limit": p["limit"], "limit_value": p["limit_value"], "point": p["point"]}
            if "domain_note" in p:
                extra["domain_note"] = p["domain_note"]
            cases.append(make_case(ctx, "BVA", inp, p["name"], s, p["value"], p["valid"],
                                   with_value(op, inp, p["value"]), None, extra))
            n_bva += 1
        if inp["required"] and inp["in"] == "body":
            req = base_request(op)
            req["body"].pop(inp["name"], None)
            cases.append(make_case(ctx, "REQ", inp, "required field omitted", "OMITTED", None, False, req))
        inputs_summary.append({"input": inp["name"], "in": inp["in"], "code": code, "required": inp["required"],
                               "type": schema_types(inp["schema"])[0], "valid_classes": n_valid,
                               "invalid_classes": n_invalid, "bva_points": n_bva,
                               "bva_skipped_reason": ext.get("x-sqe-bva-reason") if ext.get("x-sqe-bva") is False else None})
    # ---- protocol cases
    has_body = bool(op.get("requestBody"))
    if has_body:
        b = base_request(op)
        proto = [
            ("CT", "TEXT-PLAIN", "Content-Type text/plain", {"content_type": "text/plain"}, DEFAULT_INVALID_STATUS),
            ("CT", "MISSING", "no Content-Type header", {"content_type": None}, DEFAULT_INVALID_STATUS),
            ("CT", "JSON-CHARSET", "Content-Type application/json; charset=utf-8 (valid media type)",
             {"content_type": "application/json; charset=utf-8"}, ctx["success"]),
            ("CT", "MALFORMED-JSON", "malformed JSON body", {"raw_body": json.dumps(b["body"])[:-1]}, DEFAULT_INVALID_STATUS),
            ("CT", "EMPTY-BODY", "empty body with JSON Content-Type", {"raw_body": ""}, DEFAULT_INVALID_STATUS),
        ]
        for tech, s, name, kw, status in proto:
            c = make_case(ctx, tech, None, name, s, None, status < 300, base_request(op), status, {"transport": kw})
            cases.append(c)
    for auth, status in (("none", 401), ("invalid", 401)):
        cases.append(make_case(ctx, "AUTH", None, f"API key {auth}", auth.upper(), None, False, base_request(op), status,
                               {"auth": auth}))
    cases.append(make_case(ctx, "AUTH", None, "API key valid (manager)", "VALID", None, True, base_request(op),
                           ctx["success"], {"auth": "valid"}))
    for role, status in sorted(op.get("x-sqe-roles", {}).items()):
        cases.append(make_case(ctx, "ROLE", None, f"role {role}", role.upper(), None, int(status) < 300,
                               base_request(op), int(status), {"role": role}))
    documented = sorted(m for m in HTTP_METHODS if m in spec["paths"][path])
    wrong = next(m for m in ["put", "delete", "patch", "get", "post"] if m not in documented)
    cases.append(make_case(ctx, "METH", None, f"undocumented method {wrong.upper()}", wrong.upper(), None, False,
                           base_request(op), 405, {"send_method": wrong.upper()}))
    operation = {
        "operation_id": ctx["operation_id"], "code": ctx["code"], "method": method.upper(), "path": path,
        "success_status": ctx["success"], "documented_statuses": sorted(int(c) for c in op.get("responses", {})),
        "setup": op.get("x-sqe-setup", []), "base": op.get("x-sqe-base", {}),
        "target_product": op.get("x-sqe-target-product", {}), "roles": op.get("x-sqe-roles", {}),
        "requirements": op.get("x-sqe-requirements", []), "has_body": has_body, "inputs": inputs_summary,
    }
    return operation, cases, skipped


def generate(spec, spec_name="spec"):
    operations, cases, skipped = {}, [], []
    for path, method, op in iter_operations(spec):
        o, c, s = operation_cases(spec, path, method, op)
        operations[o["operation_id"]] = o
        cases += c
        skipped += s
    ids = [c["id"] for c in cases]
    dupes = sorted({i for i in ids if ids.count(i) > 1})
    if dupes:
        raise ValueError(f"duplicate case ids: {dupes}")
    for i, c in enumerate(cases, 1):
        c["seq"] = i
    canonical = json.dumps(spec, sort_keys=True, default=str).encode()
    by_tech = {}
    for c in cases:
        by_tech[c["technique"]] = by_tech.get(c["technique"], 0) + 1
    return {
        "generator": {"name": "tests/team/api/generator/generate.py", "version": GENERATOR_VERSION},
        "spec": {"file": spec_name, "title": spec.get("info", {}).get("title"),
                 "version": spec.get("info", {}).get("version"),
                 "sha256": hashlib.sha256(canonical).hexdigest()},
        "summary": {"operations": len(operations), "cases": len(cases), "by_technique": dict(sorted(by_tech.items())),
                    "valid": sum(c["valid"] for c in cases), "invalid": sum(not c["valid"] for c in cases)},
        "operations": operations,
        "skipped_inputs": skipped,
        "cases": cases,
    }


def dump(data):
    return json.dumps(data, indent=1, sort_keys=False, ensure_ascii=False) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--spec", default=str(DEFAULT_SPEC))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--check", action="store_true", help="only verify that --out is up to date")
    a = ap.parse_args(argv)
    spec_path = pathlib.Path(a.spec)
    data = generate(load_spec(spec_path), spec_path.name)
    text = dump(data)
    out = pathlib.Path(a.out)
    if a.check:
        current = out.read_text(encoding="utf-8") if out.exists() else ""
        if current != text:
            print(f"STALE: {out} does not match {spec_path}; run generate.py", file=sys.stderr)
            return 1
        print(f"OK: {out} is up to date ({data['summary']['cases']} cases)")
        return 0
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    s = data["summary"]
    print(f"{spec_path.name}: {s['operations']} operations -> {s['cases']} cases {s['by_technique']} -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
