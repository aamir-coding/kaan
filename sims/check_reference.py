"""Compare a second meter with additional controlled measurements, entirely offline."""
import argparse
import csv
import io
from random import Random
import json

from sims.reference_replay import RESULTS, ROOT, replay, report
from tools.review_reference import FIELDS, IDS, review

EXAMPLES = ROOT / "docs/reference"
BUDGETS = (.0005, .001, .0015, .0025, .005)
EFFECTS = (0., .0025, .005, .015)
N = 1000


def plan_for(budget):
    points = {}
    for name, rate in (("A", 1.), ("B", 3.)):
        kw = 10 + 3*rate
        points[name] = dict(rate=rate, rate_tol=.001, rpm=1480, rpm_tol=2,
                            temperature_c=50, temperature_c_tol=1,
                            torque_nm=kw*5, shaft_error_fraction=budget*.1,
                            kw_per_fraction=kw, residual_kw=round(kw*budget*.15, 10),
                            meter_kw=round(kw*budget*.6, 9), duty_kw=round(kw*budget*.4, 9))
    return dict(order="SYNTHETIC-1", asset="demo", reference="REF-1", site_meter="SITE-1",
                calibration="DEMO-CAL", protocol="DEMO-A", controlled=True, shaft_meter="SHAFT-1",
                dates=[f"2026-12-{i:02d}" for i in range(6, 15) if i != 10],
                work_start="2026-12-10", work_end="2026-12-10",
                bound_source="Simulated bounds only. Replace before any field use.", points=points)


def observations(plan, effect, trial_id, load_shift=0., hidden=False):
    # Share the disturbances across budget and effect comparisons.
    rng = Random(f"controlled-20270108-{trial_id}")
    rows = []
    for after in (False, True):
        offset = rng.uniform(-1, 1)  # persistent across all four dates and both points
        for i in range(4):
            day = 11+i if after else 6+i
            for name, p in plan["points"].items():
                nominal = 10 + 3*p["rate"]
                true_kw = nominal*(1 - (effect + load_shift)*after)
                meter = p["meter_kw"]*(.8*offset + .2*rng.uniform(-1, 1))
                # A measured load offset, remaining shaft error and nuisance variation.
                offset_fraction = p["duty_kw"]/nominal*.35*rng.uniform(-1, 1)
                duty = nominal*(offset_fraction + p["shaft_error_fraction"]*rng.uniform(-1, 1))
                duty += p["residual_kw"]*rng.uniform(-1, 1)
                measured = offset_fraction - (load_shift if after and not hidden else 0)
                rows.append(dict(**{k: plan[k] for k in IDS}, session=f"run-{day}",
                                 date=f"2026-12-{day:02d}", point=name, rate=p["rate"],
                                 rpm=p["rpm"], temperature_c=p["temperature_c"],
                                 torque_nm=p["torque_nm"]*(1 + measured),
                                 kw=round(true_kw + meter + duty, 10)))
    return rows


def simulate():
    for budget in BUDGETS:
        plan = plan_for(budget)
        for effect, shift, hidden in ([(e, 0., False) for e in EFFECTS]
                                     + [(0., .005, False), (0., .005, True)]):
            count = rejected = 0
            for i in range(N):
                try:
                    result = review(plan, observations(plan, effect, i, shift, hidden))
                except ValueError as exc:
                    if not shift or hidden or str(exc) != "shaft load outside budget":
                        raise
                    rejected += 1
                    continue
                if shift and not hidden:
                    raise ValueError("measured load shift missed")
                supported = result["status"] == "supported"
                count += int(supported)
                if not shift:
                    if supported and not effect:
                        raise ValueError("ineffective repair accepted")
                    for name, margin in result["lower_margin_kw"].items():
                        nominal = 10 + 3*plan["points"][name]["rate"]
                        if margin > nominal*effect + 1e-8:
                            raise ValueError("lower bound too large")
            yield dict(budget=budget, effect=effect, load_change=shift, hidden=hidden,
                       trials=N, supported=count, inconclusive=N-count-rejected, invalid=rejected)


def csv_text(rows, fields=None):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=fields or list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Recompute and compare without writing")
    args = parser.parse_args()
    cases = list(replay())
    report(cases)
    for row in cases:
        trial_id = (row["seed"], row["rho"], row["index"])
        for b in BUDGETS:
            plan = plan_for(b)
            outcome = review(plan, observations(plan, row["effect"], trial_id))
            if not row["effect"] and outcome["status"] == "supported":
                raise ValueError("ineffective work supported")
            row[f"controlled_{round(b*10000)}bp"] = outcome["status"]
    fresh = list(simulate())
    for b in BUDGETS:
        print(f"per-reading bound {b:.2%}", "selected supported",
              [sum(c[f"controlled_{round(b*10000)}bp"] == "supported" for c in cases
                   if c["effect"] == e) for e in (0., .005, .015)],
              "fresh at 0, .25, .5, 1.5%, then measured and hidden shifts",
              [r["supported"] for r in fresh if r["budget"] == b])
    plan = plan_for(.001)
    files = {
        RESULTS / "reference_cases.csv": csv_text(cases),
        RESULTS / "reference_trials.csv": csv_text(fresh),
        EXAMPLES / "example_plan.json": json.dumps(plan, indent=2) + "\n",
        EXAMPLES / "example_readings.csv": csv_text(observations(plan, .005, "example"), FIELDS),
        EXAMPLES / "blank.csv": csv_text([], FIELDS),
    }
    for file, content in files.items():
        if args.check:
            if file.read_text(encoding="utf8") != content:
                raise ValueError(f"evidence differs: {file}")
        else:
            file.parent.mkdir(exist_ok=True, parents=True)
            file.write_text(content, encoding="utf8")
    print("Reference review passed. All inputs simulated. No ledger entries.")


if __name__ == "__main__":
    main()
