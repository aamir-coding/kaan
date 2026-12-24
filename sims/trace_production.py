"""Attribute the historic shortfall and test a separate controlled duty schedule.

Run after check_screen_energy. The scenario IDs just select the historical
shocks to inspect. No historical count or energy reading is imputed.
"""
import csv
from pathlib import Path

import numpy as np

from sims.check_alignment_window import N, SEED, gate
from sims.check_production_repairs import replay, write

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/"sims/results"


def matched_trials(z, effect):
    # New, higher output schedule. Same standardised daily shocks. Explicitly
    # vary residual amplitude to separate load confounding from serial noise.
    rates = [1.,1.5,2.5,3.]*4 + [1.,3.] + [2.5,3.]*10
    for sd in (.01,.0003):
        inputs = [(r,(10+3*r)*(1+sd*float(shock))) for r,shock in zip(rates,z,strict=True)]
        truth = 14*effect*sum(kw for _,kw in inputs[18:])
        _, m = replay(inputs, effect)
        yield sd, truth, m["kwh"]


def trace(path):
    z = np.random.default_rng(SEED).standard_normal((N,38))
    for j in range(1,38):
        z[:,j] = .5*z[:,j-1]+np.sqrt(.75)*z[:,j]
    rows, trials = [], []
    with path.open(encoding="utf8",newline="") as f:
        for r in csv.DictReader(f):
            if float(r["rho"]) != .5:
                continue
            old, new, truth = map(float,(r["previous_kwh"],r["credit_kwh"],r["actual_kwh"]))
            if abs(new-old)<1e-7:
                continue
            i, effect = int(r["index"]),float(r["effect"])
            power = 16*(1+.01*z[i:i+1])
            if abs(14*effect*sum(power[0,18:])-truth)>1e-7:
                raise ValueError("changed shock or input")
            a,b = power[:,17::-1],power[:,18:]*(1-effect)
            status = ("reconciliation" if new>old else
                      "full contrast" if not gate(a,b,2.5)[0] else "half-window check")
            if new<old:
                if gate(a,b,2.5)[0] and gate(a,b[:,:10],0)[0] and gate(a,b[:,10:],0)[0]:
                    raise ValueError("unexplained loss")
                for sd, actual, credit in matched_trials(z[i],effect):
                    trials.append(dict(index=i,effect=effect,sd=sd,actual_kwh=actual,credit_kwh=credit))
            rows.append(dict(index=i,effect=effect,reason=status,truth_kwh=truth,
                             old_kwh=old,protected_kwh=new,
                             shortfall_change=max(0,truth-new)-max(0,truth-old),
                             excess_change=max(0,new-truth)-max(0,old-truth)))
    return rows, trials


def main():
    rows, trials = trace(DATA/"screen_replays.csv")
    write(DATA/"correlated_attribution.csv",rows)
    with (ROOT/"docs/verification/matched/production_shocks_baseline.csv").open(encoding="utf8",newline="") as f:
        for trial, prior in zip(trials,csv.DictReader(f),strict=True):
            for field in ("index","effect","sd","actual_kwh"):
                if str(trial[field]) != prior[field]:
                    raise ValueError(("mismatched shock", field))
            trial["previous_kwh"] = float(prior["credit_kwh"])
    write(DATA/"production_shocks.csv",trials)
    for reason in ("full contrast","half-window check","reconciliation"):
        group = [r for r in rows if r["reason"]==reason]
        print(reason,len(group),sum(bool(r["effect"]) for r in group),
              sum(r["shortfall_change"] for r in group),sum(r["excess_change"] for r in group))
    for sd in (.01,.0003):
        g = [r for r in trials if r["sd"]==sd]
        print(sd,len(g),sum(r["actual_kwh"] for r in g),sum(r["previous_kwh"] for r in g),
              sum(r["credit_kwh"] for r in g),sum(r["credit_kwh"]>0 for r in g))


if __name__ == "__main__":
    main()
