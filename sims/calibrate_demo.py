"""Create demo-only commissioning references from independent synthetic meter days.

No paired counterfactual, model parameters or evaluation seeds are used.
Run from the project root with python -m sims.calibrate_demo.
"""
from collections import Counter
import json
from pathlib import Path
from statistics import fmean, stdev, median

import numpy as np

from kaan.site import DAY, PROD, WEEK, default_site
from kaan.twin.plant import DAY_START, PlantTwin


def observations(seed):
    site = default_site()
    twin = PlantTwin(site, seed=seed, health=False)
    blower = twin.idx["B1"]
    pre, post, stops = [], [], []
    for day in range(42):
        if day == 21:
            twin.fix_alignment("B1")
        kw = twin._plan(day, twin.params)[0]
        prod = site.week_mode[(day * DAY + DAY_START + np.arange(DAY)) % WEEK] == PROD
        if not prod.any():
            continue
        (pre if day < 21 else post).append(float(kw[prod, blower].mean()))
        # Nobody switches off a motor during this observation period.
        night = kw[np.flatnonzero(prod)[-1]+1:, twin.is_proc]
        for series in night.T:
            off = np.flatnonzero(series < 0.1)
            if len(off) and off[0] > 0:
                stops.append(int(off[0]))
    return dict(seed=seed, before_kw=fmean(pre), after_kw=fmean(post),
                drop_fraction=1-fmean(post)/fmean(pre), completed_min=stops)


def main():
    records = [observations(i) for i in range(12000, 12040)]
    drops = [r["drop_fraction"] for r in records]
    runs = [t for r in records for t in r["completed_min"]]
    profile = dict(alignment_fraction=round(fmean(drops), 6),
                   alignment_sd=round(stdev(drops), 6),
                   typical_overrun_min=median(runs),
                   durations=dict(sorted(Counter(runs).items())))
    output = Path(__file__).with_name("results") / "commissioning.json"
    output.write_text(json.dumps(dict(profile=profile, observations=records), indent=2), encoding="utf8")
    print("40 synthetic reference factories", len(runs), "runs", fmean(runs), "min mean")
    print({k:v for k,v in profile.items() if k!="durations"})


if __name__ == "__main__":
    main()
