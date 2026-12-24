"""Operator checklists. Event IDs and per-motor evidence are never merged."""
from .engine import IDLE_KINDS


def key(alert):
    # A new detection minute, rule or critical condition always has its own card.
    if alert["kind"] in IDLE_KINDS and alert["severity"] != "critical":
        return (alert["kind"], alert["t_raised"] if "t_raised" in alert else alert["t"])
    return ("single", alert["id"])


def batches(alerts):
    groups = {}
    for item in alerts:
        groups.setdefault(key(item), []).append(item)
    # Rank critical conditions first, then the most costly concurrent idle work.
    for group in groups.values():
        group.sort(key=lambda a: (bool(a.get("ack_by")), -(a.get("cost") or 0), a["id"]))
    return sorted(groups.values(), key=lambda g: (
        g[0]["severity"] != "critical", g[0]["kind"] in IDLE_KINDS,
        -sum(a.get("cost") or 0 for a in g), -max(a["id"] for a in g)))
