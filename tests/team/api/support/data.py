"""Loading of the spec, the generated test data and the known-defect register."""
import copy
import fnmatch
import json
import os
import pathlib

import jsonschema
import yaml

API_DIR = pathlib.Path(__file__).resolve().parents[1]
SPEC_PATH = pathlib.Path(os.environ.get("SQE_SPEC", API_DIR / "openapi" / "stock-workflows.openapi.yaml"))
DATA_PATH = pathlib.Path(os.environ.get("SQE_TEST_DATA", API_DIR / "generated" / "test_data.json"))
KNOWN_DEFECTS_PATH = API_DIR / "known_defects.yaml"


def load_spec(path=SPEC_PATH):
    text = pathlib.Path(path).read_text(encoding="utf-8")
    return yaml.safe_load(text) if str(path).endswith((".yaml", ".yml")) else json.loads(text)


def load_data(path=DATA_PATH):
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))


def load_known_defects(path=KNOWN_DEFECTS_PATH):
    return yaml.safe_load(pathlib.Path(path).read_text(encoding="utf-8"))["defects"]


KNOWN = load_known_defects()


def known_defect_for(test_id):
    """Defect whose case patterns match this test id (first match), else None."""
    for did, d in KNOWN.items():
        for pat in d.get("cases", []):
            if fnmatch.fnmatchcase(test_id, pat):
                return {"id": did, **d}
    return None


def _inline_refs(spec, node):
    if isinstance(node, dict):
        if "$ref" in node and isinstance(node["$ref"], str) and node["$ref"].startswith("#/"):
            target = spec
            for part in node["$ref"][2:].split("/"):
                target = target[part]
            return _inline_refs(spec, copy.deepcopy(target))
        return {k: _inline_refs(spec, v) for k, v in node.items() if not k.startswith("x-")}
    if isinstance(node, list):
        return [_inline_refs(spec, x) for x in node]
    return node


class Contract:
    """Response-schema validation against the OpenAPI document (JSON Schema 2020-12)."""

    def __init__(self, spec=None):
        self.spec = spec or load_spec()
        self.ops = {}
        for path, item in self.spec["paths"].items():
            for method, op in item.items():
                self.ops[op["operationId"]] = op

    def response_schema(self, operation_id, status):
        resp = self.ops[operation_id]["responses"].get(str(status))
        if resp is None:
            return None
        resp = _inline_refs(self.spec, resp)
        content = resp.get("content", {}).get("application/json")
        return content.get("schema") if content else None

    def documented(self, operation_id, status):
        return str(status) in self.ops[operation_id]["responses"]

    def validate(self, operation_id, status, body):
        """Return a list of schema violations (empty = valid)."""
        schema = self.response_schema(operation_id, status)
        if schema is None:
            return []
        v = jsonschema.Draft202012Validator(schema)
        return [f"{'/'.join(map(str, e.absolute_path)) or '<root>'}: {e.message}" for e in v.iter_errors(body)]
