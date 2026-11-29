"""Repeated requests (A-01) and cross-workflow integration W1 <-> W2 via the shared record (A-02)."""
import pytest

from support.client import snapshot
from support.marks import case, defect

KB, MOUSE = 1, 2


def journal_consistent(s):
    """Sum of ACTIVE booking amounts must equal the stock the API reports."""
    active = sum(float(b["amount"]) for b in s["active_bookings"])
    return abs(active - s["stock_amount"]) < 1e-6, active


# ----------------------------------------------------------------------------- duplicates (A-01)
@pytest.mark.duplicates
@defect("D-A2-09")
@case("API-DUP-01", "FR-01")
def test_identical_purchase_sent_twice(api):
    body = {"amount": 10, "best_before_date": "2030-01-01", "price": 2.5, "location_id": 3}
    r1, r2 = api.add(KB, body), api.add(KB, body)
    s = snapshot(api, KB)
    assert r1.status == 200
    # A-01: a retried identical request must not book the goods twice
    assert s["booking_count"] == 1 and s["stock_amount"] == 10, \
        f"second request -> {r2.status}; bookings={s['booking_count']} stock={s['stock_amount']}"


@pytest.mark.duplicates
@defect("D-A2-09")
@case("API-DUP-02", "FR-05")
def test_identical_consume_sent_twice(api):
    r1, r2 = api.consume(MOUSE, {"amount": 1}), api.consume(MOUSE, {"amount": 1})
    s = snapshot(api, MOUSE)
    assert r1.status == 200
    assert s["booking_count"] == 2 and s["stock_amount"] == 4, \
        f"second request -> {r2.status}; bookings={s['booking_count']} stock={s['stock_amount']}"


@pytest.mark.duplicates
@case("API-DUP-03", "FR-09", "BR-04")
def test_undo_sent_twice_reverts_once(api):
    p = api.add(KB, {"amount": 10}).body[0]
    r1, r2 = api.undo_booking(p["id"]), api.undo_booking(p["id"])
    s = snapshot(api, KB)
    assert (r1.status, r2.status) == (204, 400)
    assert s["stock_amount"] == 0 and s["booking_count"] == 1


@pytest.mark.duplicates
@case("API-DUP-04", "FR-09", "BR-04")
def test_undo_transaction_sent_twice(api):
    p = api.add(KB, {"amount": 10}).body[0]
    r1, r2 = api.undo_transaction(p["transaction_id"]), api.undo_transaction(p["transaction_id"])
    assert (r1.status, r2.status) == (204, 400)
    assert snapshot(api, KB)["stock_amount"] == 0


@pytest.mark.duplicates
@case("API-DUP-05", "FR-06", "BR-01")
def test_rejected_consume_sent_twice_changes_nothing(api):
    before = snapshot(api, MOUSE)
    r1, r2 = api.consume(MOUSE, {"amount": 6}), api.consume(MOUSE, {"amount": 6})
    after = snapshot(api, MOUSE)
    assert (r1.status, r2.status) == (400, 400)
    assert after["bookings"] == before["bookings"] and after["stock_amount"] == 5


@pytest.mark.duplicates
@case("API-DUP-06", "FR-11")
def test_repeated_reads_are_safe(api):
    a, b = api.product(MOUSE), api.product(MOUSE)
    assert a.status == b.status == 200 and a.body["stock_amount"] == b.body["stock_amount"] == 5
    e1, e2 = api.entries(MOUSE), api.entries(MOUSE)
    assert e1.body == e2.body


# ----------------------------------------------------------------------------- cross-workflow
@pytest.mark.cross_workflow
@case("API-XW-01", "FR-01", "FR-05", "FR-06", "FR-11", "BR-01")
def test_worked_example_purchase_consume_reject(api):
    s0 = snapshot(api, KB)
    assert s0["stock_amount"] == 0 and s0["booking_count"] == 0
    assert api.add(KB, {"amount": 10}).status == 200
    s1 = snapshot(api, KB)
    assert s1["stock_amount"] == 10 and s1["booking_count"] == 1
    assert api.consume(KB, {"amount": 4}).status == 200
    s2 = snapshot(api, KB)
    assert s2["stock_amount"] == 6 and s2["booking_count"] == 2
    r = api.consume(KB, {"amount": 7})
    assert r.status == 400 and r.error_message.startswith("Amount to be consumed cannot be > current unopened stock amount")
    s3 = snapshot(api, KB)
    assert s3["stock_amount"] == 6 and s3["bookings"] == s2["bookings"] and s3["entries"] == s2["entries"]
    assert journal_consistent(s3)[0]


@pytest.mark.cross_workflow
@case("API-XW-02", "FR-05", "FR-01")
def test_consume_uses_first_due_first_out(api):
    api.add(KB, {"amount": 5, "best_before_date": "2030-01-01"})
    api.add(KB, {"amount": 5, "best_before_date": "2029-01-01"})
    r = api.consume(KB, {"amount": 6})
    assert r.status == 200
    assert [(b["best_before_date"], b["amount"]) for b in r.body] == [("2029-01-01", -5), ("2030-01-01", -1)]
    s = snapshot(api, KB)
    assert [(e["best_before_date"], e["amount"]) for e in s["entries"]] == [("2030-01-01", 4)]


@pytest.mark.cross_workflow
# D-A2-08 fixed (UndoBooking fix PR): this test used @defect("D-A2-08") = xfail(strict=True) until then.
@case("API-XW-03", "FR-09", "BR-04")
def test_undo_purchase_after_partial_consume_keeps_journal_consistent(api):
    p = api.add(KB, {"amount": 10}).body[0]
    assert api.consume(KB, {"amount": 4}).status == 200
    r = api.undo_booking(p["id"])
    s = snapshot(api, KB)
    ok, active_sum = journal_consistent(s)
    assert r.status == 400 and ok, \
        f"undo -> {r.status}; stock_amount={s['stock_amount']} but active bookings sum to {active_sum}"


@pytest.mark.cross_workflow
@case("API-XW-04", "FR-09", "FR-05")
def test_undone_consume_makes_stock_consumable_again(api):
    api.add(KB, {"amount": 10})
    c = api.consume(KB, {"amount": 4}).body[0]
    assert api.undo_booking(c["id"]).status == 204
    assert snapshot(api, KB)["stock_amount"] == 10
    assert api.consume(KB, {"amount": 10}).status == 200
    s = snapshot(api, KB)
    assert s["stock_amount"] == 0 and s["entries"] == [] and journal_consistent(s)[0]


@pytest.mark.cross_workflow
@case("API-XW-05", "FR-09", "BR-04")
def test_undo_in_reverse_order_is_allowed(api):
    p = api.add(KB, {"amount": 10}).body[0]
    c = api.consume(KB, {"amount": 4}).body[0]
    assert api.undo_booking(c["id"]).status == 204
    assert api.undo_booking(p["id"]).status == 204
    s = snapshot(api, KB)
    assert s["stock_amount"] == 0 and s["active_bookings"] == [] and journal_consistent(s)[0]


@pytest.mark.cross_workflow
@case("API-XW-06", "FR-10", "FR-01", "FR-05")
def test_clerk_purchases_manager_consumes(api):
    clerk = api.as_role("clerk")
    r = clerk.add(KB, {"amount": 3})
    assert r.status == 200 and int(r.body[0]["user_id"]) == 3
    denied = clerk.consume(KB, {"amount": 1})
    assert denied.status == 403 and denied.error_message == "Permission missing: STOCK_CONSUME"
    assert snapshot(api, KB)["stock_amount"] == 3
    c = api.consume(KB, {"amount": 1})
    assert c.status == 200 and int(c.body[0]["user_id"]) == 2
    assert snapshot(api, KB)["stock_amount"] == 2


@pytest.mark.cross_workflow
@case("API-XW-07", "FR-08", "FR-06")
def test_consume_restricted_to_location(api):
    api.add(KB, {"amount": 5, "location_id": 3})
    api.add(KB, {"amount": 5, "location_id": 4})
    before = snapshot(api, KB)
    r = api.consume(KB, {"amount": 6, "location_id": 3})
    assert r.status == 400 and snapshot(api, KB)["bookings"] == before["bookings"]
    assert api.consume(KB, {"amount": 5, "location_id": 3}).status == 200
    s = snapshot(api, KB)
    assert [(int(e["location_id"]), e["amount"]) for e in s["entries"]] == [(4, 5)]


@pytest.mark.cross_workflow
@case("API-XW-08", "FR-08", "FR-05")
def test_consume_specific_stock_entry_overrides_fifo(api):
    api.add(KB, {"amount": 5, "best_before_date": "2029-01-01"})
    later = api.add(KB, {"amount": 5, "best_before_date": "2031-01-01"}).body[0]["stock_id"]
    r = api.consume(KB, {"amount": 1, "stock_entry_id": later})
    assert r.status == 200 and r.body[0]["stock_id"] == later
    amounts = {e["best_before_date"]: e["amount"] for e in snapshot(api, KB)["entries"]}
    assert amounts == {"2029-01-01": 5, "2031-01-01": 4}
