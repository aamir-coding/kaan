"""Independently check the saved Phase 2 tables. Run after both cohorts and check_outliers."""
import csv
import json
import math
from pathlib import Path
from statistics import median, quantiles

ROOT = Path(__file__).resolve().parents[1] / "sims" / "results"


def check(condition, message):
    if not condition:
        raise ValueError(message)


def same(a, b, label):
    check(math.isclose(a, b, abs_tol=1e-7), f"{label}: {a} != {b}")


def read(name):
    return json.loads((ROOT / (name + ".json")).read_text(encoding="utf8"))


def main():
    seen = set()
    failed = {}
    for filename, seed in [("sim_b", 1000), ("sim_b_2000", 2000), ("sim_b_3000", 3000)]:
        data = read(filename)
        summary = data["summary"]
        check(len(data["factories"]) == 120 and summary["seed_start"] == seed, filename)
        for case, c in summary["cases"].items():
            rows = [row for row in data["factories"] if row["case"] == case]
            check(sorted(row["seed"] for row in rows) == list(range(seed, seed + 40)), "seed coverage")
            errors, savings = [], []
            for row in rows:
                key = row["seed"], case
                check(key not in seen and row["chain_ok"], key)
                seen.add(key)
                same(sum(row["idle_by_kind"].values()), row["alerts"], key)
                same(sum(row["cards_by_kind"].values()), row["idle_cards"], key)
                check(0 <= row["idle_cards"] <= row["alerts"], key)
                check(0 <= row["trim_fixed_kwh"] <= row["by_cause"].get("leak_repair", 0) + 1e-6, key)
                truth = row["true_kwh"]
                same(sum(row["by_cause"].values()), row["ledger_kwh"], key)
                if case == "control":
                    for k in ("acted", "staff_actions", "acknowledgements", "scheduled", "measures",
                              "ledger_rows", "ledger_kwh", "ledger_rupees", "true_kwh"):
                        same(row[k], 0, (key, k))
                    continue
                check(truth > 0, key)
                savings.append(100 * truth / row["cf_post_kwh"])
                errors.append(100 * abs(row["ledger_kwh"] - truth) / truth)
                if errors[-1] > 10:
                    failed[key] = (truth, row["ledger_kwh"])
            same(median(row["idle_cards"] for row in rows), c["idle_cards_median"], case)
            if case == "control":
                print(filename, "40 controls clean")
                continue
            same(sum(abs(r["comp_true_kwh"] - r["comp_ledger_kwh"]) for r in rows) / len(rows),
                 c["compressor_mae_kwh"], case)
            same(median(savings), c["energy_per_unit_fall_pct"]["median"], case)
            for label, values in (("ledger_error_pct", errors), ("before_after_sec_error_pct", [
                    100 * abs(r["sec_est_kwh"] / r["true_kwh"] - 1) for r in rows]),
                    ("before_after_raw_error_pct", [100 * abs(r["raw_est_kwh"] / r["true_kwh"] - 1) for r in rows])):
                same(median(values), c[label]["median"], label)
                same(quantiles(values, n=10, method="inclusive")[8], c[label]["p90"], label)
            same(sum(e <= 10 for e in errors), c["ledger_error_pct"]["within_10"], case)
            print(filename, case, "40 seeds, energy percentages and all three error tables agree")
    check(len(seen) == 360, "incomplete study")
    traces = {}
    with (ROOT / "outliers.csv").open(encoding="utf8", newline="") as f:
        for r in csv.DictReader(f):
            k = int(r["seed"]), r["case"]
            pair = traces.setdefault(k, [0., 0.])
            pair[0] += float(r["true_kwh"])
            pair[1] += float(r["ledger_kwh"])
    check(traces.keys() == failed.keys(), "outlier coverage")
    for key in traces:
        for actual, expected in zip(traces[key], failed[key]):
            same(actual, expected, key)
    print(len(traces), "outlier replays reconcile to both original totals")
    a = read("sim_a")
    g = a["gateway"]
    groups = [g["healthy"], *g["faults"]]
    same(sum(r["captures"] for r in groups), a["n_recordings"], "sample size")
    for r in groups:
        check((r["groups"], r["ungrouped"]) == divmod(r["captures"], g["required_hits"]), "group size")
        check(0 <= r["alerts"] <= r["groups"] and r["alerts"] * g["required_hits"] <= r["packet_hits"], "hit count")
    for c in read("impact")["result"]["cases"].values():
        same(c["energy_only_net_rs"], c["energy_rs"] - c["subscription_rs"], "annual value")
    check(read("battery")["firmware"]["years"] is None, "unmeasured board life")
    print("PASS: sample accounting, financial arithmetic and unmeasured battery status")


if __name__ == "__main__":
    main()
