"""Reproduce 20-day decisions and a non-posting longer follow-up experiment."""
import csv
import json
from pathlib import Path
import statistics
from random import Random
import math
import numpy as np

from kaan.gateway import uncertainty
from kaan.gateway.engine import Engine, DayAgg
from kaan.site import default_site, DAY
from sims.check_alignment_window import SEED, N, gate

RESULTS = Path(__file__).with_name("results")


def trace(row):
    seed = int(row["seed"])
    rho, drop = float(row["rho"]),float(row["effect"])
    rng = Random(seed)
    draws = [rng.gauss(0,1)]
    for _ in range(37):
        draws.append(rho*draws[-1]+math.sqrt(1-rho*rho)*rng.gauss(0,1))
    power = [16*(1+.01*z) for z in draws]
    eng = Engine(default_site())
    asset = eng.idx["B1"]

    def reading(draw):
        g = DayAgg(eng.A)
        g.prod_kw[asset],g.prod_min[asset] = 840*draw,840
        g.on_min[asset],g.kwh[asset] = 840,14*draw
        return g

    for i,kw in enumerate(power[:18]):
        eng.days[i] = reading(kw)
    eng.t = 18*DAY
    work = eng.mark_measure("misalignment","B1","Maintenance")
    decisions = []
    for day,kw in enumerate(power[18:],1):
        eng.t = (18+day)*DAY
        eng._settle_measures(18+day,reading(kw*(1-drop)))
        pre, post = work["before_days"],work["post"]
        check = dict(day=day,post_kw=post[-1],drop_kw=statistics.mean(pre)-statistics.mean(post),
                     posted_total=work["kwh"])
        if day>=5:
            check.update(lag=uncertainty.lag_one(pre,post),
                         four_se=uncertainty._strong_drop(pre,post),
                         strong=uncertainty.alignment_confirmed(pre,post),
                         limited_approved=bool(work.get("limited_alignment")))
        decisions.append(check)
    if not eng.ledger.verify()["ok"] or abs(work["kwh"]-float(row["credit_kwh"]))>1e-7:
        raise ValueError(("mismatched replay",seed))
    return dict(seed=seed,rho=rho,effect=drop,actual_kwh=float(row["actual_kwh"]),
                previous_kwh=float(row["previous_kwh"]),revised_kwh=work["kwh"],
                baseline_kw=power[:18],checks=decisions,
                releases=[r for r in eng.ledger.rows if "reconciliation_day" in r["evidence"]])


def followup():
    """What if two more weeks had been available? Never enters the ledger."""
    with (RESULTS/"screen_replays.csv").open(encoding="utf8",newline="") as f:
        rows = [r for r in csv.DictReader(f) if float(r["rho"])==.5
                and float(r["previous_kwh"])>float(r["credit_kwh"])+1.e-7]
    rng = np.random.default_rng(SEED)
    z = np.column_stack([rng.standard_normal((N,38)),rng.standard_normal((N,14))])
    for j in range(1,52):
        z[:,j] = .5*z[:,j-1]+np.sqrt(.75)*z[:,j]
    meter = 16*(1+.01*z)
    result = []
    for effect in (0.,.005,.01,.015):
        selected = [r for r in rows if float(r["effect"])==effect]
        ix = [int(r["index"]) for r in selected]
        pre, extra = meter[ix,17::-1],meter[ix,38:]*(1-effect)
        ok = (gate(pre,extra,3)&gate(pre[:,7:14],extra[:,:7],1.5)
              &gate(pre[:,:7],extra[:,7:],1.5))
        result.append(dict(effect=effect,reduced=len(ix),would_qualify=int(ok.sum())))
    return result


def main():
    with (RESULTS/"noise_holdout_repairs.csv").open(encoding="utf8",newline="") as f:
        records = [trace(r) for r in csv.DictReader(f)
                   if abs(float(r["previous_kwh"])-float(r["credit_kwh"]))>1e-7]
    study = dict(changed=records,extra_days_simulation_only=followup())
    (RESULTS/"noise_evidence.json").write_text(json.dumps(study,indent=2),encoding="utf8")
    print("Reconciled",len(records),"changed holdout cases")
    print(study["extra_days_simulation_only"])


if __name__ == "__main__":
    main()
