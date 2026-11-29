"""Controlled failure-and-recovery tests for the state-changing operations of W1 and W2.

Scenario (per workflow):
  1. start from the golden seeded data (fresh_instance fixture);
  2. make the storage dependency unavailable *before the write completes* (StorageFault test double:
     SQLite triggers that abort every write to the ``stock`` table);
  3. send the normal business request (purchase / consume) and check the failure is reported;
  4. inspect the persisted state (API stock amount, ``stock`` rows, ``stock_log`` rows);
  5. restore the dependency, retry the same request once, and check the final state
     (correct amount, exactly one booking, no duplicate or orphan records).

The ``*_is_atomic_and_retry_is_clean`` tests assert the CORRECT expectation and are marked
xfail(strict=True) with defect D-PERF-01 because Grocy leaves a partial write. The
``*_observed_behaviour`` tests pin down exactly what Grocy does today, so a change in either
direction is noticed. ``test_transient_lock_is_absorbed`` covers a short outage that the SQLite
busy timeout bridges without any retry.

Run:  python -m pytest tests/team/performance/recovery -v
"""
import threading
import time
import sqlite3

import pytest

from conftest import StorageFault, db_state, save_evidence

KEYBOARD = 1   # SQE Keyboard, stock 0 at start (W1 shared record)
MOUSE = 2      # SQE Mouse, stock 5 at start (one stock row)
PURCHASE = {"amount": 3, "price": 4.5, "transaction_type": "purchase", "best_before_date": "2999-12-31"}
CONSUME = {"amount": 2, "transaction_type": "consume", "spoiled": False}
D_PERF_01 = ("D-PERF-01: stock bookings are not atomic - StockService writes the stock_log row and the "
             "stock row in separate autocommit statements, so a storage failure between them leaves an "
             "orphan booking and the retry duplicates it in the journal")


def _run_purchase_failure_scenario(api, db):
    before = db_state(db, KEYBOARD, api)
    with StorageFault(db, "stock_insert"):
        fail_status, fail_body = api.call("POST", f"/stock/products/{KEYBOARD}/add", PURCHASE)
        during = db_state(db, KEYBOARD, api)
    retry_status, retry_body = api.call("POST", f"/stock/products/{KEYBOARD}/add", PURCHASE)
    after = db_state(db, KEYBOARD, api)
    return before, (fail_status, fail_body), during, (retry_status, retry_body), after


def _run_consume_failure_scenario(api, db):
    before = db_state(db, MOUSE, api)
    with StorageFault(db, "stock_update_delete"):
        fail_status, fail_body = api.call("POST", f"/stock/products/{MOUSE}/consume", CONSUME)
        during = db_state(db, MOUSE, api)
    retry_status, retry_body = api.call("POST", f"/stock/products/{MOUSE}/consume", CONSUME)
    after = db_state(db, MOUSE, api)
    return before, (fail_status, fail_body), during, (retry_status, retry_body), after


def _short(body):
    if isinstance(body, dict):
        return {"error_message": body.get("error_message")}
    return body


# --------------------------------------------------------------------------- W1 purchase

@pytest.mark.xfail(strict=True, reason=D_PERF_01)
def test_w1_purchase_storage_failure_is_atomic_and_retry_is_clean(api, fresh_instance):
    before, (fs, fb), during, (rs, rb), after = _run_purchase_failure_scenario(api, fresh_instance)
    save_evidence("w1_expected_run", {"before": before, "failure": [fs, _short(fb)], "during": during,
                                      "retry": [rs, rb], "after": after})
    assert fs >= 400, "the failed write must be reported to the client"
    # Atomicity: a failed purchase must leave no trace.
    assert during["stock_log_rows"] == before["stock_log_rows"], "failed purchase left a stock_log booking"
    assert during["stock_rows"] == before["stock_rows"]
    # Recovery: one retry after the dependency is back gives exactly one purchase.
    assert rs == 200
    assert after["api_stock_amount"] == before["api_stock_amount"] + PURCHASE["amount"]
    assert len(after["stock_rows"]) == 1
    assert len(after["active_purchase_bookings"]) == 1, "duplicate purchase bookings after retry"
    assert after["orphan_purchase_bookings"] == []
    assert after["journal_net_amount"] == after["stock_sum"]


def test_w1_purchase_storage_failure_observed_behaviour(api, fresh_instance):
    before, (fs, fb), during, (rs, rb), after = _run_purchase_failure_scenario(api, fresh_instance)
    save_evidence("w1_observed_run", {"before": before, "failure": [fs, _short(fb)], "during": during,
                                      "retry": [rs, rb], "after": after})
    # Failure is surfaced to the client, stock itself is untouched ...
    assert fs == 400
    assert "storage unavailable" in fb["error_message"]
    assert during["api_stock_amount"] == before["api_stock_amount"] == 0
    assert during["stock_rows"] == []
    # ... but the journal already contains the purchase: partial write (orphan booking).
    assert len(during["stock_log_rows"]) == len(before["stock_log_rows"]) + 1
    assert len(during["orphan_purchase_bookings"]) == 1
    # After restore + retry the stock amount is right, but the journal holds two purchases of 3.
    assert rs == 200
    assert after["api_stock_amount"] == 3
    assert len(after["stock_rows"]) == 1
    assert len(after["active_purchase_bookings"]) == 2
    assert after["journal_net_amount"] == 6 and after["stock_sum"] == 3
    orphan_id = after["orphan_purchase_bookings"][0]["id"]

    # Manual clean-up is possible: undoing the orphan booking (manager, STOCK_EDIT) removes nothing
    # from stock (it has no stock row) and makes journal and stock agree again.
    us, ub = api.call("POST", f"/stock/bookings/{orphan_id}/undo", {})
    cleaned = db_state(fresh_instance, KEYBOARD, api)
    save_evidence("w1_observed_cleanup", {"undo_orphan": [us, ub], "after_cleanup": cleaned})
    assert us == 204
    assert cleaned["api_stock_amount"] == 3
    assert cleaned["journal_net_amount"] == cleaned["stock_sum"] == 3


# --------------------------------------------------------------------------- W2 consume

@pytest.mark.xfail(strict=True, reason=D_PERF_01)
def test_w2_consume_storage_failure_is_atomic_and_retry_is_clean(api, fresh_instance):
    before, (fs, fb), during, (rs, rb), after = _run_consume_failure_scenario(api, fresh_instance)
    save_evidence("w2_expected_run", {"before": before, "failure": [fs, _short(fb)], "during": during,
                                      "retry": [rs, rb], "after": after})
    assert fs >= 400
    assert during["stock_log_rows"] == before["stock_log_rows"], "failed consume left a stock_log booking"
    assert during["stock_rows"] == before["stock_rows"]
    assert rs == 200
    assert after["api_stock_amount"] == before["api_stock_amount"] - CONSUME["amount"]
    assert len(after["active_consume_bookings"]) == 1, "duplicate consume bookings after retry"
    assert after["journal_net_amount"] == after["stock_sum"]


def test_w2_consume_storage_failure_observed_behaviour(api, fresh_instance):
    before, (fs, fb), during, (rs, rb), after = _run_consume_failure_scenario(api, fresh_instance)
    save_evidence("w2_observed_run", {"before": before, "failure": [fs, _short(fb)], "during": during,
                                      "retry": [rs, rb], "after": after})
    assert fs == 400
    assert "storage unavailable" in fb["error_message"]
    assert during["api_stock_amount"] == before["api_stock_amount"] == 5
    assert during["stock_rows"] == before["stock_rows"]
    assert len(during["active_consume_bookings"]) == 1          # orphan consume booking (-2)
    assert after["api_stock_amount"] == 3                        # retry consumed correctly
    assert len(after["active_consume_bookings"]) == 2            # journal says 4 were consumed
    assert after["journal_net_amount"] == 1 and after["stock_sum"] == 3


# --------------------------------------------------------------------------- transient outage

def test_transient_lock_is_absorbed_without_duplicates(api, fresh_instance):
    """Storage briefly unavailable (exclusive lock held by another process for 2 s): Grocy's PDO
    connection waits (SQLite busy timeout, 60 s default) and then completes exactly one purchase."""
    before = db_state(fresh_instance, KEYBOARD, api)
    locked, release = threading.Event(), threading.Event()

    def hold_lock():
        con = sqlite3.connect(fresh_instance, timeout=30, isolation_level=None)
        con.execute("BEGIN EXCLUSIVE")
        locked.set()
        release.wait(10)
        con.execute("ROLLBACK")
        con.close()

    t = threading.Thread(target=hold_lock)
    t.start()
    locked.wait(10)
    threading.Timer(2.0, release.set).start()
    t0 = time.monotonic()
    status, body = api.call("POST", f"/stock/products/{KEYBOARD}/add", PURCHASE)
    elapsed = time.monotonic() - t0
    t.join()
    after = db_state(fresh_instance, KEYBOARD, api)
    save_evidence("transient_lock_run", {"before": before, "status": status, "elapsed_s": round(elapsed, 3), "after": after})
    assert status == 200
    assert elapsed >= 1.5, "request should have waited for the lock"
    assert after["api_stock_amount"] == 3
    assert len(after["active_purchase_bookings"]) == 1
    assert after["orphan_purchase_bookings"] == []
