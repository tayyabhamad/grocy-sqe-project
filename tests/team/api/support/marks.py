"""Markers for hand-written tests: test-case id + requirement links, and known defects."""
import pytest

from .data import KNOWN


def case(case_id, *requirements):
    """@case("API-ST-01", "BR-04", "FR-09") - id and FR/BR links recorded in case-results.json."""
    return pytest.mark.case_id(case_id, *requirements)


def defect(defect_id):
    """Mark a test that exposes a registered defect: known_defect + xfail(strict=True)."""
    d = KNOWN[defect_id]

    def deco(f):
        f = pytest.mark.known_defect(defect_id)(f)
        return pytest.mark.xfail(strict=True, reason=f"{defect_id}: {d['title']}")(f)

    return deco
