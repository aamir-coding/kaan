"""Sampling bias and reference mismatch at a single elapsed time, in minutes.

This is a sensitivity calculation against a known synthetic conditional mean.
It does not model a whole plant, particular motor outcomes or meter gaps.
"""
import json
from pathlib import Path

import numpy as np

from kaan.gateway.uncertainty import overrun
from kaan.site import default_site

SEED = 20261221
N = 5000
ELAPSED = 10


def main():
    site = default_site()
    profile = site.overrun_profile
    durations = np.array([int(t) for t, c in sorted(profile["minutes"].items()) for _ in range(c)])
    rng = np.random.default_rng(SEED)
    rows = []
    for size in (20, 50):
        # Use the same samples for each scale within a history size.
        indices = rng.integers(0, len(durations), size=(N, size))
        for scale in (.75, 1., 1.25):
            population = np.maximum(1, np.rint(scale*durations)).astype(int)
            target = float(population[population>ELAPSED].mean())-ELAPSED
            changes = []
            for sample in population[indices]:
                evidence = {}
                point, reserve, _ = overrun(sample.tolist(), ELAPSED, 45,
                                            typical=site.typical_overrun_min, profile=profile,
                                            evidence=evidence)
                current = round(point-reserve)
                old = round(evidence.get("before_restore_min",point-reserve))
                if old != current:
                    changes.append([old,current])
            row = dict(size=size, scale=scale, target=target, changed=len(changes), minutes=changes)
            for i, key in enumerate(("previous","current")):
                errors = [pair[i]-target for pair in changes]
                row[key] = dict(excess=sum(max(0.,x) for x in errors),
                                shortfall=sum(max(0.,-x) for x in errors))
            rows.append(row)
            print(size,scale,len(changes),round(target,2),row["previous"],row["current"],flush=True)
    out = dict(seed=SEED, elapsed=ELAPSED, histories=N, cases=rows)
    path = Path(__file__).with_name("results")/"duration_sampling.json"
    path.write_text(json.dumps(out, indent=2),encoding="utf8")


if __name__ == "__main__":
    main()
