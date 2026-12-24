"""Fresh stress tests of the matched settlement function, including a missing work day.

The prefilter skips only impossible payments. Both releases require min(pre)
above max(post) at every follow-up rate. The study concerns matched settlement
only. An uncalibrated order is outside this experiment.
"""
import argparse
import csv
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from kaan.gateway import repair_matching as rm

ROOT = Path(__file__).resolve().parents[1]
SEED = 20261224
N = 10000
DUTY = {"low": [1.,1.5], "high": [2.5,3.], "mixed": [1.,1.5,2.5,3.]}


def settle(points, follow, drift=0.):
    # The engine freezes pre-work samples newest first.
    fit = rm.calibrate(points[::-1])
    if not fit:
        raise ValueError("unfitted input in matched test")
    m = dict(load_fit=fit,asset=0,day0=len(points),by="validation",t=len(points)*1440,
             cause="alignment_fix",alert_id=None,kwh=0.,pending_alignment=[],post=[],
             load_samples=[],continuous_pre=True,drift_kw=drift)
    for i,(rate,kw) in enumerate(follow,len(points)+1):
        g = SimpleNamespace(prod_minutes=840, matched_minutes=840, match_invalid=False,
                            match_line="test", incomplete=set(), prod_min=[840],
                            prod_kw=[kw*840], units=rate*840, matched_units=rate*840)
        m["post"].append(kw)
        entries = rm.settle(m,g,i,"motor",8.)
        if i<len(points)+20 and entries:
            raise ValueError("premature settlement")
    return sum(r["kwh_saved"] for r in entries),m.get("noise_review",{}).get("reason","standard")


def inputs(seed=SEED):
    # Reset neither shocks nor their autocorrelation across the missing day.
    rng = np.random.default_rng(seed)
    for rho in (0.,.5,.8,.95):
        noise = rng.standard_normal((N,39))
        for j in range(1,39):
            noise[:,j] = rho*noise[:,j-1]+np.sqrt(1-rho**2)*noise[:,j]
        for duty,levels in DUTY.items():
            a = np.array([1.,1.5,2.5,3.]*4 + [1.,3.])
            b = np.array((levels*10)[:20])
            for sd,effect,n in ((.01,0.,N),(.01,.005,500),(.01,.015,500),(.003,.01,500)):
                pre = (10+3*a)*(1+sd*noise[:n,:18])
                base = (10+3*b)*(1+sd*noise[:n,19:])
                post = base*(1-effect)
                possible = np.ones(n,dtype=bool)
                for rate in levels:
                    possible &= pre[:,a==rate].min(1)>post[:,b==rate].max(1)
                # Retain arrays for the full denominator without writing
                # hundreds of thousands of rows of guaranteed zero payments.
                truth = 14*effect*base.sum(1)
                yield rho,duty,sd,effect,n,truth,possible,a,b,pre,post


def run(seed=SEED):
    rows, summaries = [],[]
    for rho,duty,sd,effect,n,truth,possible,a,b,pre,post in inputs(seed):
        config = dict(rho=rho,duty=duty,sd=sd,effect=effect)
        summaries.append(dict(**config,n=n,eligible=int(possible.sum()),actual_kwh=float(truth.sum())))
        for i in np.flatnonzero(possible):
            points = [(float(r),float(kw),"test") for r,kw in zip(a,pre[i])]
            follow = [(float(r),float(kw)) for r,kw in zip(b,post[i])]
            credit,reason = settle(points,follow)
            rows.append(dict(**config,index=int(i),actual_kwh=float(truth[i]),credit_kwh=credit,reason=reason))
    return rows,summaries


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--record",type=Path,help="Write comparison rows when run in the archived release")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--holdout",action="store_true")
    group.add_argument("--fresh",action="store_true")
    args = parser.parse_args()
    name = "stress_fresh" if args.fresh else "stress_holdout" if args.holdout else "stress"
    rows, summaries = run(20270103 if args.fresh else SEED+1 if args.holdout else SEED)
    if not args.record:
        with (ROOT/f"docs/verification/persistence/uncertainty_{name}.csv").open(encoding="utf8",newline="") as f:
            for old,row in zip(csv.DictReader(f),rows,strict=True):
                for k in ("rho","duty","sd","effect","index","actual_kwh"):
                    if str(row[k])!=old[k]:
                        raise ValueError(("changed inputs",k,row))
                row["previous_kwh"] = float(old["credit_kwh"])
        (ROOT/f"sims/results/uncertainty_{name}.json").write_text(json.dumps(summaries,indent=2),encoding="utf8")
        for effect in (0.,.005,.01,.015):
            g = [r for r in rows if r["effect"]==effect]
            print(effect, "paid before and after",sum(r["previous_kwh"]>0 for r in g),
                  sum(r["credit_kwh"]>0 for r in g),"larger excess",
                  sum(r["credit_kwh"]>max(r["actual_kwh"],r["previous_kwh"])+1e-7 for r in g))
    file = args.record or ROOT/f"sims/results/uncertainty_{name}.csv"
    with file.open("w",encoding="utf8",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(sum(s["n"] for s in summaries),"histories",len(rows),"settlements")


if __name__=="__main__":
    main()
