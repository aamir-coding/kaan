"""Replay energy for the histories whose final credit could differ.

One isolated alignment repair, no overlapping work. Once full confirmation
occurs, cumulative kWh is the same regardless of release date. The only
other route to an increase is the one-time limited reconciliation.
"""
import csv
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from sims.check_alignment_window import N, SEED, gate, persistence
from sims.check_alignment import estimate
from sims.check_repair_noise import write

ROOT = Path(__file__).resolve().parents[1]


def candidates(seed=SEED):
    innovations = np.random.default_rng(seed).standard_normal((N,38))
    for rho in (0.,.5):
        noise = innovations.copy()
        for j in range(1,38):
            noise[:,j] = rho*noise[:,j-1]+np.sqrt(1-rho*rho)*noise[:,j]
        meter = 16*(1+.01*noise)
        a = meter[:,17::-1]
        for drop in (0.,.005,.01,.015,.035,.055):
            b = meter[:,18:]*(1-drop)
            old, new = np.zeros((2,N), dtype=bool)
            weak = (gate(a,b[:,:14],3) & gate(a[:,7:14],b[:,:7],1.5)
                    & gate(a[:,:7],b[:,7:14],1.5))
            for day in range(5,21):
                y = b[:,:day]
                passed = gate(a,y,4,floor=day<10)
                ok = persistence(a,y) <= 1/np.sqrt(day+16)
                if day >= 10:
                    j = day//2
                    ok |= gate(a[:,9:],y[:,:j],1.5) & gate(a[:,:9],y[:,j:],1.5) & gate(a,y,3.5)
                old |= passed
                new |= passed & ok
            # Deliberately retain the superset before the expiry review.
            # This permits direct comparison with the stricter early screen.
            # Include all originally accepted ineffective work orders and
            # conservatively include any potentially reconciled weak work.
            selected = (old != new) | (weak & ~old & (persistence(a,b[:,:14])<=0)
                       & (persistence(a,b[:,:18])<=0) & gate(a[:,14:],b[:,14:18],2))
            if drop == 0:
                selected |= old | weak
            for i in np.flatnonzero(selected):
                yield (rho,drop,int(i),float(14*drop*sum(meter[i,18:])),
                       a[i,::-1].tolist(),b[i].tolist())


def one(job):
    rho,drop,i,actual,a,b = job
    return dict(rho=rho,effect=drop,index=i,actual_kwh=actual,
                credit_kwh=estimate(a,b,"with_reference"))


def run():
    with ProcessPoolExecutor(max_workers=4) as workers:
        return list(workers.map(one, candidates(),chunksize=8))


def main():
    rows = run()
    with (ROOT/"docs/verification/screen_baseline.csv").open(encoding="utf8",newline="") as f:
        for row, prior in zip(rows, csv.DictReader(f), strict=True):
            for key in ("rho","effect","index","actual_kwh"):
                if row[key]!=float(prior[key]):
                    raise ValueError(("unmatched",row))
            row["previous_kwh"] = float(prior["credit_kwh"])
    write(ROOT/"sims/results/screen_replays.csv",rows)
    for rho in (0.,.5):
        for drop in (0.,.005,.01,.015,.035,.055):
            g = [r for r in rows if r["rho"]==rho and r["effect"]==drop]
            old = np.array([r["previous_kwh"]-r["actual_kwh"] for r in g])
            new = np.array([r["credit_kwh"]-r["actual_kwh"] for r in g])
            excess = np.maximum(0,new)-np.maximum(0,old)
            missing = np.maximum(0,-new)-np.maximum(0,-old)
            print(rho, drop, len(g), "larger excess",sum(excess>1.e-7),
                  "excess change",round(float(sum(excess)),3),
                  "missing change",round(float(sum(missing)),3),flush=True)


if __name__ == "__main__":
    main()
