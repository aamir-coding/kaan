"""Replay the archived losses with two possible sources of the SAME original signal."""
import csv
import math
from pathlib import Path
from random import Random

from sims.check_uncertainty import inputs, settle, SEED

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "sims/results"


def read(path):
    with path.open(encoding="utf8", newline="") as stream:
        return list(csv.DictReader(stream))


def key(row):
    return float(row["rho"]), row["duty"], float(row["effect"]), int(row["index"])


def selected(seed):
    name = "uncertainty_stress" + ("_holdout" if seed == SEED + 1 else "") + ".csv"
    old = read(ROOT / "docs/verification/persistence" / name)
    current = {key(r): r for r in read(RESULTS / name)}
    for r in old:
        rho, duty, effect, i = key(r)
        paid = float(r["credit_kwh"])
        lost = effect in (.005, .015) and float(r["previous_kwh"]) > paid + 1e-7
        if lost or (not effect and paid > 0):
            yield key(r), current[key(r)]


def trial(a, b, pre, post):
    return settle([(float(r), float(k), "test") for r, k in zip(a, pre, strict=True)],
                  [(float(r), float(k)) for r, k in zip(b, post, strict=True)])


def replay():
    extended = {(int(r["seed"]), *key(r)): r for r in read(RESULTS / "extended.csv")}
    for seed in (SEED, SEED + 1):
        pending = dict(selected(seed))
        for rho, duty, sd, effect, n, truth, possible, a, b, pre, post in inputs(seed):
            if sd != .01:
                continue
            for k in list(pending):
                if k[:3] != (rho, duty, effect):
                    continue
                i = k[-1]
                row = pending.pop(k)
                original, reason = trial(a, b, pre[i], post[i])
                ext = extended[seed, *k]
                if (not possible[i] or not math.isclose(truth[i], float(row["actual_kwh"]))
                        or original != float(row["credit_kwh"]) or reason != row["reason"]
                        or int(ext["deferred"]) != 0):
                    raise ValueError(("unreconciled case", seed, k))
                # Common draws across worlds and across duplicate disturbance paths.
                rng = Random(f"ref-{seed}-{rho}-{i}")
                errors = [1 + rng.uniform(-.001, .001) for _ in range(38)]
                # Alternative physical worlds imply different counterfactual kWh.
                clean_a, clean_b = 10 + 3*a, (10 + 3*b)*(1-effect)
                result = dict(seed=seed, rho=rho, duty=duty, effect=effect, index=i,
                              current_kwh=original, reason=reason,
                              extended_day20_kwh=float(ext["day20_kwh"]),
                              extended_total_kwh=float(ext["credit_kwh"]))
                for world, x, y, actual in (
                    ("sensor", clean_a, clean_b, float(14*effect*(10+3*b).sum())),
                    ("shared", pre[i], post[i], float(truth[i]))):
                    amount, why = trial(a, b, x*errors[:18], y*errors[18:])
                    result[world+"_truth_kwh"] = actual
                    result[world+"_shadow_kwh"] = amount
                    result[world+"_reason"] = why
                yield result
        if pending:
            raise ValueError("incomplete replay")


def report(rows):
    for effect, expected in ((0., 11), (.005, 18), (.015, 64)):
        group = [r for r in rows if r["effect"] == effect]
        if len(group) != expected or any(r["current_kwh"] for r in group):
            raise ValueError("unexpected baseline")
        print(effect, len(group), "extended day 20", sum(r["extended_day20_kwh"] > 0 for r in group))
        for w in ("sensor", "shared"):
            pairs = [(r[w+"_truth_kwh"], r[w+"_shadow_kwh"]) for r in group]
            print(w, "paid", sum(p > 0 for t,p in pairs), "truth, excess, missed kWh",
                  *(round(sum(values), 3) for values in zip(*[
                      (t, max(0,p-t), max(0,t-p)) for t,p in pairs])))
