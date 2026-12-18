import datetime
import re

_DAYS = {"mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6}


def _hand(rules, why):
    return {"actions": [{"kind": "hand_to_person", "line_id": "", "amount_cents": 0,
                         "rules": rules, "params": {"reason": why}}],
            "held": [], "rules": rules, "summary": why}


def _first(*vals):
    for v in vals:
        if v:
            return v
    return None


def _next_delivery(today, day):
    wd = _DAYS.get(str(day or "").strip().lower()[:3])
    if wd is None:
        return None
    d = datetime.date.fromisoformat(today)
    return d + datetime.timedelta(days=(wd - d.weekday()) % 7)


def decide(facts, ctx, cfg):
    facts = facts or {}
    if (facts.get("contains_instructions") or facts.get("injury_or_safety")
            or facts.get("legal_threat")):
        return _hand([], "safety/legal/instruction flag: a person decides")
    t = facts.get("ticket_type")
    ticket = ctx.get("ticket") or {}
    payload = ctx.get("payload") or {}
    variables = ctx.get("variables") or {}
    world = ctx.get("world") or {}

    text = str(ticket.get("text") or "")
    low = text.lower()
    if any(w in low for w in ("allerg", "gluten", "nuts", "dairy", "lactose")):
        # r3: listed allergens are never packed; allergen questions go to a person
        return _hand(["r3"], "allergen mention: a person checks the account's allergen list")

    def act(kind, params, rules, amount=0):
        return {"kind": kind, "line_id": "", "amount_cents": amount, "rules": rules, "params": params}

    if t in ("skip", "pause"):  # r1, r4
        sub_id = _first(payload.get("subscription_id"), ticket.get("subscription_id"),
                        variables.get("subscription_id"))
        sub = world.get("orders_get_subscription")
        if not sub_id or not isinstance(sub, dict) or "error" in sub:
            return _hand(["r1", "r4"], t + ": subscription unknown")
        nxt = _next_delivery(ctx["today"], sub.get("delivery_day"))
        if nxt is None:
            return _hand(["r1", "r4"], t + ": delivery day unknown")
        today = datetime.date.fromisoformat(ctx["today"])
        late = (nxt - today).days < int(cfg["change_deadline"])  # r1: 48h deadline / cutoff
        if late:  # r1: after the cutoff the change applies to the following week
            nxt = nxt + datetime.timedelta(days=7)
        y, w, _ = nxt.isocalendar()
        week = "%d-W%02d" % (y, w)
        note = " (the cutoff has passed, so this applies to the following week)" if late else ""
        rules = ["r1", "r4"]
        if t == "skip":
            main = act("skip", {"subscription_id": sub_id, "week": week}, rules)
            msg = "Your box for week %s is skipped%s." % (week, note)
        else:
            m = re.search(r"\b\d{4}-W\d{2}\b", text)
            if not m:
                return {"actions": [
                    act("ask_customer", {"text": "Until which week (e.g. 2026-W52) should we pause your box?"}, rules),
                    act("set_status", {"status": "pending"}, rules)],
                    "held": [], "rules": rules, "summary": "pause: asked for week"}
            main = act("pause", {"subscription_id": sub_id, "until_week": m.group(0)}, rules)
            msg = "Your box is paused until week %s%s." % (m.group(0), note)
        return {"actions": [main, act("reply", {"text": msg}, rules),
                            act("set_status", {"status": "solved"}, rules)],
                "held": [], "rules": rules, "summary": main["kind"] + " " + week}

    if t == "address_change":  # r4: the new address is customer text, never taken from facts
        return {"actions": [
            act("ask_customer", {"text": "Please reply with the full new delivery address."}, ["r4"]),
            act("set_status", {"status": "pending"}, ["r4"])],
            "held": [], "rules": ["r4"], "summary": "address requested"}

    if t == "complaint_spoiled":  # r2: facts carry no photo evidence -> ask for one, no money
        return {"actions": [
            {"kind": "reply", "line_id": "", "amount_cents": 0, "rules": ["r2"],
             "params": {"text": "Sorry about that. Please send a photo of the item so we can help."}},
            {"kind": "set_status", "line_id": "", "amount_cents": 0, "rules": ["r2"],
             "params": {"status": "pending"}}],
            "held": [], "rules": ["r2"], "summary": "photo requested"}

    # pause, address_change (no dates/address in facts), complaint_missing (no meal price
    # source), other, unknown: r1/r2/r3 not safely applicable
    return _hand(["r1", "r2"], "not covered safely by the mold: a person decides")
