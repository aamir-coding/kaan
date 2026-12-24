"""Inspect the first passing test on an ineffective synthetic repair."""
from pathlib import Path
from random import Random
from statistics import mean, variance
import json

from kaan.gateway.uncertainty import alignment_confirmed, sustained_small_drop
from sims.check_alignment import estimate


def main():
    rng = Random(14070)
    a = [16*rng.gauss(1, .01) for _ in range(18)]
    b = [16*rng.gauss(1, .01) for _ in range(18)]
    checks = []
    for i in range(5, 19):
        gap = mean(a)-mean(b[:i])
        base, observed = variance(a), variance(b[:i])
        old = (base/len(a) + observed/i)**.5
        new = (base/len(a) + (max(base, observed) if i<10 else observed)/i)**.5
        checks.append(dict(day=i, drop_kw=gap, original_ratio=gap/old, adjusted_ratio=gap/new,
                           confirmed=alignment_confirmed(a[::-1], b[:i]),
                           limited=sustained_small_drop(a[::-1], b[:i])))
    out = dict(seed=14070, pre_kw=a, post_kw=b, checks=checks, posted=estimate(a,b,"with_reference"))
    path = Path(__file__).resolve().parents[1]/"docs/verification/repair_14070.json"
    path.write_text(json.dumps(out, indent=2), encoding="utf8")
    print("14070 posted", out["posted"], "kWh")


if __name__ == "__main__":
    main()
