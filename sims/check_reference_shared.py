"""Check current matched simulations and test an extra meter on shared load."""
import argparse
import json

import numpy as np
from sims.check_uncertainty import inputs, run, SEED, DUTY
from sims.reference_replay import RESULTS, read, trial
from sims.check_reference import csv_text


def baseline():
    for seed, suffix in [(SEED, ""), (SEED+1, "_holdout"), (20270103, "_fresh")]:
        rows, summary = run(seed)
        name = 'uncertainty_stress'+suffix
        expected = read(RESULTS / (name+'.csv'))
        if summary != json.loads((RESULTS / (name+'.json')).read_text()):
            raise ValueError('input changes')
        for row, old in zip(rows, expected, strict=True):
            if any(str(v) != old[k] for k, v in row.items()):
                raise ValueError((row, old))
        print(seed, sum(r["n"] for r in summary), 'screened', len(rows), 'replayed. All outcomes match.')


def shared():
    archived = read(RESULTS / "uncertainty_stress_fresh.csv")
    current = {(float(r["rho"]), r["duty"], float(r["effect"]), int(r["index"])):
               float(r["credit_kwh"]) for r in archived}
    rng = np.random.default_rng(20270109)
    for rho, duty, sd, effect, n, truth, _, a, b, pre, post in inputs(20270103):
        # Apply independent meter error BEFORE screening, including to previously
        # ineligible cases. Keep identical underlying site kW and production.
        x = pre * rng.uniform(.999, 1.001, pre.shape)
        y = post * rng.uniform(.999, 1.001, post.shape)
        eligible = np.ones(n, dtype=bool)
        for rate in DUTY[duty]:
            eligible &= x[:, a == rate].min(1) > y[:, b == rate].max(1)
        actual = np.array([current.get((rho, duty, effect, i), 0.) for i in range(n)])
        shadow = np.zeros(n)
        for i in np.flatnonzero(eligible):
            shadow[i], _ = trial(a, b, x[i], y[i])
        yield dict(rho=rho, duty=duty, sd=sd, effect=effect, n=n, eligible=int(eligible.sum()),
                   paid=int((actual > 0).sum()), shadow_paid=int((shadow > 0).sum()),
                   extra_overpaid=int((shadow > np.maximum(truth, actual)+1e-7).sum()),
                   excess=float(np.maximum(actual-truth, 0).sum()),
                   shadow_excess=float(np.maximum(shadow-truth, 0).sum()),
                   missed=float(np.maximum(truth-actual, 0).sum()),
                   shadow_missed=float(np.maximum(truth-shadow, 0).sum()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    baseline()
    rows = list(shared())
    for e in (0., .005, .015, .01):
        group = [r for r in rows if r["effect"] == e]
        print(e, {k: round(sum(r[k] for r in group), 3)
                  for k in list(rows[0])[4:]})
    path = RESULTS / "reference_shared.csv"
    if args.check:
        if path.read_text(encoding="utf8") != csv_text(rows):
            raise ValueError("shared-load results differ")
    else:
        path.write_text(csv_text(rows), encoding="utf8")


if __name__ == "__main__":
    main()
