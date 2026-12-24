"""Trace original losses and add independently generated days on both sides.

All 38 original readings are retained. Added history supplies two more
short-baseline points as well as a longer reference. Never substitute
these synthetic extensions for the historical 20-day comparison.
"""
from concurrent.futures import ProcessPoolExecutor
import argparse
import csv
import math
from pathlib import Path
from random import Random
import numpy as np

from sims.check_uncertainty import inputs, SEED, DUTY
from sims.check_production_repairs import write
from sims.check_repair_history import replay, RATES

ROOT = Path(__file__).resolve().parents[1]


def jobs():
    for seed in (SEED,SEED+1):
        for rho,duty,sd,effect,n,truth,possible,a,b,pre,post in inputs(seed):
            if sd!=.01:
                continue
            for i in np.flatnonzero(possible):
                baseline = list(zip(a.tolist(),pre[i].tolist()))
                follow = list(zip(b.tolist(),(post[i]/(1-effect)).tolist()))
                yield seed,rho,duty,effect,int(i),baseline,follow


def extend(job):
    seed,rho,duty,effect,i,before,after=job
    # Stationary Gaussian AR(1) has the same backward transition as forward.
    rng = Random(seed*100000+i)
    def draw(endpoint,rates):
        rate,kw = endpoint
        z = (kw/(10+3*rate)-1)/.01
        rows = []
        for r in rates:
            z = rho*z + math.sqrt(1-rho*rho)*rng.gauss(0,1)
            rows.append((r,(10+3*r)*(1+.01*z)))
        return rows
    a = draw(before[0],[RATES[-(j%4)-1] for j in range(102)])[::-1]+before
    b = after+draw(after[-1],(DUTY[duty]*50)[:100])
    return dict(seed=seed,rho=rho,duty=duty,effect=effect,index=i,**replay(a,b,effect))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--record",type=Path)
    args=parser.parse_args()
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows=[r for r in pool.map(extend,jobs(),chunksize=16)]
    if args.record:
        write(args.record,rows)
        return
    base=ROOT/"docs/verification/persistence/extended.csv"
    with base.open(encoding="utf8",newline="") as f:
        for old,r in zip(csv.DictReader(f),rows,strict=True):
            for k in ("seed","rho","duty","effect","index","actual_kwh"):
                if old[k]!=str(r[k]):
                    raise ValueError((k,r))
            r["previous_kwh"]=float(old["credit_kwh"])
            r["previous_day20"]=float(old["day20_kwh"])
    write(ROOT/"sims/results/extended.csv",rows)
    for effect in (0.,.005,.015):
        g=[r for r in rows if r["effect"]==effect]
        print(effect,len(g),"deferred",sum(r["deferred"] for r in g),"larger excess",
              sum(r["credit_kwh"]>max(r["actual_kwh"],r["previous_kwh"])+1e-7 for r in g))
        for col in ("previous_kwh","credit_kwh"):
            errors=[r[col]-r["actual_kwh"] for r in g]
            print(col,sum(r[col]>0 for r in g),sum(max(0,v) for v in errors),
                  sum(max(0,-v) for v in errors))


if __name__=="__main__":
    main()
