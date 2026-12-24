"""Sensitivity to alignment effect mismatch. Uses synthetic meter-only day aggregates.

This exercises the gateway's actual repair path, with a named work order
but no idle stops, meter gaps or other measures. The same perturbed power
is used for both estimators. The no-change group tests an ineffective repair.
"""
from random import Random
from statistics import mean
import json
from pathlib import Path

from kaan.gateway.engine import DayAgg, Engine
from kaan.site import DAY, default_site


def estimate(pre, post, mode):
    site = default_site()
    e = Engine(site)
    a = e.idx["B1"]
    if mode != "with_reference":
        site.assets[a].alignment_reference = None

    def meter(draw):
        g = DayAgg(e.A)
        g.prod_kw[a], g.prod_min[a] = 840*draw, 840
        g.on_min[a], g.kwh[a] = 840, 14*draw
        return g

    for i, draw in enumerate(pre):
        e.days[i] = meter(draw)
    e.t = len(pre)*DAY
    m = e.mark_measure("misalignment", "B1", "maintenance")
    if mode == "previous":
        # Legacy measures had no provisional state. Preserve this path
        # explicitly to reproduce the archived per-day accounting rule.
        del m["pending_alignment"]
    for i, draw in enumerate(post, start=len(pre)+1):
        e.t = i*DAY
        e._settle_measures(i, meter(draw))
    return m["kwh"]


def main():
    results = []
    for drop in (0., .015, .035, .055):
        values = []
        for seed in range(13000,13080):
            rng = Random(seed)
            pre = [16*rng.gauss(1,.01) for _ in range(18)]
            uncorrected = [16*rng.gauss(1,.01) for _ in range(18)]
            post = [kw*(1-drop) for kw in uncorrected]
            actual = 14*drop*sum(uncorrected)
            values.append([estimate(pre,post,flag)-actual for flag in ("previous", "local", "with_reference")])
        row = {"fraction":drop, "n":len(values)}
        for flag, errors in zip(("previous", "local", "with_reference"), zip(*values)):
            row[flag] = dict(over=sum(e>1e-7 for e in errors),
                             mean_excess_kwh=mean(max(0.,e) for e in errors),
                             mean_shortfall_kwh=mean(max(0.,-e) for e in errors),
                             mae_kwh=mean(map(abs,errors)))
        results.append(row)
        print(row,flush=True)
    Path(__file__).with_name("results").joinpath("alignment_sensitivity.json").write_text(
        json.dumps(results, indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
