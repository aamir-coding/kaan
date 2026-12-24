"""Decompose outlier errors by metering boundary on the same simulated draws."""
import csv
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from kaan.site import DAY
from kaan.twin.plant import DAY_START, PlantTwin
from kaan.gateway.engine import Engine
from sims import sim_b_factories as sim


def diagnose(row):
    start = sim.BASE_DAYS * DAY
    end = start + sim.KAAN_DAYS * DAY

    class TraceTwin(PlantTwin):
        def step(self, n=1):
            t, kw, pf = super().step(n)
            if start <= t < end:
                d, minute = divmod(t - DAY_START, DAY)
                truth[:] += (self._get(d)[1][0][minute] - kw[0]) / 60
            return t, kw, pf

    site = sim.default_site()
    truth = np.zeros(len(site.assets))
    engine = Engine(site)
    with patch.object(sim, "PlantTwin", TraceTwin), patch.object(sim, "Engine", return_value=engine):
        rerun = sim.run_factory((row["seed"], row["case"]))
    for key in ("true_kwh", "ledger_kwh"):
        np.testing.assert_allclose(rerun[key], row[key], atol=1e-6)
    np.testing.assert_allclose(truth.sum(), row["true_kwh"], atol=1e-6)
    groups = {}
    for i, a in enumerate(site.assets):
        group = "compressors" if a.role == "compressor" else a.id
        groups[a.id] = group
    values = {}
    for i, a in enumerate(site.assets):
        values.setdefault(groups[a.id], [0.0, 0.0])[0] += truth[i]
    for r in engine.ledger.rows:
        if start <= r["t_start"] < end:
            values[groups[r["asset_id"]]][1] += r["kwh_saved"]
    np.testing.assert_allclose(sum(v[1] for v in values.values()), row["ledger_kwh"], atol=1e-6)
    for key, (actual, ledger) in values.items():
        yield [row["seed"], row["case"], key, actual, ledger, ledger - actual]


def main():
    folder = Path(sim.OUT)
    rows = []
    for name in ("sim_b.json", "sim_b_2000.json", "sim_b_3000.json", "sim_b_7000.json", "sim_b_8000.json", "sim_b_9000.json", "sim_b_10000.json", "sim_b_11000.json", "sim_b_15000.json"):
        results = json.loads((folder / name).read_text(encoding="utf-8"))["factories"]
        for r in results:
            if r["case"] == "control" or abs(r["ledger_kwh"] - r["true_kwh"]) <= .10 * r["true_kwh"]:
                continue
            parts = list(diagnose(r))
            rows.extend(parts)
            worst = max(parts, key=lambda v: abs(v[-1]))
            print(r["seed"], r["case"], "total bias %.1f kWh, largest component %s %.1f kWh" %
                  (r["ledger_kwh"] - r["true_kwh"], worst[2], worst[-1]), flush=True)
    if not rows:
        print("No active factory cases above 10% absolute error in the nine cohorts.")
    with (folder / "outliers.csv").open("w", newline="", encoding="utf-8") as stream:
        w = csv.writer(stream)
        w.writerow(["seed", "case", "asset_or_group", "true_kwh", "ledger_kwh", "bias_kwh"])
        w.writerows(rows)


if __name__ == "__main__":
    main()
