"""Unit tests of generator/generate.py (no Grocy instance needed).

They pin the EP / 3-point BVA rules on a tiny inline spec and check properties of the real
generated file (deterministic, up to date, one changed input per case, unique ids).
"""
import copy
import json

import pytest

from generator import generate as g
from support.data import SPEC_PATH, DATA_PATH

pytestmark = pytest.mark.unit

MINI = {
    "openapi": "3.1.0",
    "info": {"title": "mini", "version": "1"},
    "paths": {
        "/things/{thingId}/add": {
            "post": {
                "operationId": "addThing", "x-sqe-code": "ADD", "x-sqe-requirements": ["FR-01"],
                "x-sqe-base": {"path": {"thingId": 1}, "body": {"amount": 2}},
                "x-sqe-roles": {"manager": 200, "clerk": 403},
                "parameters": [{"name": "thingId", "in": "path", "required": True,
                                "schema": {"type": "integer", "minimum": 1}, "x-sqe-code": "TID",
                                "x-sqe-invalid": [{"name": "missing", "value": 999}]}],
                "requestBody": {"content": {"application/json": {"schema": {
                    "type": "object", "required": ["amount"],
                    "properties": {
                        "amount": {"type": "number", "exclusiveMinimum": 0, "x-sqe-code": "AMT", "x-sqe-step": 0.01,
                                   "x-sqe-dynamic-maximum": {"source": "stock_amount"}},
                        "count": {"type": "integer", "minimum": 0, "maximum": 2, "x-sqe-code": "CNT"},
                        "upto": {"type": "integer", "exclusiveMaximum": 10, "x-sqe-code": "UPTO"},
                        "due": {"type": ["string", "null"], "format": "date", "formatMaximum": "2999-12-31",
                                "x-sqe-code": "DUE"},
                        "bought": {"type": "string", "format": "date", "formatMaximum": "today", "x-sqe-code": "BOUGHT"},
                        "kind": {"type": "string", "enum": ["a", "b"], "x-sqe-code": "KIND"},
                        "flag": {"type": "boolean", "x-sqe-code": "FLAG"},
                        "loc": {"type": ["integer", "null"], "minimum": 1, "x-sqe-code": "LOC",
                                "x-sqe-domain-invalid": {1: "no such location"}},
                        "store": {"type": "integer", "minimum": 1, "x-sqe-bva": False, "x-sqe-bva-reason": "r",
                                  "x-sqe-code": "STORE"},
                        "recipe": {"type": "integer", "x-sqe-skip": "out of scope"},
                    }}}}},
                "responses": {"200": {"description": "ok"}, "400": {"description": "bad"}},
            }
        }
    },
}


@pytest.fixture(scope="module")
def mini():
    return g.generate(copy.deepcopy(MINI), "mini")


def cases_of(data, code, technique=None):
    return [c for c in data["cases"] if f"-{code}-" in c["id"] and (technique is None or c["technique"] == technique)]


def points(data, code):
    return [(c["point"], c["value"], c["valid"]) for c in cases_of(data, code, "BVA")]


def test_bva_exclusive_minimum_three_points(mini):
    pts = [p for p in cases_of(mini, "AMT", "BVA") if p["limit"] == "XMIN"]
    assert [(c["value"], c["valid"]) for c in pts] == [(-0.01, False), (0.0, False), (0.01, True)]


def test_bva_inclusive_min_and_max(mini):
    assert points(mini, "CNT") == [("BELOW", -1, False), ("AT", 0, True), ("ABOVE", 1, True),
                                   ("BELOW", 1, True), ("AT", 2, True), ("ABOVE", 3, False)]


def test_bva_exclusive_maximum(mini):
    assert points(mini, "UPTO") == [("BELOW", 9, True), ("AT", 10, False), ("ABOVE", 11, False)]


def test_bva_dynamic_maximum_uses_runtime_placeholder(mini):
    pts = [c for c in cases_of(mini, "AMT", "BVA") if c["limit"] == "DMAX"]
    assert [(c["value"], c["valid"]) for c in pts] == [
        ({"$dynamic": "stock_amount", "offset": -0.01}, True),
        ({"$dynamic": "stock_amount", "offset": 0.0}, True),
        ({"$dynamic": "stock_amount", "offset": 0.01}, False)]


def test_bva_date_maximum(mini):
    assert points(mini, "DUE") == [("BELOW", "2999-12-30", True), ("AT", "2999-12-31", True), ("ABOVE", "3000-01-01", False)]


def test_bva_relative_date_today(mini):
    assert [c["value"] for c in cases_of(mini, "BOUGHT", "BVA")] == [
        {"$date": "today", "offset_days": d} for d in (-1, 0, 1)]


def test_ep_enum_boolean_nullable_and_date_classes(mini):
    kind = {c["class"]: c["valid"] for c in cases_of(mini, "KIND", "EP")}
    assert kind == {"enum-a": True, "enum-b": True, "not-in-enum": False}
    flag = {json.dumps(c["value"]): c["valid"] for c in cases_of(mini, "FLAG", "EP")}
    assert flag == {"true": True, "false": True, '"yes"': False, "[1]": False}
    due = {c["class"]: c["valid"] for c in cases_of(mini, "DUE", "EP")}
    assert due["null"] is True and due["impossible-date-feb-30"] is False and due["date-after-maximum"] is False


def test_ep_type_classes_for_numbers_and_path(mini):
    amt = {c["class"] for c in cases_of(mini, "AMT", "EP") if not c["valid"]}
    assert {"type-non-numeric-string", "type-boolean-instead-of-number", "type-array",
            "type-number-overflow-1e400", "type-null", "below-range"} <= amt
    tid = [c for c in cases_of(mini, "TID", "EP") if not c["valid"]]
    assert all(isinstance(c["value"], (str, int)) for c in tid)
    assert {c["value"] for c in tid if c["class"].startswith("type-")} == {"abc", "1.5"}   # path values are text


def test_domain_invalid_value_flips_bva_validity(mini):
    at = next(c for c in cases_of(mini, "LOC", "BVA") if c["point"] == "AT")
    assert at["value"] == 1 and at["valid"] is False and at["expected_status"] == 400 and at["domain_note"]


def test_bva_can_be_disabled_and_inputs_skipped(mini):
    assert cases_of(mini, "STORE", "BVA") == []
    assert mini["skipped_inputs"] == [{"operation": "addThing", "input": "recipe", "reason": "out of scope"}]
    assert not [c for c in mini["cases"] if c["input"] == "recipe"]


def test_required_field_omission_case(mini):
    req = cases_of(mini, "AMT", "REQ")
    assert len(req) == 1 and "amount" not in req[0]["request"]["body"] and req[0]["expected_status"] == 400


def test_expected_status_from_validity_and_roles(mini):
    for c in mini["cases"]:
        if c["technique"] in ("EP", "BVA", "REQ"):
            assert c["expected_status"] == (200 if c["valid"] else 400), c["id"]
    roles = {c["role"]: c["expected_status"] for c in mini["cases"] if c["technique"] == "ROLE"}
    assert roles == {"manager": 200, "clerk": 403}
    auth = {c["auth"]: c["expected_status"] for c in mini["cases"] if c["technique"] == "AUTH"}
    assert auth == {"none": 401, "invalid": 401, "valid": 200}
    meth = [c for c in mini["cases"] if c["technique"] == "METH"]
    assert len(meth) == 1 and meth[0]["send_method"] == "PUT" and meth[0]["expected_status"] == 405


def test_content_type_cases_only_for_operations_with_body(mini):
    ct = {c["id"].split("-")[-1] for c in mini["cases"] if c["technique"] == "CT"}
    assert {"PLAIN", "MISSING", "CHARSET", "JSON", "BODY"} == ct


def test_one_changed_input_per_case(mini):
    base = MINI["paths"]["/things/{thingId}/add"]["post"]["x-sqe-base"]
    for c in mini["cases"]:
        if c["technique"] not in ("EP", "BVA") or c["input"] is None:
            continue
        req = c["request"]
        diff = [k for k in set(req["path"]) | set(base["path"]) if req["path"].get(k) != base["path"].get(k)]
        diff += [k for k in set(req["body"]) | set(base["body"]) if req["body"].get(k, "<absent>") != base["body"].get(k, "<absent>")]
        assert diff in ([c["input"]], []), (c["id"], diff)     # [] = valid class equal to the base value


def test_deterministic_and_unique_ids():
    spec = g.load_spec(SPEC_PATH)
    a, b = g.dump(g.generate(spec, SPEC_PATH.name)), g.dump(g.generate(g.load_spec(SPEC_PATH), SPEC_PATH.name))
    assert a == b
    ids = [c["id"] for c in json.loads(a)["cases"]]
    assert len(ids) == len(set(ids))


def test_committed_generated_file_is_up_to_date():
    expected = g.dump(g.generate(g.load_spec(SPEC_PATH), SPEC_PATH.name))
    assert DATA_PATH.read_text(encoding="utf-8") == expected, "run: python tests/team/api/generator/generate.py"


def test_every_spec_input_is_generated_or_explicitly_skipped():
    spec = g.load_spec(SPEC_PATH)
    data = g.generate(spec, SPEC_PATH.name)
    for path, method, op in g.iter_operations(spec):
        for inp in g.collect_inputs(spec, op):
            got = [c for c in data["cases"] if c["operation"] == op["operationId"] and c["input"] == inp["name"]]
            skipped = [s for s in data["skipped_inputs"] if s["operation"] == op["operationId"] and s["input"] == inp["name"]]
            assert got or skipped, f"{op['operationId']}.{inp['name']} has no cases"
            if got:
                assert any(c["valid"] for c in got) or inp["in"] == "body", inp["name"]
                assert any(not c["valid"] for c in got), f"{inp['name']} has no invalid class"


def test_known_defect_patterns_all_match_something():
    """The defect register must not contain patterns that match no test (stale entries)."""
    import fnmatch
    import pathlib
    import re
    from support.data import load_known_defects
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    ids = {c["id"] for c in data["cases"]}
    for f in (pathlib.Path(__file__).parents[1] / "api").glob("test_*.py"):
        ids |= set(re.findall(r'"(API-[A-Z0-9-]+)"', f.read_text(encoding="utf-8")))
    ids |= {f"API-DT-BR03-{r}" for r in ("C4",)}
    for did, d in load_known_defects().items():
        for pat in d.get("cases", []):
            assert any(fnmatch.fnmatchcase(i, pat) for i in ids), f"{did}: pattern {pat} matches no test"


def test_valid_example_breaking_a_new_limit_becomes_invalid():
    spec = copy.deepcopy(MINI)
    props = spec["paths"]["/things/{thingId}/add"]["post"]["requestBody"]["content"]["application/json"]["schema"]["properties"]
    props["count"]["x-sqe-valid"] = [{"name": "big", "value": 50}]
    c = next(c for c in g.generate(spec)["cases"] if c["class"] == "big")
    assert c["valid"] is False and c["expected_status"] == 400 and c["note"] == "violates maximum 2"
    assert c["id"].endswith("-I-BIG")
