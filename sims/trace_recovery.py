"""Check duration adjustments on every changed factory, with truth used only after replay."""
import csv
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from kaan.site import default_site
from kaan.twin.plant import PlantTwin
from sims.analyse_stops import unassisted
from sims.trace_credit_cases import trace

RESULTS = Path(__file__).with_name("results")


def replay(key):
    seed, case = key
    with (RESULTS.parents[1]/"docs/verification/archived_stops.csv").open(encoding="utf8",newline="") as f:
        prior = {(s["asset"],int(s["meter_saw_stop"])):s for s in csv.DictReader(f)
                 if int(s["seed"])==seed and s["case"]==case}
    run = trace(seed, case)
    twin = PlantTwin(default_site(), seed=seed, health=False)
    restored = []
    for stop in run["stop_evidence"]:
        if "restored_min" not in stop:
            continue
        off = stop["meter_saw_stop"]
        minutes, energy = unassisted(twin, stop["asset"], off)
        # A restart, gap or production boundary may have ended both windows early.
        earlier = min(round(stop["before_restore_min"]), stop["minutes"])
        original = prior[stop["asset"],off]
        if float(original["minutes"]) != earlier or float(original["kw"]) != stop["kw"]:
            raise ValueError(("archived stop disagrees", key, off))
        restored.append(dict(stop, previous_minutes=earlier, previous_kwh=float(original["kwh"]),
                             unassisted_minutes=minutes, unassisted_kwh=energy))
    return dict(seed=seed, case=case, changes=restored)


def main():
    with (RESULTS/"paired.csv").open(encoding="utf8", newline="") as f:
        keys = [(int(r["seed"]),r["case"]) for r in csv.DictReader(f)
                if abs(float(r["after_after_shift_bias_kwh"])-float(r["before_after_shift_bias_kwh"])) > 1e-6]
    with ProcessPoolExecutor(max_workers=6) as jobs:
        rows = list(jobs.map(replay, keys))
    (RESULTS/"duration_recovery.json").write_text(json.dumps(rows, indent=2), encoding="utf8")
    stops = [s for row in rows for s in row["changes"] if s["previous_minutes"] != s["minutes"]]
    print(len(keys), "changed shift subtotals,", len(stops), "changed stops")
    for key in ("previous_kwh","kwh"):
        errors = [s[key]-s["unassisted_kwh"] for s in stops]
        print(key, "excess", sum(max(0.,x) for x in errors), "shortfall",sum(max(0.,-x) for x in errors))


if __name__ == "__main__":
    main()
