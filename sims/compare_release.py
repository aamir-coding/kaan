"""Compare like-for-like factory rows with the archived release, using no fitting."""
import csv
import json
import math
from pathlib import Path
from statistics import median, quantiles, mean

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "sims" / "results"
BEFORE = ROOT / "docs" / "verification" / "before.csv"
CASES = ("conservative", "moderate")


def p90(values):
    return quantiles(values, n=10, method="inclusive")[8]


def compare(before, now):
    key = now["seed"], now["case"]
    for k in ("true_kwh", "cf_post_kwh", "comp_true_kwh", "alerts", "idle_cards",
              "acted", "staff_actions", "acknowledgements", "units_ratio"):
        if not math.isclose(float(before[k]), now[k], abs_tol=1e-6):
            raise ValueError(f"scenario changed: {k} {key}")
    earlier = float(before["ledger_kwh"])
    current = now["ledger_kwh"]
    truth = now["true_kwh"]
    cause = now["by_cause"]
    if now["case"] == "control":
        if max(abs(earlier), abs(current), abs(truth), *map(abs, now["process_true_kwh"].values())) > 1e-6:
            raise ValueError(f"control changed: {key}")
        return None

    result = dict(seed=key[0], case=key[1], true_kwh=truth,
                  raw_events=now["alerts"], cards=now["idle_cards"], acted=now["acted"],
                  staged_rows=now["staged_rows"], restored_kwh=now["restored_kwh"]-float(before["restored_kwh"]),
                  continuation_kwh=now["continuation_kwh"]-float(before["continuation_kwh"]))
    for version, credits, total, comp in (
            ("before", before, earlier, float(before["comp_ledger_kwh"])),
            ("after", cause, current, now["comp_ledger_kwh"])):
        result[version + "_error_pct"] = 100 * (total - truth) / truth
        result[version + "_error_kwh"] = total - truth
        result[version + "_compressor_bias_kwh"] = comp - now["comp_true_kwh"]
        for k, value in now["process_true_kwh"].items():
            result[f"{version}_{k}_bias_kwh"] = float(credits.get(k, 0.)) - value
        result[version+"_other_kwh"] = total - truth - sum(
            result[version+"_"+k+"_bias_kwh"] for k in ("compressor","alignment_fix","after_shift","break_idle"))
    result["largest_positive_source_before"] = max(
        ("compressor","alignment_fix","after_shift","break_idle"),
        key=lambda k: result["before_"+k+"_bias_kwh"]) if earlier > truth else ""
    # Attribute every ledger difference to the two revised estimates.
    change = sum(cause.get(k, 0.) - float(before[k]) for k in ("after_shift", "alignment_fix"))
    # Overlapping kW repairs share a daily cap. A change in the first
    # allocation can move exactly the same amount into the other row.
    transfer = cause.get("repair", 0.) - float(before["repair"])
    if abs(transfer) > 1e-6 and not math.isclose(
            transfer, float(before["alignment_fix"]) - cause.get("alignment_fix", 0.), abs_tol=1e-6):
        raise ValueError(f"unexplained repair change: {key}")
    result["repair_transfer_kwh"] = transfer
    if not math.isclose(current - earlier, change + transfer, abs_tol=1e-6):
        raise ValueError(f"unexplained ledger change: {key}")
    for k in ("overnight", "break_idle", "leak_repair"):
        if not math.isclose(cause.get(k, 0.), float(before[k]), abs_tol=1e-6):
            raise ValueError(f"unexpected {k} change: {key}")
    result.update({k: now[k] for k in ("supported_stops","shorter_caps","longer_caps")})
    result["excess_change_kwh"] = max(0.,current-truth) - max(0.,earlier-truth)
    result["shortfall_change_kwh"] = max(0.,truth-current) - max(0.,truth-earlier)
    return result


def isolated_effects(rows):
    """Recombine disjoint subtotals, holding the same metered boundaries fixed."""
    result = {}
    for label, changes in (("previous", ()), ("duration_only", ("after_shift",)),
                           ("alignment_only", ("alignment_fix",)), ("combined", ("after_shift", "alignment_fix"))):
        values = []
        for r in rows:
            delta = sum(r[f"after_{k}_bias_kwh"] - r[f"before_{k}_bias_kwh"] for k in changes)
            if "alignment_fix" in changes:
                delta += r["repair_transfer_kwh"]
            error = r["before_error_kwh"] + delta
            if label == "combined" and not math.isclose(error, r["after_error_kwh"], abs_tol=1e-6):
                raise ValueError("unexplained credit")
            values.append((error, r["true_kwh"]))
        result[label] = dict(excess=sum(max(0.,e) for e,t in values),
                             shortfall=sum(max(0.,-e) for e,t in values),
                             over=sum(e>0 for e,t in values), above_one=sum(100*e>t for e,t in values))
    return result


def summary(rows):
    s = {"n": len(rows), "isolated": isolated_effects(rows), "events": sum(r["raw_events"] for r in rows),
         "cards": sum(r["cards"] for r in rows), "median_events": median(r["raw_events"] for r in rows),
         "median_cards": median(r["cards"] for r in rows), "with_staging": sum(r["staged_rows"] > 0 for r in rows)}
    for version in ("before", "after"):
        signed = [r[version + "_error_pct"] for r in rows]
        errors = list(map(abs, signed))
        biases = [r[version + "_compressor_bias_kwh"] for r in rows]
        s[version] = {"p90": p90(errors), "median": median(errors), "worst": max(errors),
                      "over_count": sum(x > 0 for x in signed), "max_over": max(0., max(signed)),
                      "within_10": sum(e <= 10 for e in errors), "signed_median": median(signed),
                      "compressor_mae_kwh": mean(map(abs, biases)), "compressor_bias_kwh": mean(biases)}
        detail = s[version]
        detail.update(over_1pct=sum(x > 1 for x in signed), over_2pct=sum(x > 2 for x in signed),
                      total_over_kwh=sum(max(0., r[version + "_error_kwh"]) for r in rows),
                      mean_error_kwh=mean(r[version + "_error_kwh"] for r in rows),
                      mae_kwh=mean(abs(r[version + "_error_kwh"]) for r in rows),
                      mean_error_pct=mean(signed), min_signed_pct=min(signed),
                      total_under_kwh=sum(max(0., -r[version+"_error_kwh"]) for r in rows), mean_abs_pct=mean(errors),
                      compressor_over_count=sum(x > 0 for x in biases))
        for cause in ("after_shift", "alignment_fix", "break_idle"):
            values = [r[f"{version}_{cause}_bias_kwh"] for r in rows]
            detail[cause + "_bias_kwh"] = mean(values)
            detail[cause + "_mae_kwh"] = mean(map(abs, values))
            detail[cause + "_excess_kwh"] = sum(max(0.,v) for v in values)
            detail[cause + "_shortfall_kwh"] = sum(max(0.,-v) for v in values)
    s["over_resolved"] = sum(r["before_error_pct"] > 0 >= r["after_error_pct"] for r in rows)
    s["new_over"] = sum(r["after_error_pct"] > 0 >= r["before_error_pct"] for r in rows)
    for k in ("supported_stops","shorter_caps","longer_caps"):
        s[k] = sum(r[k] for r in rows)
    s["above_one_resolved"] = sum(r["before_error_pct"] > 1 >= r["after_error_pct"] for r in rows)
    s["new_above_one"] = sum(r["before_error_pct"] <= 1 < r["after_error_pct"] for r in rows)
    s["shortfall_increased"] = sum(r["shortfall_change_kwh"] > 1e-6 for r in rows)
    s["shortfall_decreased"] = sum(r["shortfall_change_kwh"] < -1e-6 for r in rows)
    s["compressor_improved"] = sum(abs(r["after_compressor_bias_kwh"]) < abs(r["before_compressor_bias_kwh"]) for r in rows)
    return s


def paired_uncertainty(rows, repetitions=10000):
    """Paired percentile intervals. Resample entire factory seeds, not cases."""
    import numpy as np
    by_seed = {}
    for r in rows:
        by_seed.setdefault(r["seed"], {})[r["case"]] = r
    if any(set(pair) != set(CASES) for pair in by_seed.values()):
        raise ValueError("paired intervals require both scenarios per factory")
    def changes(r):
        a, b = r["after_error_pct"], r["before_error_pct"]
        return [a-b, abs(a)-abs(b), 100*((a > 0)-(b > 0)),
                r["after_error_kwh"]-r["before_error_kwh"]]
    samples = np.array([[changes(by_seed[seed][case]) for case in CASES]
                        for seed in sorted(by_seed)]).mean(axis=1)
    rng = np.random.default_rng(20261219)
    # Bound peak memory on a small site computer.
    values = []
    for i in range(0, repetitions, 250):
        n = min(250, repetitions-i)
        idx = rng.integers(len(samples), size=(n, len(samples)))
        values.append(samples[idx].mean(axis=1))
    low, high = np.quantile(np.concatenate(values), [.025, .975], axis=0)
    fields = ["mean_error_pp", "mean_abs_error_pp", "over_rate_pp", "mean_error_kwh"]
    return {"seeds": len(samples), "resamples": repetitions,
            **{name: {"change": float(delta), "lower": float(lo), "upper": float(hi)}
               for name, delta, lo, hi in zip(fields, samples.mean(axis=0), low, high)}}


def main():
    with BEFORE.open(encoding="utf-8", newline="") as fh:
        reference = {(int(r["seed"]), r["case"]): r for r in csv.DictReader(fh)}
    rows, report = [], {}
    for first, name in ((1000, "sim_b"), (2000, "sim_b_2000"), (3000, "sim_b_3000"), (7000, "sim_b_7000"), (8000, "sim_b_8000"), (9000, "sim_b_9000"), (10000, "sim_b_10000"), (11000, "sim_b_11000"), (15000, "sim_b_15000")):
        for current in json.loads((OUT / (name + ".json")).read_text(encoding="utf8"))["factories"]:
            result = compare(reference.pop((current["seed"], current["case"])), current)
            if result:
                rows.append(result)
        for case in CASES:
            selection = [r for r in rows if first <= r["seed"] < first+40 and r["case"] == case]
            report[f"{first}_{case}"] = summary(selection)
    if reference or len(rows) != 720:
        raise ValueError("incomplete paired results")
    for name, subset in (("previous", rows[:240]), ("prior_check", rows[240:400]), ("regression", rows[400:480]), ("prior_holdout", rows[480:560]),
                         ("prior_duration", rows[560:640]), ("historical_cases", rows[:640]), ("fresh", rows[640:]), ("all", rows)):
        report[name] = summary(subset)
        report[name]["paired_intervals"] = paired_uncertainty(subset)
    positive = [r for r in rows[:240] if r["before_error_pct"] > 0]
    report["original_over"] = summary(positive)
    with (OUT / "original_over.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(sorted(positive, key=lambda r: -r["before_error_pct"]))
    # Include the earlier release so the last 80-case regression can be reconstructed.
    with BEFORE.with_name("regression_history.csv").open(encoding="utf8", newline="") as history:
        old = {(int(x["seed"]),x["case"]): x for x in csv.DictReader(history)}
    events = []
    for r in rows[:640]:
        prior = old[r["seed"],r["case"]]
        if not math.isclose(float(prior["after_error_pct"]),r["before_error_pct"],abs_tol=1e-6):
            raise ValueError("archived reference does not match the preceding study")
        row = {k:r[k] for k in ("seed","case","true_kwh")}
        for k in ("error_pct","error_kwh","after_shift_bias_kwh","compressor_bias_kwh","alignment_fix_bias_kwh"):
            row["historical_"+k]=float(prior["before_"+k])
            for v in ("before","after"):
                row[v+"_"+k]=r[v+"_"+k]
        row["historical_excess_increase_kwh"]=max(0.,r["before_error_kwh"])-max(0.,row["historical_error_kwh"])
        row["current_excess_change_kwh"]=r["excess_change_kwh"]
        events.append(row)
    with (OUT / "threshold_review.csv").open("w",newline="",encoding="utf8") as f:
        writer=csv.DictWriter(f, fieldnames=list(events[0]))
        writer.writeheader()
        writer.writerows(sorted(events,key=lambda r:-r["before_error_pct"]))
    for name, s in report.items():
        b, a = s["before"], s["after"]
        print(f"{name:20} MAE shift {b['after_shift_mae_kwh']:.2f} -> {a['after_shift_mae_kwh']:.2f} kWh, "
              f"ledger P90 {b['p90']:.2f} -> {a['p90']:.2f}%, within 10% {b['within_10']} -> {a['within_10']}/{s['n']}, "
              f"over {b['over_count']} -> {a['over_count']}, median events/cards {s['median_events']:g}/{s['median_cards']:g}")
    with (OUT / "paired.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (OUT / "paired.json").write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
