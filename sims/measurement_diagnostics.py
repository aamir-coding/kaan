"""Separate day-to-day random noise from an uncertain change in meter bias."""
import argparse
import csv
from pathlib import Path
from statistics import median

import numpy as np

from sims.check_alignment_window import N, SEED
from sims.check_production_repairs import series, write
from sims.check_uncertainty import settle

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/"sims/results"
BASE = ROOT/"docs/verification/uncertainty"


def historical():
    from kaan.gateway.measurement import diagnose
    raw = np.random.default_rng(SEED).standard_normal((N,38))
    for j in range(1,38):
        raw[:,j] = .5*raw[:,j-1]+np.sqrt(.75)*raw[:,j]
    results = []
    with (BASE/"correlated_attribution.csv").open(encoding="utf8",newline="") as f:
        for row in csv.DictReader(f):
            if float(row["protected_kwh"])>=float(row["old_kwh"]):
                continue
            i,effect = int(row["index"]),float(row["effect"])
            kw = 16*(1+.01*raw[i])
            if abs(14*effect*sum(kw[18:])-float(row["truth_kwh"]))>1e-7:
                raise ValueError("historical input mismatch")
            a = kw[17::-1].tolist()
            b = (kw[18:]*(1-effect)).tolist()
            info = diagnose(a,b)
            iid = float(np.sqrt(np.var(a,ddof=1)/len(a)+np.var(b,ddof=1)/len(b)))
            results.append(dict(index=i,effect=effect,independent_se_kw=iid,**info))
    write(DATA/"measurement_history.csv",results)
    for genuine in (False,True):
        g = [r for r in results if bool(r["effect"])==genuine]
        print("genuine",genuine,len(g),"median",
              {k:round(median(r[k] for r in g),4) for k in list(g[0])[2:]})


def drift_cases():
    # Identical meter records for two explanations. The reference-engine
    # comparison uses the recorded values without any simulator labels.
    rows = []
    for seed in range(26000,26080):
        levels = list(series(seed,"higher",.0003,.5))
        points = [(rate,kw,"test") for rate,kw in levels[:18]]
        for apparent in (0.,.1,.2):
            follow = [(rate,kw-apparent) for rate,kw in levels[18:]]
            measured,_ = settle(points,follow)
            bounded,_ = settle(points,follow,drift=.10)
            # A 0.1 kW observed drop can be 0.1 kW drift, 0.1 kW repair,
            # or a larger repair partially hidden by adverse drift.
            for bias in (-.10,0.,.10):
                repair = apparent+bias
                if repair<0:
                    continue
                rows.append(dict(seed=seed,apparent_kw=apparent,bias_kw=bias,
                                 actual_kwh=repair*20*14,unconfigured_kwh=measured,
                                 credit_kwh=bounded))
    return rows


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--record",type=Path)
    args=parser.parse_args()
    rows=drift_cases()
    if args.record:
        # The archived gateway has no drift setting. Retain only its
        # unconfigured amount as the paired credit reference.
        for r in rows:
            r["credit_kwh"]=r["unconfigured_kwh"]
        write(args.record,rows)
        return
    with (BASE.parent/"persistence/meter_drift.csv").open(encoding="utf8",newline="") as f:
        for r,old in zip(rows,csv.DictReader(f),strict=True):
            for k in ("seed","apparent_kw","bias_kw","actual_kwh"):
                if str(r[k])!=old[k]:
                    raise ValueError((k,r))
            r["previous_kwh"]=float(old["credit_kwh"])
    write(DATA/"meter_drift.csv",rows)
    for field in ("previous_kwh","unconfigured_kwh","credit_kwh"):
        errors = [r[field]-r["actual_kwh"] for r in rows]
        print(field,"false",sum(r["actual_kwh"]==0 and r[field]>0 for r in rows),
              "excess",sum(max(0,x) for x in errors),"shortfall",sum(max(0,-x) for x in errors))
    historical()


if __name__=="__main__":
    main()
