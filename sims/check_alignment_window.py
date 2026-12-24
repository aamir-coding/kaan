"""Compare screening decisions over 20 eligible days, separately from ledger amounts.

These large samples model persistent as well as independent daily variation.
The vectorized screen is cross-checked against the gateway on fixed sample rows.
"""
import json
from pathlib import Path
import numpy as np

from kaan.gateway.uncertainty import alignment_confirmed, sustained_small_drop

N = 10000
SEED = 20261220


def gate(pre, post, multiple, floor=False):
    before = pre.var(axis=1, ddof=1)
    after = post.var(axis=1, ddof=1)
    if floor:
        after = np.maximum(before, after)
    se = np.sqrt(before / pre.shape[1] + after / post.shape[1])
    return ((pre.mean(axis=1) - post.mean(axis=1) > multiple*se)
            & (np.median(pre, axis=1) > np.median(post, axis=1)))


def screens(pre, post):
    previous = np.zeros(len(pre), dtype=bool)
    current = previous.copy()
    counts = {}
    for day in range(5, 21):
        follow = post[:, :day]
        old = gate(pre, follow, 4)
        new = gate(pre, follow, 4, floor=day < 10)
        limited = np.zeros(len(pre), dtype=bool)
        if day == 14:
            limited = (gate(pre, follow, 3)
                       & gate(pre[:, 7:14], follow[:, :7], 1.5)
                       & gate(pre[:, :7], follow[:, 7:], 1.5))
        # Exercise both disagreement rows and a deterministic slice.
        indices = np.union1d(np.arange(8), np.flatnonzero(old != new)[:5])
        for i in indices:
            a, b = pre[i].tolist(), follow[i].tolist()
            if (alignment_confirmed(a, b) != new[i]
                    or bool(sustained_small_drop(a, b)) != limited[i]):
                raise ValueError(("decision mismatch", i, day))
        previous |= old | limited
        current |= new | limited
        if np.any(current & ~previous):
            raise ValueError("new screen admitted an extra history")
        if day in (9, 14, 18, 20):
            counts[str(day)] = dict(previous=int(previous.sum()), current=int(current.sum()))
    return counts


def main():
    rng = np.random.default_rng(SEED)
    innovations = rng.standard_normal((N, 38))
    rows = []
    for rho in (0., .5):
        noise = innovations.copy()
        for j in range(1, 38):
            noise[:, j] = rho*noise[:, j-1] + np.sqrt(1-rho**2)*noise[:, j]
        meter = 16*(1+.01*noise)
        for effect in (0., .005, .01, .015, .035, .055):
            counts = screens(meter[:, 17::-1], meter[:, 18:]*(1-effect))
            print(rho, effect, counts["20"], flush=True)
            rows.append(dict(rho=rho, fraction=effect, accepted_by_day=counts))
    out = dict(seed=SEED, paired_histories=N, cases=rows)
    path = Path(__file__).with_name("results") / "alignment_window.json"
    path.write_text(json.dumps(out, indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
