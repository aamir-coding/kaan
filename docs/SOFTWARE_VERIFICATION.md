# KAAN software verification

**19 December 2026 · Working software · Simulated inputs**

The initial three ledger defects have regression coverage. In the original restart case, a 6 kW motor stops at 08:06 and restarts at 08:07. KAAN records **0.10 kWh** for the observed minute. The prior version booked **0.90 kWh** through 08:15. If the motor stays off and the meter reports continuously, all nine minutes still qualify. This is an estimate of avoided use at the previous load.

## Changes by finding

| Finding | Implemented behavior | Evidence |
|---|---|---|
| Premature credit | Hold the estimate until the expected limit, first restart or first gap. Store the reason and cap in the final row. A second stop requires its own alert. Save provisional state across restart. | `tests/test_ledger_timing.py` exercises breaks, overnight, shift overrun, checkpoint restore, a second episode and acknowledgement on either side of a stop. |
| Blank or repeated acknowledgement | Require a trimmed name of 1–60 characters before changing engine or demo state. An acknowledgement within 15 site minutes of the stop qualifies. Repeating it cannot duplicate the row. | API, demo and direct engine tests cover missing, blank and invalid values and the 15/16-minute boundary. Staff roles identify simulated actions. Names remain self-reported. |
| No-action run still moved loads | Explicitly disable pump moves, maintenance, leak walks, manual alignment and switch-offs in the control. Fail the run on a queued action, staff action, acknowledgement, measure, row, monetary credit or energy change. | All 280 controls had zero of each. A tariff-only row fails even with zero kWh. |
| Missing data could resemble a stop or a saving | Reject missing or nonfinite HTTP power values. A silent meter breaks the idle hit sequence. Exclude affected daily comparisons and exclude compressor-system comparisons when either compressor has a gap. A late reading can update consumption without reopening an interval. | Tests include an hour of silence, a silent trim compressor, an unrelated motor still earning credit and a malformed batch. Missing days can reduce estimated savings. |
| A truncated export could still pass a chain check | The printable report links to its exact row count and last hash. The verifier warns if no reference hash is provided. Small credits retain nine decimal places in kWh in the ledger. | Tests append a new row after a report, download its earlier snapshot, compare a different head, and reject tampering. Keep the dated report independently. A chain check alone cannot authenticate the underlying readings. |
| Sensor study conflated with operational alarm | Replay encoded packets through the actual gateway. Ignore duplicate or older capture minutes and reset hit sequences on a stopped packet. Exactly 15 kW uses explicitly labelled project screening bands. | `tests/test_audit.py`, `sims/results/sim_a.txt` and the Evidence page. The synthetic model assumes one capture per ten minutes. |

Existing signed-off exports have not been recalculated. Recreate demo runs from clean data for the submission. Preserve any old records separately. The software does not issue retroactive adjustments or authenticate operators. The recommendation to retain a dated report outside the gateway requires an actual retained copy.

## Energy and ledger results

The [savings ledger audit](CREDIT_AUDIT.md) covers seven sets of 40 factories. Each has two active scenarios and one no-action control, giving 840 matched simulations. Arrows compare the preceding software release with the revision. The 9000–9039 group was used for investigation. The new holdout is 10000–10039. Each row contains 40 cases.

| Seeds | Scenario | Median energy per unit reduction | Above +1% | Excess kWh | Missing kWh | P90 absolute error |
|---|---|---:|---:|---:|---:|---:|
| 1000–1039 | Conservative | 3.23% | 1 → 0 | 31.3 → 7.8 | 1,192.8 → 1,217.1 | 3.13 → 3.55% |
| 1000–1039 | Moderate | 6.14% | 0 → 0 | 61.0 → 63.2 | 1,676.8 → 1,728.0 | 2.75 → 2.80% |
| 2000–2039 | Conservative | 3.13% | 2 → 2 | 112.2 → 74.3 | 1,196.5 → 1,152.6 | 2.88 → 2.78% |
| 2000–2039 | Moderate | 5.94% | 1 → 1 | 125.9 → 115.6 | 1,837.6 → 1,799.6 | 2.41 → 2.40% |
| 3000–3039 | Conservative | 3.22% | 1 → 1 | 54.6 → 34.1 | 1,284.1 → 1,250.9 | 3.95 → 3.74% |
| 3000–3039 | Moderate | 6.01% | 1 → 1 | 103.3 → 80.5 | 1,572.3 → 1,536.3 | 2.42 → 2.37% |
| 7000–7039 | Conservative | 3.12% | 4 → 4 | 183.9 → 149.2 | 1,231.2 → 1,237.1 | 3.95 → 3.60% |
| 7000–7039 | Moderate | 6.02% | 2 → 2 | 173.5 → 150.6 | 1,792.8 → 1,821.2 | 3.16 → 3.15% |
| 8000–8039 | Conservative | 3.38% | 0 → 0 | 42.6 → 26.2 | 979.2 → 974.0 | 2.80 → 2.74% |
| 8000–8039 | Moderate | 6.10% | 0 → 0 | 40.6 → 25.6 | 1,776.6 → 1,781.5 | 2.26 → 2.35% |
| 9000–9039 | Conservative | 3.33% | 2 → 2 | 101.9 → 89.4 | 1,214.3 → 1,182.3 | 3.60 → 3.34% |
| 9000–9039 | Moderate | 6.17% | 1 → 1 | 47.5 → 44.2 | 1,896.4 → 1,875.5 | 2.80 → 2.61% |
| 10000–10039 | Conservative | 3.01% | 0 → 0 | 55.8 → 45.2 | 1,061.5 → 1,054.5 | 3.85 → 3.97% |
| 10000–10039 | Moderate | 5.81% | 0 → 0 | 59.1 → 56.8 | 1,700.6 → 1,699.7 | 2.62 → 2.65% |

The original cohort's **209.42% and 108.62%** comparison uses before/after **kWh per unit**. Raw **kWh per day** gives **137.94% and 61.73%**. These figures are P90 absolute percentage errors against paired simulated savings.

## Bearing results

Simulation A used 400 healthy and 1,200 fault recordings for a 6205 bearing at 1,480 rpm. The outer-race comparison calibrated its own threshold on those same healthy recordings. Gateway replay uses the maximum of three packet features at 3.2, then requires three consecutive hits. Each non-overlapping group starts with fresh alert state. One leftover recording at each amplitude counts only toward the single-capture result.

| Synthetic input | IIS3DWB study cutoff, about 2.71 | Gateway packet hits | Gateway groups with an alert |
|---|---:|---:|---:|
| Healthy | 4/400 | 0/400 | 0/133 |
| 0.03 g | 88/100 | 72/100 | 11/33 |
| 0.05 g | 100/100 | 100/100 | 33/33 |

The groups are assembled from synthetic captures. These results cannot establish warning time, field sensitivity, monthly false alerts or compliance with a vibration standard.

## Other models

At 720 MWh/year, ₹8/kWh and ₹54,000 annual subscription, energy alone returns ₹75,600 or ₹2,62,800 per year after fees. At the audit's **illustrative** ₹80,000–1,40,000 purchase range, simple payback is **12.7–22.2 or 3.7–6.4 months**. The model keeps assumed maintenance and peak savings separate. The illustrative range is unquoted and does not change the team's approved price.

The battery output separates the hypothetical low-power radio scenario from the board's 10-minute, raw LoRa SF9 configuration. Estimated packet airtime is 308 ms. Board lifetime is unknown until current is measured over a full duty cycle.

## Reproduce and inspect

From the project directory, install `requirements.txt` and put GCC and G++ on PATH for the two host firmware checks. The verification environment used Python 3.13.17, NumPy 2.5.5, SciPy 1.18.1 and GCC/G++ 16.2. All 135 tests passed with no skips. Sixteen new tests cover the reference, compatibility, provisional entries, partial observations, expiry, adverse loads, resumption and the duration rule. A mobile Chrome check at 390 × 844 covered the report, savings ledger, pending and confirmed alignment states and the evidence screen.

```sh
python -m unittest discover -s tests -v
python -m sims.calibrate_demo
python -m sims.check_alignment
python -m sims.sim_a_bearing
python -m sims.sim_b_factories --workers 6
python -m sims.sim_b_factories --seed-start 2000 --workers 6
python -m sims.sim_b_factories --seed-start 3000 --workers 6
python -m sims.sim_b_factories --seed-start 7000 --workers 6
python -m sims.sim_b_factories --seed-start 8000 --workers 6
python -m sims.sim_b_factories --seed-start 9000 --workers 6
python -m sims.sim_b_factories --seed-start 10000 --workers 6
python -m sims.trace_credit_cases
python -m sims.check_compressor_no_change
python -m sims.compare_release
python -m sims.impact_model
python -m sims.battery_model
python -m sims.check_outliers
python tools/check_results.py
```

The tables and full factory records are in `sims/results/`. The checker uses standard-library statistics on the saved rows. See `docs/verification/` for the logs. To check a downloaded CSV, replace HEAD_HASH with the independently retained full hash.

```sh
python tools/verify_ledger.py kaan_mv_ledger.csv HEAD_HASH
```

The C test checks DSP against the Python reference. Three sketches passed syntax checks against stub headers. No target-board build, physical measurements, EcoStruxure test, field trial, hosted deployment, repository push or submission edit was performed. This report supersedes software figures in the original handoff and historical presentation.
