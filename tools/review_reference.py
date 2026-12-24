"""Read-only evidence review for controlled before/after runs. No ledger access."""
import argparse
import csv
import json
import math
from datetime import date
from pathlib import Path

IDS = ("order", "asset", "reference", "calibration", "protocol", "shaft_meter")
FIELDS = (*IDS, "session", "date", "point", "rate", "rpm", "temperature_c", "torque_nm", "kw")
VARIABLES = ("rate", "rpm", "temperature_c")
DAYS = 4


def require(valid, reason):
    if not valid:
        raise ValueError(reason)


def number(value, positive=True):
    if isinstance(value, bool) or not isinstance(value, (str, float, int)):
        raise ValueError("expected numeric reading")
    x = float(value)
    require(math.isfinite(x) and (not positive or x > 0), "invalid reading or bound")
    return x


def label(x):
    require(isinstance(x, str) and x.strip() and x == x.strip(), "missing or ambiguous identifier")
    return x


def review(plan, rows):
    """All bounds are absolute, per reading, and fixed in the supplied plan."""
    require(isinstance(plan, dict), "expected plan object")
    for field in (*IDS, "site_meter", "bound_source"):
        label(plan[field])
    require(len({plan[k].casefold() for k in ("reference", "site_meter", "shaft_meter")}) == 3,
            "same meter")
    require(plan["controlled"] is True, "uncontrolled duty")
    start, end = (date.fromisoformat(label(plan[k])) for k in ("work_start", "work_end"))
    require(start <= end, "reversed work dates")
    scheduled = plan["dates"]
    require(isinstance(scheduled, list) and len(scheduled) == 2*DAYS, "invalid schedule")
    scheduled = {date.fromisoformat(label(d)) for d in scheduled}
    require(len(scheduled) == 2*DAYS, "duplicate date")
    points = plan["points"]
    require(isinstance(points, dict) and len(points) == 2, "need two planned points")
    bands, bounds = {}, {}
    shaft = {}
    for name, point in points.items():
        label(name)
        require(isinstance(point, dict), "expected point object")
        bands[name] = {}
        for k in VARIABLES:
            target = number(point[k], k != "temperature_c")
            tolerance = number(point[k + "_tol"])
            bands[name][k] = target - tolerance, target + tolerance
        target_power = number(point["torque_nm"])*number(point["rpm"])
        require(0 < target_power < math.inf, "invalid shaft target")
        shaft[name] = (target_power, number(point["shaft_error_fraction"]),
                       number(point["kw_per_fraction"]), number(point["residual_kw"]))
        bounds[name] = number(point["meter_kw"]) + number(point["duty_kw"])
        require(math.isfinite(bounds[name]), "invalid combined bound")
    low, high = sorted(b["rate"] for b in bands.values())
    require(low[1] < high[0], "overlapping output bands")

    sessions, days = {}, {"before": {}, "after": {}}
    for row in rows:
        require(set(row) == set(FIELDS), "unexpected or incomplete fields")
        require(all(row[k] == plan[k] for k in IDS), "identity or calibration changed")
        when = date.fromisoformat(label(row["date"]))
        require(when < start or when > end, "work period excluded")
        require(when in scheduled, "unplanned date")
        phase = "before" if when < start else "after"
        sid = label(row["session"])
        require(sessions.setdefault(sid, when) == when, "session reused")
        block = days[phase].setdefault(when, {})
        name = row["point"]
        require(name in bands and name not in block, "unknown or duplicate point")
        require(not block or next(iter(block.values()))[0] == sid, "split session")
        for k, (lo, hi) in bands[name].items():
            require(lo <= number(row[k], k != "temperature_c") <= hi, k + " outside plan")
        # Compare torque times speed. The conversion to watts cancels in the ratio.
        target, error, sensitivity, residual = shaft[name]
        mismatch = abs(number(row["torque_nm"])*number(row["rpm"])/target - 1)
        require((mismatch + error)*sensitivity + residual <= number(points[name]["duty_kw"]),
                "shaft load outside budget")
        kw = number(row["kw"])
        require(kw > bounds[name] and math.isfinite(kw + bounds[name]), "unusable power range")
        block[name] = (sid, kw)

    margins = {}
    for name, bound in bounds.items():
        windows = {}
        for phase, records in days.items():
            require(len(records) == DAYS and all(set(r) == set(points) for r in records.values()),
                    "need four complete days on each side")
            values = [r[name][1] for r in records.values()]
            require(max(values) - min(values) <= 2*bound, "scatter exceeds declared bound")
            windows[phase] = min(values) - bound, max(values) + bound
        # Even the weakest comparison must clear both error budgets.
        margin = windows["before"][0] - windows["after"][1]
        margins[name] = round(margin, 9)
    supported = all(v > 0 for v in margins.values())
    return {"status": "supported" if supported else "inconclusive",
            "lower_margin_kw": margins, "scope": "controlled points only", "ledger_write": False}


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate plan field")
    return obj


def load_review(plan_path, readings_path):
    plan = json.loads(plan_path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
    with readings_path.open(encoding="utf-8-sig", newline="") as stream:
        data = csv.DictReader(stream, strict=True)
        require(tuple(data.fieldnames or ()) == FIELDS, "invalid CSV header")
        return review(plan, data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("readings", type=Path)
    args = parser.parse_args()
    try:
        result = load_review(args.plan, args.readings)
    except (ValueError, KeyError, TypeError, OverflowError, OSError, csv.Error) as exc:
        print(json.dumps({"status": "invalid", "reason": str(exc), "ledger_write": False}))
        return 2
    print(json.dumps(result, allow_nan=False))
    return 0 if result["status"] == "supported" else 1


if __name__ == "__main__":
    raise SystemExit(main())
