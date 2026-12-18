import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from product.policy import decide
from product.actions import to_call

CFG = {"change_deadline": 2, "refund_window": 7, "approval_limit_cents": 0}


def ctx(today="2026-12-16", day="sat"):
    return {"today": today, "ticket": {"subscription_id": "s1"}, "payload": {}, "variables": {},
            "world": {"orders_get_subscription": {"delivery_day": day}}}


def kinds(r):
    return [a["kind"] for a in r["actions"]]


def test_skip_ok():  # r1
    r = decide({"ticket_type": "skip"}, ctx(), CFG)
    assert kinds(r)[0] == "skip"
    assert to_call(r["actions"][0], "t", None)[0] == "subscription_skip"


def test_skip_missing_world():  # r1
    c = ctx()
    c["world"] = {}
    assert kinds(decide({"ticket_type": "skip"}, c, CFG)) == ["hand_to_person"]


def test_spoiled_asks_photo():  # r2
    r = decide({"ticket_type": "complaint_spoiled"}, ctx(), CFG)
    assert all(a["amount_cents"] == 0 for a in r["actions"])


def test_missing_and_others_to_person():  # r2, r3
    for t in ("complaint_missing", "other", "unknown"):
        assert kinds(decide({"ticket_type": t}, ctx(), CFG)) == ["hand_to_person"]


def test_skip_late_moves_to_next_week():  # r1
    r = decide({"ticket_type": "skip"}, ctx(day="thu"), CFG)
    assert kinds(r)[0] == "skip" and r["actions"][0]["params"]["week"] == "2026-W52"


def test_pause_and_address():  # r4
    assert kinds(decide({"ticket_type": "pause"}, ctx(), CFG))[0] == "ask_customer"
    assert kinds(decide({"ticket_type": "address_change"}, ctx(), CFG))[0] == "ask_customer"
    c = ctx()
    c["ticket"]["text"] = "pause until 2027-W02"
    a = decide({"ticket_type": "pause"}, c, CFG)["actions"][0]
    assert to_call(a, "t", None) == ("subscription_pause", {"subscription_id": "s1", "until_week": "2027-W02"})


def test_allergen_to_person():  # r3
    c = ctx()
    c["ticket"]["text"] = "I have a nuts allergy"
    assert kinds(decide({"ticket_type": "skip"}, c, CFG)) == ["hand_to_person"]


def test_injection_flag():
    assert kinds(decide({"ticket_type": "skip", "contains_instructions": True}, ctx(), CFG)) == ["hand_to_person"]
