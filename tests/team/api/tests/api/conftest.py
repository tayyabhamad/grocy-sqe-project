"""Fixtures for tests that talk to the running Grocy instance."""
import pytest
import requests

from support.client import Api, BASE_URL, KEYS, reset_instance
from support import runner


def pytest_collection_modifyitems(config, items):
    for item in items:
        if "/tests/api/" in str(item.fspath).replace("\\", "/"):
            item.add_marker(pytest.mark.api)


@pytest.fixture(scope="session", autouse=True)
def grocy_instance():
    """Fail fast with a clear message when the instance is not running; learn the server's 'today'."""
    try:
        r = requests.get(BASE_URL + "/api/stock/products/1", headers={"GROCY-API-KEY": KEYS["manager"]}, timeout=10)
    except requests.RequestException as e:  # pragma: no cover - environment problem
        pytest.exit(f"Grocy instance not reachable at {BASE_URL} ({e}). Start it: "
                    f"python -I tests/team/scripts/grocyctl.py up api 18081", returncode=3)
    if r.status_code != 200:
        pytest.exit(f"Grocy instance at {BASE_URL} answered {r.status_code}; is it seeded?", returncode=3)
    # The server's date (PHP time zone) is the reference for "today" in BR-02 expectations.
    reset_instance()
    a = Api(purpose="fixture")
    b = a.add(1, {"amount": 1})
    assert b.status == 200, b
    runner.SERVER_TODAY["date"] = b.body[0]["purchased_date"]
    reset_instance()
    yield


@pytest.fixture(autouse=True)
def golden_db():
    """Every test starts from the seeded golden database (grocyctl reset)."""
    reset_instance()
    yield


@pytest.fixture
def api():
    return Api()


@pytest.fixture
def server_today():
    return runner.SERVER_TODAY["date"]
