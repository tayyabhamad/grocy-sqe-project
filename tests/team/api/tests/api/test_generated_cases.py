"""Data-driven API tests: every case comes from generated/test_data.json (generator output).

No test value is written here - change the spec, regenerate, and these tests change with it.
  test_input_partition : EP + 3-point BVA + required-field omission, ONE non-base input per case
  test_protocol        : content type / malformed JSON, authentication, authorisation per role,
                         undocumented HTTP method
Every case reads the shared record back before and after the request (support/runner.py).
"""
import pytest

from support.data import load_data, known_defect_for, DATA_PATH
from support.runner import CaseRunner

DATA = load_data()
INPUT_TECHNIQUES = {"EP", "BVA", "REQ"}
PROTOCOL_TECHNIQUES = {"CT", "AUTH", "ROLE", "METH"}


def params(techniques):
    out = []
    for case in DATA["cases"]:
        if case["technique"] not in techniques:
            continue
        marks = [pytest.mark.generated]
        d = known_defect_for(case["id"])
        if d:
            marks += [pytest.mark.known_defect(d["id"]),
                      pytest.mark.xfail(strict=True, reason=f"{d['id']}: {d['title']}")]
        out.append(pytest.param(case, id=case["id"], marks=marks))
    return out


@pytest.fixture
def case_runner(api):
    return CaseRunner(api, DATA)


@pytest.mark.parametrize("case", params(INPUT_TECHNIQUES))
def test_input_partition(case, case_runner):
    case_runner.run(case)


@pytest.mark.parametrize("case", params(PROTOCOL_TECHNIQUES))
def test_protocol(case, case_runner):
    case_runner.run(case)


def test_generated_data_matches_spec():
    """The generated file must be up to date with the spec it claims to come from."""
    import hashlib, json
    from support.data import load_spec, SPEC_PATH
    spec = load_spec(SPEC_PATH)
    digest = hashlib.sha256(json.dumps(spec, sort_keys=True, default=str).encode()).hexdigest()
    assert DATA["spec"]["sha256"] == digest, f"{DATA_PATH} is stale - run generator/generate.py"
