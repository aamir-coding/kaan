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


def persistence(pre, post):
    a = pre-pre.mean(axis=1,keepdims=True)
    b = post-post.mean(axis=1,keepdims=True)
    r = ((a[:,1:]*a[:,:-1]).sum(axis=1)+(b[:,1:]*b[:,:-1]).sum(axis=1))
    ss = (a*a).sum(axis=1)+(b*b).sum(axis=1)
    return np.divide(r,ss,out=np.zeros_like(r),where=ss>1e-20)


def screens(pre, post):
    previous = np.zeros(len(pre), dtype=bool)
    current = previous.copy()
    old_full = previous.copy()
    new_full = previous.copy()
    counts = {}
    for day in range(5, 21):
        follow = post[:, :day]
        old = gate(pre, follow, 4, floor=day<10)
        flagged = persistence(pre, follow) > 1/np.sqrt(pre.shape[1]+day-2)
        i, j = pre.shape[1]//2, day//2
        split = np.zeros(len(pre),dtype=bool)
        if min(day,pre.shape[1]) >= 10:
            split = (gate(pre[:,i:],follow[:,:j],1.5)
                     & gate(pre[:,:i],follow[:,j:],1.5)
                     & gate(pre,follow,3.5))
        new = old & (~flagged | split)
        if day == 20:
            new |= ((old_full | old) & gate(pre, follow, 2.5)
                    & gate(pre, follow[:,:10], 0) & gate(pre, follow[:,10:], 0))
        limited = np.zeros(len(pre), dtype=bool)
        if day == 14:
            limited = (gate(pre, follow, 3)
                       & gate(pre[:, 7:14], follow[:, :7], 1.5)
                       & gate(pre[:, :7], follow[:, 7:], 1.5))
        indices = np.unique(np.r_[0:8, np.flatnonzero(old != new)[:5],
                                   np.flatnonzero(limited)[:5], np.flatnonzero(new & flagged)[:5]])
        for idx in indices:
            a, b = pre[idx].tolist(), follow[idx].tolist()
            if (alignment_confirmed(a,b) != new[idx]
                    or bool(sustained_small_drop(a,b)) != limited[idx]):
                raise ValueError(("decision mismatch",idx,day))
        old_full |= old
        new_full |= new
        previous |= old | limited
        current |= new | limited
        if np.any(current & ~previous) or np.any(new_full & ~old_full):
            raise ValueError("new screen admitted an extra history")
        if day in (9,14,18,20):
            counts[str(day)] = dict(previous=int(previous.sum()),current=int(current.sum()),
                                     previous_strong=int(old_full.sum()),current_strong=int(new_full.sum()))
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
    prior = Path(__file__).resolve().parents[1]/"docs/verification/prior_alignment_window.json"
    archive = json.loads(prior.read_text(encoding="utf8"))
    if archive["seed"] != SEED or archive["paired_histories"] != N:
        raise ValueError("unmatched screening study")
    for row, before in zip(rows,archive["cases"],strict=True):
        if (row["rho"],row["fraction"]) != (before["rho"],before["fraction"]):
            raise ValueError("unmatched effect")
        for day,counts in row["accepted_by_day"].items():
            if before["accepted_by_day"][day]["current"] != counts["previous"]:
                raise ValueError("historical decision count changed")
    out = dict(seed=SEED, paired_histories=N, cases=rows)
    path = Path(__file__).with_name("results") / "alignment_window.json"
    path.write_text(json.dumps(out, indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
