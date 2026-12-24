"""Replay correlated and independent daily readings through full gateway settlement."""
import csv
import math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from random import Random
from sims.check_alignment import estimate

ROOT = Path(__file__).resolve().parents[1]
EFFECTS = (0.,.005,.01,.015,.035,.055)
# Both noise regimes use the same random innovations within each factory.
START = 17000
SIZE = 240


def replay(seed):
    rng = Random(seed)
    draws = [rng.gauss(0, 1) for _ in range(38)]
    cases = []
    for rho in (0.,.5):
        noise = [draws[0]]
        for z in draws[1:]:
            noise.append(rho*noise[-1]+math.sqrt(1-rho*rho)*z)
        values = [16*(1+.01*q) for q in noise]
        for effect in EFFECTS:
            actual = 14*effect*sum(values[18:])
            credit = estimate(values[:18], [kw*(1-effect) for kw in values[18:]], "with_reference")
            cases.append(dict(seed=seed, rho=rho, effect=effect, actual_kwh=actual, credit_kwh=credit))
    return cases


def run(start=START):
    with ProcessPoolExecutor(max_workers=5) as jobs:
        return [r for block in jobs.map(replay, range(start, start+SIZE)) for r in block]


def write(path, rows):
    with path.open("w", encoding="utf8", newline="") as f:
        out = csv.DictWriter(f,fieldnames=list(rows[0]))
        out.writeheader()
        out.writerows(rows)


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--holdout",action="store_true",help="additional paired seeds 18000-18239")
    args = parser.parse_args()
    name = "noise_holdout" if args.holdout else "noise"
    baseline = ROOT/f"docs/verification/{name}_baseline.csv"
    with baseline.open(encoding="utf8", newline="") as f:
        archive = list(csv.DictReader(f))
    rows = run(18000 if args.holdout else START)
    if len(rows) != len(archive):
        raise ValueError("incomplete baseline")
    for row, prior in zip(rows, archive):
        for k in ("seed","rho","effect","actual_kwh"):
            if float(prior[k]) != row[k]:
                raise ValueError((k,row))
        row["previous_kwh"] = float(prior["credit_kwh"])
    write(ROOT/f"sims/results/{name}_repairs.csv", rows)
    for rho in (0.,.5):
        for drop in EFFECTS:
            g = [r for r in rows if r["rho"]==rho and r["effect"]==drop]
            print(rho,drop,"increased excess",sum(max(0.,r["credit_kwh"]-r["actual_kwh"]) >
                  max(0.,r["previous_kwh"]-r["actual_kwh"])+1e-7 for r in g),
                  "credited",*[sum(r[k]>0 for r in g) for k in ("previous_kwh","credit_kwh")])


if __name__ == "__main__":
    main()
