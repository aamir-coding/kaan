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
    # Reconstruct the earlier compressor subtotal using the *unchanged* meter
    # credits plus the earlier leak credit. Check the attribution delta in full.
    for k in ("true_kwh", "cf_post_kwh", "alerts", "acted", "staff_actions", "acknowledgements", "units_ratio"):
        if not math.isclose(float(before[k]), now[k], abs_tol=1e-6):
            raise ValueError(f"scenario changed: {k} {now['seed']} {now['case']}")
    earlier = float(before["ledger_kwh"])
    current = now["ledger_kwh"]
    delta = now["by_cause"].get("leak_repair", 0.) - float(before["leak_credit"])
    overlap = earlier + delta - current
    if overlap < -1e-6 or overlap > float(before["maintenance_credit"]) + 1e-6:
        raise ValueError(f"unexplained credit change, seed {now['seed']}")
    for k in ("break_idle", "overnight", "after_shift", "peak_shift"):
        if not math.isclose(float(before[k]), now["by_cause"].get(k, 0.), abs_tol=1e-6):
            raise ValueError(f"changed non-repair credit, seed {now['seed']}: {k}")
    truth = now["true_kwh"]
    if now["case"] == "control":
        if max(abs(earlier), abs(current), abs(truth)) > 1e-6:
            raise ValueError("control changed")
        return None
    comp = now["comp_ledger_kwh"] - now["comp_true_kwh"]
    return dict(seed=now["seed"], case=now["case"], true_kwh=truth,
                before_error_pct=100*(earlier-truth)/truth, after_error_pct=100*(current-truth)/truth,
                before_compressor_bias_kwh=comp-delta, after_compressor_bias_kwh=comp,
                overlap_removed_kwh=round(overlap, 6), raw_events=now["alerts"], cards=now["idle_cards"], acted=now["acted"],
                staged_rows=now["staged_rows"], trim_fixed_kwh=now["trim_fixed_kwh"])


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
    s["compressor_improved"] = sum(abs(r["after_compressor_bias_kwh"]) < abs(r["before_compressor_bias_kwh"]) for r in rows)
    return s


def main():
    with BEFORE.open(encoding="utf-8", newline="") as fh:
        reference = {(int(r["seed"]), r["case"]): r for r in csv.DictReader(fh)}
    rows, report = [], {}
    for first, name in ((1000, "sim_b"), (2000, "sim_b_2000"), (3000, "sim_b_3000")):
        for current in json.loads((OUT / (name + ".json")).read_text(encoding="utf8"))["factories"]:
            result = compare(reference.pop((current["seed"], current["case"])), current)
            if result:
                rows.append(result)
        for case in CASES:
            selection = [r for r in rows if first <= r["seed"] < first+40 and r["case"] == case]
            report[f"{first}_{case}"] = summary(selection)
    if reference or len(rows) != 240:
        raise ValueError("incomplete paired results")
    for name, subset in (("previous", rows[:160]), ("fresh", rows[160:]), ("all", rows)):
        report[name] = summary(subset)
    for name, s in report.items():
        b, a = s["before"], s["after"]
        print(f"{name:20} MAE compressor {b['compressor_mae_kwh']:.2f} -> {a['compressor_mae_kwh']:.2f} kWh, "
              f"ledger P90 {b['p90']:.2f} -> {a['p90']:.2f}%, within 10% {b['within_10']} -> {a['within_10']}/{s['n']}, "
              f"median events/cards {s['median_events']:g}/{s['median_cards']:g}")
    with (OUT / "paired.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (OUT / "paired.json").write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
