"""Compare like-for-like repair verification on a throughput-sensitive motor.

These histories are separate from the power-only noise study. Output is
set first and metered power is generated from it. The gateway receives
counts and readings, never the counterfactual or the repair effect.
"""
from concurrent.futures import ProcessPoolExecutor
import argparse
import csv
import math
from pathlib import Path
from random import Random

import numpy as np

from kaan.gateway.engine import DayAgg, Engine
from kaan.site import default_site, DAY

ROOT = Path(__file__).resolve().parents[1]
EFFECTS = (0.,.005,.01,.015)
DUTIES = {
    "lower": (1.,1.5),
    "higher": (2.5,3.),
    "same_mix": (1.,1.5,2.5,3.),
    "out_of_range": (.75,.5),
}
FIRST = 19000
SIZE = 80


def series(seed, duty, sd, rho):
    rng = Random(seed)
    rates = [1.,1.5,2.5,3.]*4 + [1.,3.]
    # Rotate the order within each balanced cycle. Both periods span
    # multiple load levels with independent power disturbances.
    after = list(DUTIES[duty])
    k = seed % len(after)
    rates += ((after[k:]+after[:k])*10)[:20]
    z = rng.gauss(0,1)
    for i,rate in enumerate(rates):
        if i:
            z = rho*z+math.sqrt(1-rho*rho)*rng.gauss(0,1)
        yield rate, (10+3*rate)*(1+sd*z)


def day_reading(e, a, day, rate, kw, *, line="L1", omit=False):
    """Insert the same synchronized hour summaries used by ingest_production."""
    g = e.days[day] = DayAgg(e.A)
    g.prod_minutes = 840
    g.prod_min[a],g.prod_kw[a] = 840,840*kw
    g.on_min[a],g.kwh[a],g.cost[a] = 840,14*kw,112*kw
    if not omit:
        counts, load = np.zeros(e.A), np.zeros(e.A)
        counts[a], load[a] = 60,60*kw
        for h in range(6,20):
            t = day*DAY+h*60
            e.hours[t] = load,counts,60
            e.ingest_production(t,60*rate,line)
    return g


def replay(inputs, effect):
    e = Engine(default_site())
    a = e.idx["B1"]
    # Separate calibration experiment. No external repair prior is needed.
    e.site.assets[a].alignment_reference = None
    for d,(rate,kw) in enumerate(inputs[:18]):
        day_reading(e,a,d,rate,kw)
    e.t = 18*DAY
    m = e.mark_measure("misalignment","B1","maintenance")
    for d,(rate,kw) in enumerate(inputs[18:],19):
        e.t = d*DAY
        g = day_reading(e,a,d,rate,kw*(1-effect))
        e._settle_measures(d,g)
    if not e.ledger.verify()["ok"] or abs(m["kwh"]-e.ledger.kwh)>1.e-6:
        raise ValueError("invalid repair ledger")
    return e,m


def cases(seed):
    regimes = ((.0003,0.),(.01,.5)) if seed < 20000 else ((.0003,.5),(.003,.5),(.01,.8))
    rows = []
    for name in DUTIES:
        for sd,rho in regimes:
            readings = list(series(seed,name,sd,rho))
            for effect in EFFECTS:
                if name=="out_of_range" and effect:
                    continue
                truth = sum(kw for rate,kw in readings[18:])*14*effect
                e,m = replay(readings,effect)
                rows.append(dict(seed=seed,duty=name,sd=sd,rho=rho,effect=effect,actual_kwh=truth,
                                 credit_kwh=m["kwh"],fitted=int("load_fit" in m),
                                 replicated=int("controlled_day" in m),rows=len(e.ledger.rows),
                                 review=m.get("noise_review",{}).get("reason","original" if m["kwh"] else "unsupported")))
    return rows


def run(start=FIRST):
    with ProcessPoolExecutor(max_workers=4) as jobs:
        return [r for subset in jobs.map(cases,range(start,start+SIZE)) for r in subset]


def write(file,rows):
    with file.open("w",encoding="utf8",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--holdout", action="store_true")
    holdout = parser.parse_args().holdout
    rows = run(20000 if holdout else FIRST)
    name = "production_holdout" if holdout else "production"
    with (ROOT/f"docs/verification/persistence/{name}_repairs.csv").open(encoding="utf8",newline="") as f:
        for row,old in zip(rows,csv.DictReader(f),strict=True):
            for field in ("seed","duty","sd","rho","effect","actual_kwh"):
                if str(row[field]) != old[field]:
                    raise ValueError(("unmatched input",field,row))
            row["previous_kwh"] = float(old["credit_kwh"])
    write(ROOT/f"sims/results/{name}_repairs.csv",rows)
    for name in DUTIES:
        for sd in sorted({r["sd"] for r in rows}):
            g = [r for r in rows if r["duty"]==name and r["sd"]==sd]
            print(name,sd,len(g),"fitted",sum(r["fitted"] for r in g),
                  "replicated",sum(r["replicated"] for r in g),"increased excess",
                  sum(r["credit_kwh"]>max(r["previous_kwh"],r["actual_kwh"])+1e-7 for r in g))


if __name__=="__main__":
    main()
