"""Explain each previously paid false order and each change in a short study."""
import csv
from pathlib import Path
from statistics import fmean
import numpy as np
from kaan.gateway.measurement import contrast
from sims.check_production_repairs import write
from sims.check_uncertainty import inputs, SEED

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"sims/results"


def trace():
    for suffix,seed in (("",SEED),("_holdout",SEED+1),("_fresh",20270103)):
        with (DATA/f"uncertainty_stress{suffix}.csv").open(encoding="utf8",newline="") as f:
            changed = {(float(r["rho"]),r["duty"],float(r["effect"]),int(r["index"])):r
                       for r in csv.DictReader(f)
                       if abs(float(r["credit_kwh"])-float(r["previous_kwh"]))>1e-7}
        for rho,duty,sd,effect,n,truth,possible,a,b,pre,post in inputs(seed):
            for i in np.flatnonzero(possible):
                r = changed.pop((rho,duty,effect,i),None)
                if r is None:
                    continue
                x,y=pre[i],post[i]
                slope,intercept=np.polyfit(a,x,1)
                left,right=intercept+slope*a,intercept+slope*b
                kw=contrast((x-left).tolist(),(y-right).tolist())
                frac=contrast((x/left-1).tolist(),(y/right-1).tolist())
                matched=fmean(x[a==v].mean()-y[b==v].mean() for v in set(b))
                old=float(r["previous_kwh"])
                new=float(r["credit_kwh"])
                yield dict(seed=seed,**r,matched_kw=matched,step_kw=kw["step_kw"],
                           rms_kw=kw["change_rms_kw"],fraction_step=frac["step_kw"],
                           fraction_rms=frac["change_rms_kw"],
                           movement_ratio=frac["step_kw"]/frac["change_rms_kw"],
                           excess_change=max(0.,new-truth[i])-max(0.,old-truth[i]),
                           missed_change=max(0.,truth[i]-new)-max(0.,truth[i]-old))
        if changed:
            raise ValueError("incomplete comparison")


if __name__=="__main__":
    rows=list(trace())
    write(DATA/"payment_changes.csv",rows)
    for seed in (SEED,SEED+1,20270103):
        g=[r for r in rows if r["seed"]==seed]
        print(seed,"changed",len(g),"excess change",sum(r["excess_change"] for r in g),
              "missed change",sum(r["missed_change"] for r in g))
