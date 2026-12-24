"""Long-record test of alignment orders, with paired archived settlement.

Independent 1% noise histories. No hidden noise, truth, seed or intervention
label goes into the gateway. Feed daily summaries with complete counters.
"""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import argparse
import csv
import math
from random import Random
from types import SimpleNamespace

from kaan.gateway.engine import Engine
from kaan.site import DAY, default_site
from sims.check_production_repairs import write

ROOT = Path(__file__).resolve().parents[1]
SIZE = 80
FIRST = 31000
RATES = (1.,1.5,2.5,3.)


def history(seed, rho):
    rng = Random(seed)
    z = rng.gauss(0,1)
    before,after = [],[]
    # Retain correlation during service, without a measurement that day.
    for day in range(241):
        z = rho*z+math.sqrt(1-rho*rho)*rng.gauss(0,1)
        if day==120:
            continue
        rates = RATES if day<120 else (RATES,RATES[:2],RATES[2:])[seed%3]
        rate = rates[day%len(rates)]
        (before if day<120 else after).append((rate,(10+3*rate)*(1+.01*z)))
    return before,after


def reading(a, rate, kw):
    return SimpleNamespace(prod_minutes=840, matched_minutes=840, match_invalid=False,
                           match_line="test", incomplete=set(), prod_min={a:840},
                           prod_kw={a:kw*840}, units=rate*840, matched_units=rate*840,
                           kwh={a:14*kw},cost={a:112*kw},on_min={a:840})


def start(before):
    e = Engine(default_site())
    a = e.idx["B1"]
    e.site.assets[a].alignment_reference = None
    for d,(rate,kw) in enumerate(before):
        e.days[d] = reading(a,rate,kw)
    e.t = len(before)*DAY
    m = e.mark_measure("misalignment","B1","technician")
    if "load_fit" not in m:
        raise ValueError("no stable model")
    return e,a,m


def step(e,a,day,rate,kw):
    e.t = day*DAY
    g = reading(a,rate,kw)
    e.days[day] = g
    e._settle_measures(day,g)


def replay(before,after,effect):
    e,a,m = start(before)
    for d,(r,kw) in enumerate(after,1):
        step(e,a,len(before)+d,r,kw*(1-effect))
        if d==20:
            early = m["kwh"]
    if not e.ledger.verify()["ok"] or abs(m["kwh"]-e.ledger.kwh)>1e-6:
        raise ValueError("invalid chain or amount")
    return dict(actual_kwh=14*effect*sum(x[1] for x in after),day20_kwh=early,
                credit_kwh=m["kwh"],deferred=int("history_evidence" in m),
                rows=len(e.ledger.rows))


def one(seed):
    rows=[]
    for rho in (0.,.5,.8,.95):
        before,after = history(seed,rho)
        for effect in (0.,.005,.015):
            rows.append(dict(seed=seed,rho=rho,effect=effect,**replay(before,after,effect)))
    return rows


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--record",type=Path)
    args=parser.parse_args()
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows = [r for group in pool.map(one,range(FIRST,FIRST+2*SIZE)) for r in group]
    if args.record:
        write(args.record,rows)
        return
    base = ROOT/"docs/verification/persistence/history.csv"
    with base.open(encoding="utf8",newline="") as f:
        for old,r in zip(csv.DictReader(f),rows,strict=True):
            for k in ("seed","rho","effect","actual_kwh"):
                if old[k]!=str(r[k]):
                    raise ValueError((k,r))
            r["previous_kwh"]=float(old["credit_kwh"])
            r["previous_day20"]=float(old["day20_kwh"])
    write(ROOT/"sims/results/repair_history.csv",rows)
    for effect in (0.,.005,.015):
        g=[r for r in rows if r["effect"]==effect]
        print(effect,"deferred",sum(r["deferred"] for r in g),"larger excess",
              sum(r["credit_kwh"]>max(r["actual_kwh"],r["previous_kwh"])+1e-7 for r in g))
        for col in ("previous_kwh","credit_kwh"):
            errors=[r[col]-r["actual_kwh"] for r in g]
            print(col,sum(r[col]>0 for r in g),sum(max(0,v) for v in errors),
                  sum(max(0,-v) for v in errors))


if __name__=="__main__":
    main()
