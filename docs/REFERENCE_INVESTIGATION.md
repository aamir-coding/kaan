# Can a second meter verify KAAN’s small repairs?

**20 December 2026 · Synthetic evidence only · No change to the savings ledger**

**Decision.** Keep the timing and persistence checks. A second electrical meter is useful for distinguishing an instrument problem from actual changes in power demand. By itself it cannot determine why a motor draws less power. For the bench, measure mechanical output independently and compare like-for-like operating points. Keep those results separate from savings payments.

## Which cases were investigated?

We reconstructed the 18 cases at 0.5% improvement and 64 at 1.5% that lost payment in the [earlier study](PERSISTENT_NOISE_AUDIT.md). We also reconstructed all 11 previously paid controls with no repair effect. Each trace uses 18 pre-work days, an excluded maintenance day and 20 post-work days. All have 1% daily noise. The 82 are a selected historical group, distinct from the 221 payments withheld in the subsequent release. They span repeated disturbance paths at different production mixes.

* The gateway classified all 82 as gradual changes. For 81 the daily disturbance correlation was 0.95 and for one it was 0.8. The clean change near the work date was too small relative to ordinary movement.
* All 11 controls failed the persistence check. The current payment on the original records is zero for all 93. The simulated savings in the 82 under the original shared-load assumptions total **4,466.89 kWh**. No historical record was amended.
* In the earlier 120-day experiment, four of the 82 already received some credit at day 20 because the experiment added two pre-work readings to the short baseline. None of the 82 received a deferred release. The [case file](../sims/results/reference_cases.csv) distinguishes original, extended and hypothetical results.

## What would a second meter see?

The same original signal is compatible with two explanations. We generated a second channel with independent uniform error within ±0.10% per observation and passed that channel alone through the unchanged 20-day settlement code. We reused the same reference errors across the two explanations. This comparison measures the consequences of substituting channels. It never writes a ledger.

| Source of original disturbance | 0.5% repairs paid | 1.5% repairs paid | Ineffective paid | Excess kWh | Missed kWh |
|---|---:|---:|---:|---:|---:|
| First meter only | 17/18 | 64/64 | 0/11 | 0 | 928.65 |
| Actual power demand shared by both meters | 1/18 | 3/64 | 0/11 | 2.46 | 4,318.95 |

In the first model true consumption follows the nominal output curve, so true savings are 4,502.40 kWh. In the second model power demand itself fluctuates. The true savings differ accordingly. In the shared case with seed 20261225, low output, index 260, the second meter would award **21.54 kWh** against **19.08 kWh**. A small independent reading difference moved a borderline order across the timing threshold.

### Check beyond the selected cases

We reran the full 138,000 histories of the third cohort (20270103) with shared load and new independent reference errors (20270109). This includes the full denominator before any screening. Both channels paid zero of 120,000 ineffective orders. Among 18,000 genuine orders, substituting the reference channel reduced paid orders from 1,731 to 1,564. Missed savings rose from 778,098.50 to 782,393.98 kWh (**+4,295.47** using unrounded values). Aggregate excess rose from 33.73 to 34.39 kWh. Five orders had higher individual excess, including three at 1.5% improvement. This rules out automatic substitution under the project's over-credit constraint. These synthetic totals sum scenarios, so they do not represent one site's annual performance.

[Results by output mix and persistence](../sims/results/reference_shared.csv) · [Reproduction code](../sims/check_reference_shared.py)

## Controlled measurements

The second experiment asks how precise *new* evidence would need to be. We assumed that the same fractional improvement applies at both test points. The new readings do not preserve the historical disturbances. The 82 scenarios have 48 distinct disturbance IDs and the 11 controls have ten. The simulator uses these IDs to pair random draws. The reviewer receives a fixed plan and actual test columns only. It has no access to a true effect or expected saving.

The test uses two operating points with nominal inputs of 13 and 19 kW. At each point the per-reading budget B is the sum of absolute electrical and operating-condition allowances. Each observation of torque and speed must satisfy the planned operating budget. The reviewer computes the following margin separately at each point.

```text
margin in kW = smallest before reading − largest after reading − 2 × B
```

Both margins must be positive. The margin is a conservative lower estimate of a drop in electrical input at the planned point if each reading stays within its declared bound and the reference condition is stable within each period. It is neither proof of cause nor a confidence interval. No amount is multiplied by production hours. Under these assumptions even worst-case errors cannot hide an improvement strictly greater than 4B in kW. At 13 kW a 0.5% improvement is 65 W. The example's 0.10% budget is 13 W per reading, including both meter and duty uncertainty. **These are design targets. No instrument has been shown to meet them.**

| Total bound per reading | Selected 0.5% / 18 | Selected 1.5% / 64 | Fresh 0.25% / 1,000 | Fresh 0.5% / 1,000 | Fresh 1.5% / 1,000 | Hidden load drop falsely supported / 1,000 |
|---|---:|---:|---:|---:|---:|---:|
| 0.05% | 18 | 64 | 1,000 | 1,000 | 1,000 | 1,000 |
| 0.10% | 18 | 64 | 603 | 1,000 | 1,000 | 1,000 |
| 0.15% | 18 | 64 | 38 | 993 | 1,000 | 993 |
| 0.25% | 4 | 64 | 0 | 166 | 1,000 | 166 |
| 0.50% | 0 | 59 | 0 | 0 | 917 | 0 |

At every budget the reviewer supported **0/11 historical control labels and 0/1,000 new unchanged controls**. A measured 0.5% shaft-load reduction with no repair invalidated all 1,000 trials at each budget. The last column shows the same reduction concealed in the shaft readings. At 0.10% all 1,000 falsely appeared to support a repair. Those inputs are identical to genuine improvement inputs, as the unit test demonstrates. An unchecked change in operating conditions or a misleading reference signal defeats this method.

The 30,000 trial combinations use the same 1,000 random histories across six conditions and five budgets. They are paired sensitivity comparisons. The electrical bound is 60% of B, with 80% of the electrical error allowance assigned to a persistent period offset and 20% to repeat variation. The other 40% of B covers observed load displacement, shaft measurement error and residual variation. The simulator uses bounded uniform draws. It assumes stable speed, temperature and production rate, known load sensitivity, and no unreported concurrent work except in the explicit failure test. Field accuracy remains unknown.

[Trial results](../sims/results/reference_trials.csv) · [Generator](../sims/check_reference.py) · [Read-only reviewer](../tools/review_reference.py)

## Bench procedure

1. **Start with a no-change trial.** Reserve a reference electrical power meter and an independently measured shaft torque and speed channel. Keep the KAAN meter recording in parallel for diagnosis. If independent mechanical output cannot be measured, keep the order unverified. Check calibration and synchronisation records, and repeat the reference checks after the trial. Record product mix, operating mode, ambient conditions, temperature and any other changes.
2. **Freeze a plan before the first session.** Copy the [example plan](reference/example_plan.json) outside the generated example directory. Replace all demo values and IDs. Document the averaging interval, steady-state criteria, rate units, calibration evidence, instrument independence, accepted tolerances and an engineering basis for each bound. Archive a dated copy externally. The utility cannot authenticate IDs, enforce prior registration or certify calibration.
3. **Budget measurement errors.** For each point set `meter_kw` to a worst-case per-reading electrical error including drift. Set `duty_kw` to the allowed operating contribution. Supply `shaft_error_fraction` as the absolute error of torque times rpm divided by the target product. Supply `kw_per_fraction` as a conservative upper slope in electrical kW per unit fractional shaft-output change. Include other uncertainty in `residual_kw`. The check requires (absolute fractional shaft mismatch + shaft error) × slope + residual ≤ duty allowance. A manufacturer's typical accuracy or the scatter of eight readings alone cannot establish these bounds.
4. **Record all sessions.** Use [blank CSV](reference/blank.csv) and [worked synthetic readings](reference/example_readings.csv). Use four scheduled dates before work and four after, excluding all work dates. On each date record both planned points, each once, under one unique session ID. Use synchronized interval averages in rpm, N·m, °C, the agreed production rate unit and electrical kW from the reference. Retain original traces. Four visits per side are an experimental choice for repeatability checks. They provide no statistical independence guarantee.
5. **Review the entire record.** Investigate rejected readings, missing visits, changes to meters, calibration or operating mode. Keep a failed no-change check as a failed control. Repeat the protocol with a known load change and require rejection before trying a documented repair. Keep both margins and raw records for review. Never select a smaller bound after seeing the outcome.

Run from the project root with the project's Python environment.

```powershell
python tools/review_reference.py docs/reference/example_plan.json docs/reference/example_readings.csv
python -m sims.check_reference --check
python -m sims.check_reference_shared --check
python tools/check_results.py
python -m unittest discover -s tests -v
```

The CLI returns 0 for supported, 1 for inconclusive and 2 for invalid. The example returns margins of 0.03438 and 0.05304 kW. An inconclusive result leaves the amount unknown. To regenerate simulated CSVs and examples, omit the two `--check` flags. Keep field files elsewhere.

## Verification and scope

All 228 tests passed, including 11 new tests. We regenerated all 414,000 matched histories across the three existing seeds and reconciled all 21,286 eligible settlements. We also recomputed the 93-case comparison, the 30,000 controlled combinations and the 138,000-case substitution study. The project results checker passed on existing outputs. The gateway, firmware, browser and settlement code are unchanged. The longer factory and unrelated simulations were not regenerated in this investigation. No hardware was measured or deployed.

[Unit test log](verification/reference/tests.txt) · [Numerical checks](verification/reference/results.txt) · [Controlled simulations](verification/reference/check.txt) · [Meter substitution](verification/reference/shared.txt)
