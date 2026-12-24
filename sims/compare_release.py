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
                  staged_rows=now["staged_rows"], restored_kwh=now["restored_kwh"],
                  continuation_kwh=now["continuation_kwh"])
    for version, credits, total, comp in (
            ("before", before, earlier, float(before["comp_ledger_kwh"])),
            ("after", cause, current, now["comp_ledger_kwh"])):
        result[version + "_error_pct"] = 100 * (total - truth) / truth
        result[version + "_error_kwh"] = total - truth
        result[version + "_compressor_bias_kwh"] = comp - now["comp_true_kwh"]
        for k, value in now["process_true_kwh"].items():
            result[f"{version}_{k}_bias_kwh"] = float(credits.get(k, 0.)) - value
    # A change in the overall ledger must reconcile to affected families.
    leak_change = cause.get("leak_repair", 0.) - float(before["leak_repair"])
    result["running_adjustment_kwh"] = leak_change - now["continuation_kwh"]
    expected = now["restored_kwh"] + leak_change
    if not math.isclose(now["comp_ledger_kwh"] - float(before["comp_ledger_kwh"]), expected, abs_tol=1e-6):
        raise ValueError(f"unexplained compressor change: {key}")
    for k in ("after_shift", "alignment_fix", "repair"):
        expected += cause.get(k, 0.) - float(before[k])
    if not math.isclose(current - earlier, expected, abs_tol=1e-6):
        raise ValueError(f"unexplained change in ledger: {key}")
    for k, added in (("break_idle", 0.), ("overnight", now["restored_kwh"])):
        if not math.isclose(cause.get(k, 0.) - float(before[k]), added, abs_tol=1e-6):
            raise ValueError(f"unexplained {k} credit: {key}")
    return result


def summary(rows):
    s = {"n": len(rows), "events": sum(r["raw_events"] for r in rows),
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
                      mean_error_pct=mean(signed), mean_abs_pct=mean(errors),
                      compressor_over_count=sum(x > 0 for x in biases))
        for cause in ("after_shift", "alignment_fix", "break_idle"):
            values = [r[f"{version}_{cause}_bias_kwh"] for r in rows]
            detail[cause + "_bias_kwh"] = mean(values)
            detail[cause + "_mae_kwh"] = mean(map(abs, values))
    s["over_resolved"] = sum(r["before_error_pct"] > 0 >= r["after_error_pct"] for r in rows)
    s["new_over"] = sum(r["after_error_pct"] > 0 >= r["before_error_pct"] for r in rows)
    for k in ("restored_kwh", "continuation_kwh", "running_adjustment_kwh"):
        s["mean_" + k] = mean(r[k] for r in rows)
    s["compressor_improved"] = sum(abs(r["after_compressor_bias_kwh"]) < abs(r["before_compressor_bias_kwh"]) for r in rows)
    return s


def main():
    with BEFORE.open(encoding="utf-8", newline="") as fh:
        reference = {(int(r["seed"]), r["case"]): r for r in csv.DictReader(fh)}
    rows, report = [], {}
    for first, name in ((1000, "sim_b"), (2000, "sim_b_2000"), (3000, "sim_b_3000"), (7000, "sim_b_7000")):
        for current in json.loads((OUT / (name + ".json")).read_text(encoding="utf8"))["factories"]:
            result = compare(reference.pop((current["seed"], current["case"])), current)
            if result:
                rows.append(result)
        for case in CASES:
            selection = [r for r in rows if first <= r["seed"] < first+40 and r["case"] == case]
            report[f"{first}_{case}"] = summary(selection)
    if reference or len(rows) != 320:
        raise ValueError("incomplete paired results")
    for name, subset in (("previous", rows[:240]), ("fresh", rows[240:]), ("all", rows)):
        report[name] = summary(subset)
    report["original_over"] = summary([r for r in rows[:240] if r["before_error_pct"] > 0])
    for name, s in report.items():
        b, a = s["before"], s["after"]
        print(f"{name:20} MAE compressor {b['compressor_mae_kwh']:.2f} -> {a['compressor_mae_kwh']:.2f} kWh, "
              f"ledger P90 {b['p90']:.2f} -> {a['p90']:.2f}%, within 10% {b['within_10']} -> {a['within_10']}/{s['n']}, "
              f"over {b['over_count']} -> {a['over_count']}, median events/cards {s['median_events']:g}/{s['median_cards']:g}")
    with (OUT / "paired.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (OUT / "paired.json").write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
