"""Independently check the saved Phase 2 tables. Run after all five cohorts and check_outliers."""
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


def check_paired():
    """Rebuild the signed comparison directly from frozen and current totals."""
    with (ROOT.parents[1] / "docs/verification/before.csv").open(encoding="utf8", newline="") as f:
        original = {(int(r["seed"]), r["case"]): r for r in csv.DictReader(f)}
    with (ROOT / "paired.csv").open(encoding="utf8", newline="") as f:
        details = {(int(r["seed"]), r["case"]): r for r in csv.DictReader(f)}
    summary = read("paired")
    check(len(original) == 600 and len(details) == 400, "paired coverage")
    results = {"previous": [], "prior_check": [], "fresh": []}
    for name in ("sim_b", "sim_b_2000", "sim_b_3000", "sim_b_7000", "sim_b_8000"):
        for row in read(name)["factories"]:
            key = row["seed"], row["case"]
            old = original.pop(key)
            for k in ("true_kwh", "cf_post_kwh", "comp_true_kwh", "staff_actions", "acknowledgements",
                      "alerts", "idle_cards", "acted", "units_ratio"):
                same(float(old[k]), row[k], (key, k))
            if row["case"] == "control":
                same(float(old["ledger_kwh"]), 0, key)
                continue
            rec = details.pop(key)
            shift = row["by_cause"].get("overnight",0.) - float(old["overnight"])
            shift += row["by_cause"].get("leak_repair",0.) - float(old["leak_repair"])
            same(shift, sum(float(rec[k]) for k in ("restored_kwh", "continuation_kwh", "running_adjustment_kwh")), key)
            check(0 <= row["restored_kwh"] <= row["by_cause"].get("overnight", 0.) + 1e-6, key)
            same(row["comp_ledger_kwh"] - float(old["comp_ledger_kwh"]), shift, key)
            for version, data in (("before", old), ("after", row)):
                e = float(data["ledger_kwh"]) - row["true_kwh"]
                b = float(data["comp_ledger_kwh"]) - row["comp_true_kwh"]
                same(e, float(rec[version + "_error_kwh"]), key)
                same(100*e/row["true_kwh"], float(rec[version + "_error_pct"]), key)
                same(b, float(rec[version + "_compressor_bias_kwh"]), key)
            results[{"sim_b_7000": "prior_check", "sim_b_8000": "fresh"}.get(name, "previous")].append(rec)
    check(not original and not details, "unmatched cases")
    results["all"] = results["previous"] + results["prior_check"] + results["fresh"]
    results["original_over"] = [r for r in results["previous"] if float(r["before_error_kwh"]) > 0]
    check(len(results["original_over"]) == 35, "archived starting count")
    with (ROOT / "original_over.csv").open(encoding="utf8", newline="") as f:
        extracted = list(csv.DictReader(f))
    check(sorted(extracted, key=lambda r: (r["seed"],r["case"])) ==
          sorted(results["original_over"], key=lambda r: (r["seed"],r["case"])), "35-case register")
    for scope, records in results.items():
        same(len(records), summary[scope]["n"], scope)
        if scope != "original_over":
            grouped = summary[scope]["paired_intervals"]
            same(grouped["seeds"] * 2, len(records), scope)
            for key, name in (("mean_error_pct", "mean_error_pp"), ("mean_abs_pct","mean_abs_error_pp"),
                              ("mean_error_kwh", "mean_error_kwh"), ("over_count", "over_rate_pp")):
                change = summary[scope]["after"][key]-summary[scope]["before"][key]
                same(grouped[name]["change"], change * (100/len(records) if key == "over_count" else 1.), name)
        for version in ("before", "after"):
            s = summary[scope][version]
            errors = [float(r[version + "_error_pct"]) for r in records]
            biases = [float(r[version + "_compressor_bias_kwh"]) for r in records]
            same(min(errors), s["min_signed_pct"], scope)
            same(sum(errors)/len(records), s["mean_error_pct"], scope)
            kwh = [float(r[version + "_error_kwh"]) for r in records]
            same(sum(kwh)/len(records), s["mean_error_kwh"], scope)
            same(sum(abs(e) for e in kwh)/len(records), s["mae_kwh"], scope)
            same(sum(max(0., e) for e in kwh), s["total_over_kwh"], scope)
            same(sum(max(0., -e) for e in kwh), s["total_under_kwh"], scope)
            same(sum(e > 0 for e in errors), s["over_count"], scope)
            same(sum(e > 1 for e in errors), s["over_1pct"], scope)
            same(max(0, max(errors)), s["max_over"], scope)
            same(quantiles(list(map(abs, errors)), n=10, method="inclusive")[8], s["p90"], scope)
            same(sum(biases)/len(records), s["compressor_bias_kwh"], scope)
            same(sum(map(abs, biases))/len(records), s["compressor_mae_kwh"], scope)
    print("PASS: 600 matched runs, 400 signed comparisons, over-credit counts and compressor subtotals")


def main():
    seen = set()
    failed = {}
    for filename, seed in [("sim_b", 1000), ("sim_b_2000", 2000), ("sim_b_3000", 3000), ("sim_b_7000", 7000), ("sim_b_8000", 8000)]:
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
    check(len(seen) == 600, "incomplete study")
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
    check_paired()
    stress = read("compressor_no_change")
    for study in (stress, stress["without_output"]):
        check(len(study["sites"]) == 120, "negative-control sample size")
        for k in ("eligible_days", "credited_days", "false_kwh"):
            same(sum(r[k] for r in study["sites"]), study["summary"][k], k)
        same(study["summary"]["credited_days"], 0, "false repair credit")
    print("PASS: unchanged compressors with and without production counts")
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
