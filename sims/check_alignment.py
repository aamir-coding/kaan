"""Sensitivity to alignment effect mismatch. Uses synthetic meter-only day aggregates.

This exercises the gateway's actual repair path, with a named work order
but no idle stops, meter gaps or other measures. The same perturbed power
is used for both estimators. The no-change group tests an ineffective repair.
"""
from random import Random
import csv
from statistics import mean
import json
from pathlib import Path

from kaan.gateway.engine import DayAgg, Engine
from kaan.site import DAY, default_site


def estimate(pre, post, mode):
    site = default_site()
    e = Engine(site)
    a = e.idx["B1"]
    if mode == "local":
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
    for i, draw in enumerate(post, start=len(pre)+1):
        e.t = i*DAY
        e._settle_measures(i, meter(draw))
    return m["kwh"]


def study(start, archive, drops=(0., .015, .035, .055)):
    results = []
    for drop in drops:
        values, actuals = [], []
        for seed in range(start,start+80):
            rng = Random(seed)
            pre = [16*rng.gauss(1,.01) for _ in range(18)]
            uncorrected = [16*rng.gauss(1,.01) for _ in range(18)]
            post = [kw*(1-drop) for kw in uncorrected]
            actual = 14*drop*sum(uncorrected)
            actuals.append(actual)
            old = archive[seed,drop]
            if abs(actual-float(old["actual_kwh"])) > 1e-8:
                raise ValueError("archived repair does not match this scenario")
            values.append([float(old["previous_kwh"])-actual,
                           estimate(pre,post,"local")-actual, estimate(pre,post,"with_reference")-actual])
        row = {"fraction":drop, "n":len(values), "first_seed":start,
               "errors_kwh":values, "columns":["previous","local","with_reference"],
               "extra_credit_cases":sum(v[2]-v[0]>1e-7 for v in values),
               "larger_excess_cases":sum(max(0.,v[2])-max(0.,v[0])>1e-7 for v in values)}
        for flag, errors in zip(("previous", "local", "with_reference"), zip(*values)):
            row[flag] = dict(over=sum(e>1e-7 for e in errors),
                             credited=sum(error+truth>1e-7 for error,truth in zip(errors,actuals)),
                             mean_excess_kwh=mean(max(0.,e) for e in errors),
                             mean_shortfall_kwh=mean(max(0.,-e) for e in errors),
                             mae_kwh=mean(map(abs,errors)))
        results.append(row)
        row["actual_kwh"] = actuals
        print(start,drop,row["previous"],row["with_reference"],flush=True)
    return results


def main():
    baseline = Path(__file__).resolve().parents[1]/"docs/verification/alignment_baseline.csv"
    with baseline.open(encoding="utf8", newline="") as f:
        archive = {(int(r["seed"]),float(r["fraction"])):r for r in csv.DictReader(f)}
    for start, filename in ((13000, "alignment_sensitivity"), (14000, "alignment_holdout"),
                            (16000, "alignment_fresh")):
        Path(__file__).with_name("results").joinpath(filename+".json").write_text(
            json.dumps(study(start, archive), indent=2), encoding="utf8")
    small = [row for start in (13000, 14000, 16000) for row in study(start, archive, (.005, .01))]
    Path(__file__).with_name("results").joinpath("alignment_small.json").write_text(
        json.dumps(small, indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
