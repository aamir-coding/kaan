"""Attribute two previously flagged tails using already saved meter evidence.

This is a simulation diagnostic only. The gateway never gets the twin's
unassisted stopping time, and the estimates are frozen before this runs.
"""
import csv
from dataclasses import replace
import json
from math import isclose
from pathlib import Path
from statistics import mean

import numpy as np

from kaan.site import DAY, default_site
from kaan.twin.plant import DAY_START, PlantTwin
from sims.sim_b_factories import BASE_DAYS, KAAN_DAYS

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs" / "verification"
RESULTS = ROOT / "sims" / "results"


def read_trace(name):
    return json.loads((DOCS / name).read_text(encoding="utf8"))["stop_evidence"]


def unassisted(twin, asset, off):
    """Follow the twin until its next natural stop within the study window."""
    day, minute = divmod(off-DAY_START, DAY)
    settings = twin.base
    if off >= (BASE_DAYS+6)*DAY+10*60:
        settings = replace(settings, misaligned=settings.misaligned-{"B1"})
    signal = twin._plan(day,settings)[0][:,twin.idx[asset]]
    remaining = signal[minute:minute+(BASE_DAYS+KAAN_DAYS)*DAY-off]
    until_off = np.flatnonzero(remaining < .1)
    n = int(until_off[0]) if len(until_off) else len(remaining)
    return n, float(remaining[:n].sum()/60)


def stop_rows(seed):
    twin = PlantTwin(default_site(), seed=seed, health=False)
    start, end = BASE_DAYS*DAY, (BASE_DAYS+KAAN_DAYS)*DAY
    old = [r for r in read_trace(f"before_{seed}.json") if start <= r["meter_saw_stop"] < end]
    now = read_trace(f"case_{seed}.json")
    # The archived evidence lacks asset ids. Match on the old timer
    # evidence and consume each occurrence exactly once. The old duration
    # is identical for any duplicate keys.
    for item in now:
        off = item["meter_saw_stop"]
        beginning = item["alert_raised"] - 2
        match = next(r for r in old if all(r[k]==item[k] for k in
                     ("meter_saw_stop","alert_raised","ack_t","samples","remaining_point_min")))
        old.remove(match)
        if match["ended_by"] != "limit" or item["ended_by"] != "limit":
            raise ValueError("observed restart or gap needs a separate comparison")
        n, avoided = unassisted(twin, item["asset"], off)
        old_minutes = match["expected_end"] - off
        yield dict(seed=seed, case="moderate", asset=item["asset"], start=beginning, off=off,
                   elapsed=off-beginning, history=item["samples"],
                   before_min=old_minutes, after_min=item["minutes"],
                   unassisted_remaining_min=n, old_kwh=item["kw"]*old_minutes/60,
                   new_kwh=item["kwh"], avoided_kwh=avoided)
    if old:
        raise ValueError("unmatched historical stop")


def main():
    result = []
    with (RESULTS/"paired.csv").open(encoding="utf8",newline="") as f:
        pairs={(int(r["seed"]),r["case"]):r for r in csv.DictReader(f)}
    for seed in (7015,2015):
        rows = list(stop_rows(seed))
        pair = pairs[seed, "moderate"]
        for version, key in (("before","old_kwh"), ("after","new_kwh")):
            bias = sum(r[key]-r["avoided_kwh"] for r in rows)
            if not isclose(bias,float(pair[version+"_after_shift_bias_kwh"]),abs_tol=1e-5):
                raise ValueError((seed,version,bias,pair[version+"_after_shift_bias_kwh"]))
        result.extend(rows)
        print(seed, len(rows), "matched stops. Mean minutes before, after, unassisted",
              *(round(mean(r[k] for r in rows),2)
                for k in ("before_min","after_min","unassisted_remaining_min")))
    with (RESULTS/"duration_stops.csv").open("w",encoding="utf8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=result[0])
        writer.writeheader()
        writer.writerows(result)


if __name__=="__main__":
    main()
