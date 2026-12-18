def to_call(action, subject, order_id):
    kind = action["kind"]
    p = action.get("params") or {}
    if kind == "skip":
        return "subscription_skip", {"subscription_id": p.get("subscription_id"), "week": p.get("week")}
    if kind == "pause":
        return "subscription_pause", {"subscription_id": p.get("subscription_id"), "until_week": p.get("until_week")}
    return None
