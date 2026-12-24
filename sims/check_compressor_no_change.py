"""Negative control for the lead/trim estimator only.

A maintenance confirmation without a physical change should save nothing.
Test the estimator on successive plant days using the default order-book
variation, completely separately from the end-to-end simulation B controls.
"""
import json
from pathlib import Path

import numpy as np

from kaan.gateway import compressor
from kaan.gateway.engine import Engine, UNLOAD_FRAC
from kaan.site import DAY, WEEK, default_site
from kaan.twin.plant import DAY_START, PlantTwin


def measure(seed, with_output=True):
    eng = Engine(default_site())
    twin = PlantTwin(eng.site, seed=seed, health=False)
    rated, limits = eng.rated_in[eng.comp], eng.on_thr[eng.comp]
    profiles = []
    amount = 0.
    eligible = credited = 0
    for d in range(42):
        mode = eng.site.week_mode[(DAY_START + d*DAY + np.arange(DAY)) % WEEK]
        planned, _, _, units = twin._plan(d, twin.base)
        kw = planned[:, eng.comp]
        rate = float(units.sum() / (units > 0).sum()) if with_output and units.any() else None
        if d < 14:
            profile = compressor.profile(mode, kw, rated, limits)
            if profile:
                profile["rate"] = rate
            profiles.append(profile)
            continue
        if d == 14:
            model = compressor.calibrate(profiles, float(rated[1]), UNLOAD_FRAC)
            if not model:
                raise ValueError(f"pair did not calibrate for seed {seed}")
        if compressor.profile(mode, kw, rated, limits) is not None:
            eligible += 1
        result = compressor.estimate(model, mode, kw, rated, limits, rate)
        if result is not None:
            credited += 1
            amount += float(result[0].sum()) / 60
    return {"seed": seed, "eligible_days": eligible, "credited_days": credited, "false_kwh": amount}


def study(with_output):
    rows = [measure(i, with_output) for first in (4000, 5000, 6000) for i in range(first, first+40)]
    result = {"eligible_days": sum(x["eligible_days"] for x in rows),
              "credited_days": sum(x["credited_days"] for x in rows),
              "sites_credited": sum(x["credited_days"] > 0 for x in rows),
              "false_kwh": sum(x["false_kwh"] for x in rows),
              "max_false_kwh": max(x["false_kwh"] for x in rows)}
    print("with output" if with_output else "without output", result)
    return {"summary": result, "sites": rows}


def main():
    data = study(True)
    data["without_output"] = study(False)
    dest = Path(__file__).parent / "results" / "compressor_no_change.json"
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(json.dumps(data, indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
