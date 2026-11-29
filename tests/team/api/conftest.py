"""Root conftest of the Area 2 suite: call recording + result export for the coverage tool.

After the session the following files are written to tests/team/api/test-results/ (git-ignored;
tools/run_area2.py copies them to docs/sqe/evidence/area2/):
  api-calls.json   every HTTP call (method, route template, status, auth, role, purpose, case id)
  case-results.json  outcome per test (passed / failed / xfailed / xpassed / skipped) + case id + markers
  case-log.json    request / response / read-back evidence of every generated case
"""
import json
import os
import pathlib

import pytest

from support.client import RECORDER
from support import runner

RESULTS_DIR = pathlib.Path(os.environ.get("SQE_RESULTS_DIR", pathlib.Path(__file__).parent / "test-results"))
_outcomes = {}


def _case_id(item):
    m = item.get_closest_marker("case_id")
    if m:
        return m.args[0]
    cs = getattr(item, "callspec", None)
    if cs is not None and "case" in cs.params and isinstance(cs.params["case"], dict):
        return cs.params["case"]["id"]
    if cs is not None:
        return cs.id
    return None


def _requirements(item):
    cs = getattr(item, "callspec", None)
    if cs is not None and isinstance(cs.params.get("case"), dict):
        return cs.params["case"].get("requirements", [])
    m = item.get_closest_marker("case_id")
    return list(m.args[1:]) if m else []


def pytest_configure(config):
    config.addinivalue_line("markers", "case_id(id): test-case id (API-...) of a hand-written test")


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_setup(item):
    RECORDER.current_test = item.nodeid
    RECORDER.current_case = _case_id(item)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    if rep.when == "call" or (rep.when == "setup" and rep.outcome != "passed"):
        if hasattr(rep, "wasxfail"):
            state = "xfailed" if rep.outcome == "skipped" else "xpassed"
        else:
            state = rep.outcome
        kd = item.get_closest_marker("known_defect")
        _outcomes[item.nodeid] = {
            "nodeid": item.nodeid, "case_id": _case_id(item), "outcome": state,
            "known_defect": kd.args[0] if kd else None,
            "markers": sorted({m.name for m in item.iter_markers()} - {"parametrize", "xfail", "known_defect", "case_id"}),
            "requirements": _requirements(item),
        }


def pytest_sessionfinish(session, exitstatus):
    if not RECORDER.calls and not _outcomes:
        return
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    (RESULTS_DIR / "api-calls.json").write_text(json.dumps(RECORDER.calls, indent=0), encoding="utf-8")
    (RESULTS_DIR / "case-results.json").write_text(json.dumps(list(_outcomes.values()), indent=1), encoding="utf-8")
    if runner.CASE_LOG:
        (RESULTS_DIR / "case-log.json").write_text(json.dumps(runner.CASE_LOG, indent=1), encoding="utf-8")
