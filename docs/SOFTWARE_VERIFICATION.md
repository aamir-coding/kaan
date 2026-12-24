# KAAN software verification

**20 December 2026 · Working software · Simulated inputs**

The [persistent noise audit](PERSISTENT_NOISE_AUDIT.md) covers the current calculation. The [measurement uncertainty audit](MEASUREMENT_UNCERTAINTY.md) describes the preceding comparison. The [production matching audit](PRODUCTION_MATCHING_AUDIT.md) records the previous release. The older power-only comparison remains available for histories with no production counter or no demonstrated output response. The two studies use different inputs. Keep their totals separate.

The initial three ledger defects have regression coverage. In the original restart case, a 6 kW motor stops at 08:06 and restarts at 08:07. KAAN records **0.10 kWh** for the observed minute. The prior version booked **0.90 kWh** through 08:15. If the motor stays off and the meter reports continuously, all nine minutes still qualify. This is an estimate of avoided use at the previous load.

## Changes by finding

| Finding | Implemented behavior | Evidence |
|---|---|---|
| Premature credit | Hold the estimate until the expected limit, first restart or first gap. Store the reason and cap in the final row. A second stop requires its own alert. Save provisional state across restart. | `tests/test_ledger_timing.py` exercises breaks, overnight, shift overrun, checkpoint restore, a second episode and acknowledgement on either side of a stop. |
| Blank or repeated acknowledgement | Require a trimmed name of 1–60 characters before changing engine or demo state. An acknowledgement within 15 site minutes of the stop qualifies. Repeating it cannot duplicate the row. | API, demo and direct engine tests cover missing, blank and invalid values and the 15/16-minute boundary. Staff roles identify simulated actions. Names remain self-reported. |
| No-action run still moved loads | Explicitly disable pump moves, maintenance, leak walks, manual alignment and switch-offs in the control. Fail the run on a queued action, staff action, acknowledgement, measure, row, monetary credit or energy change. | All 360 controls had zero of each. A tariff-only row fails even with zero kWh. |
| Missing data could resemble a stop or a saving | Reject missing or nonfinite HTTP power values. A silent meter breaks the idle hit sequence. Exclude affected daily comparisons and exclude compressor-system comparisons when either compressor has a gap. A late reading can update consumption without reopening an interval. | Tests include an hour of silence, a silent trim compressor, an unrelated motor still earning credit and a malformed batch. Missing days can reduce estimated savings. |
| A truncated export could still pass a chain check | The printable report links to its exact row count and last hash. The verifier warns if no reference hash is provided. Small credits retain nine decimal places in kWh in the ledger. | Tests append a new row after a report, download its earlier snapshot, compare a different head, and reject tampering. Keep the dated report independently. A chain check alone cannot authenticate the underlying readings. |
| Sensor study conflated with operational alarm | Replay encoded packets through the actual gateway. Ignore duplicate or older capture minutes and reset hit sequences on a stopped packet. Exactly 15 kW uses explicitly labelled project screening bands. | `tests/test_audit.py`, `sims/results/sim_a.txt` and the Evidence page. The synthetic model assumes one capture per ten minutes. |

Existing signed-off exports have not been recalculated. Recreate demo runs from clean data for the submission. Preserve any old records separately. The software does not issue retroactive adjustments or authenticate operators. The recommendation to retain a dated report outside the gateway requires an actual retained copy.

## Energy and ledger results

The [factory results table](FACTORY_RESULTS.md) covers nine sets of 40 factories with two action scenarios and a no-action control per seed. Each row compares 40 matched simulated scenarios from the December 19 and December 20 software. All factory groups are regressions. The fresh validation set for this change uses repair histories 18000–18239. The factory study ends before the final day-20 review for the alignment work order. The longer repair studies exercise that path.

| Seeds | Scenario | Median energy per unit reduction | Above +1% | Excess kWh | Missing kWh | P90 absolute error |
|---|---|---:|---:|---:|---:|---:|
| 1000–1039 | Conservative | 3.23% | 0 → 0 | 7.8 → 7.8 | 1,218.1 → 1,218.1 | 3.55 → 3.55% |
| 1000–1039 | Moderate | 6.14% | 0 → 0 | 63.2 → 63.2 | 1,740.4 → 1,740.4 | 2.79 → 2.79% |
| 2000–2039 | Conservative | 3.13% | 1 → 1 | 52.3 → 52.3 | 1,156.4 → 1,156.4 | 2.78 → 2.78% |
| 2000–2039 | Moderate | 5.94% | 0 → 0 | 51.1 → 51.1 | 1,808.4 → 1,808.4 | 2.40 → 2.40% |
| 3000–3039 | Conservative | 3.22% | 1 → 1 | 34.1 → 34.1 | 1,257.4 → 1,257.4 | 3.74 → 3.74% |
| 3000–3039 | Moderate | 6.01% | 1 → 1 | 70.6 → 70.6 | 1,546.1 → 1,546.1 | 2.37 → 2.37% |
| 7000–7039 | Conservative | 3.12% | 4 → 4 | 146.7 → 146.7 | 1,239.1 → 1,239.1 | 3.60 → 3.60% |
| 7000–7039 | Moderate | 6.02% | 2 → 2 | 117.6 → 117.6 | 1,827.9 → 1,827.9 | 2.60 → 2.60% |
| 8000–8039 | Conservative | 3.38% | 0 → 0 | 25.8 → 25.8 | 1,004.5 → 1,004.5 | 2.74 → 2.74% |
| 8000–8039 | Moderate | 6.10% | 0 → 0 | 25.6 → 25.6 | 1,796.8 → 1,796.8 | 2.35 → 2.35% |
| 9000–9039 | Conservative | 3.33% | 2 → 2 | 88.7 → 88.7 | 1,183.1 → 1,183.1 | 3.34 → 3.34% |
| 9000–9039 | Moderate | 6.17% | 1 → 1 | 44.2 → 44.2 | 1,876.6 → 1,876.6 | 2.56 → 2.56% |
| 10000–10039 | Conservative | 3.01% | 0 → 0 | 43.1 → 43.1 | 1,061.6 → 1,061.6 | 3.97 → 3.97% |
| 10000–10039 | Moderate | 5.81% | 0 → 0 | 56.8 → 56.8 | 1,715.1 → 1,715.1 | 2.70 → 2.70% |
| 11000–11039 | Conservative | 3.26% | 1 → 1 | 48.5 → 48.5 | 1,171.1 → 1,171.1 | 3.34 → 3.34% |
| 11000–11039 | Moderate | 6.07% | 0 → 0 | 28.6 → 28.6 | 1,847.5 → 1,847.5 | 2.77 → 2.77% |
| 15000–15039 | Conservative | 3.19% | 0 → 0 | 36.0 → 36.0 | 1,249.7 → 1,249.7 | 3.78 → 3.78% |
| 15000–15039 | Moderate | 6.01% | 0 → 0 | 87.2 → 87.2 | 1,922.1 → 1,922.1 | 3.37 → 3.37% |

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

From the project directory, install `requirements.txt` and put GCC and G++ on PATH for the two host firmware checks. The verification environment used Python 3.13.17, NumPy 2.5.5, SciPy 1.18.1 and GCC/G++ 16.2. The latest 14 tests cover proportional timing, long-history eligibility and one-time review. The preceding 13 tests check timing, serial uncertainty, drift, persistence across restart and agreement between the stress harness and gateway. The production matching suite adds 14 tests for counter coverage, repeated operating points, restart, overlap, and amounts. See the [full test record](verification/unittest.txt) for the executed count. The previous 15 regression tests cover adjacent-day dependence, delayed confirmation, the final review, follow-up evidence, checkpoint recovery, overlap with a partial payment and gap handling. The optional mobile check uses Playwright and installed Chrome at 390 × 844. It covers the savings page, report, screen for a pending second check, limited and full credit, evidence and CSV verification. Run it with `python tools/check_repair_browser.py`.

```sh
python -m unittest discover -s tests -v
python -m sims.calibrate_demo
python -m sims.check_alignment
python -m sims.check_alignment_window
python -m sims.check_repair_noise
python -m sims.check_repair_noise --holdout
python -m sims.check_screen_energy
python -m sims.trace_repair_noise
python -m sims.review_power_only
python -m sims.check_production_repairs
python -m sims.check_production_repairs --holdout
python -m sims.trace_production
python -m sims.check_uncertainty
python -m sims.check_uncertainty --holdout
python -m sims.measurement_diagnostics
python -m sims.check_uncertainty --fresh
python -m sims.trace_persistence
python -m sims.check_repair_history
python -m sims.extend_repairs
python -m sims.check_duration_sampling
python -m sims.trace_ineffective
python -m sims.sim_a_bearing
python -m sims.sim_b_factories --workers 6
python -m sims.sim_b_factories --seed-start 2000 --workers 6
python -m sims.sim_b_factories --seed-start 3000 --workers 6
python -m sims.sim_b_factories --seed-start 7000 --workers 6
python -m sims.sim_b_factories --seed-start 8000 --workers 6
python -m sims.sim_b_factories --seed-start 9000 --workers 6
python -m sims.sim_b_factories --seed-start 10000 --workers 6
python -m sims.sim_b_factories --seed-start 11000 --workers 6
python -m sims.sim_b_factories --seed-start 15000 --workers 6
python -m sims.trace_credit_cases
python -m sims.check_compressor_no_change
python -m sims.compare_release
python -m sims.analyse_stops
python -m sims.trace_recovery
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
