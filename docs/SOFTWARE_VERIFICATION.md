# KAAN software verification

**18 December 2026 · Working software · Simulated inputs**

The initial three ledger defects have regression coverage. In the original restart case, a 6 kW motor stops at 08:06 and restarts at 08:07. KAAN records **0.10 kWh** for the observed minute. The prior version booked **0.90 kWh** through 08:15. If the motor stays off and the meter reports continuously, all nine minutes still qualify. This is an estimate of avoided use at the previous load.

## Changes by finding

| Finding | Implemented behavior | Evidence |
|---|---|---|
| Premature credit | Hold the estimate until the expected limit, first restart or first gap. Store the reason and cap in the final row. A second stop requires its own alert. Save provisional state across restart. | `tests/test_ledger_timing.py` exercises breaks, overnight, shift overrun, checkpoint restore, a second episode and acknowledgement on either side of a stop. |
| Blank or repeated acknowledgement | Require a trimmed name of 1–60 characters before changing engine or demo state. An acknowledgement within 15 site minutes of the stop qualifies. Repeating it cannot duplicate the row. | API, demo and direct engine tests cover missing, blank and invalid values and the 15/16-minute boundary. Staff roles identify simulated actions. Names remain self-reported. |
| No-action run still moved loads | Explicitly disable pump moves, maintenance, leak walks, manual alignment and switch-offs in the control. Fail the run on a queued action, staff action, acknowledgement, measure, row, monetary credit or energy change. | All 160 controls had zero of each. A tariff-only row fails even with zero kWh. |
| Missing data could resemble a stop or a saving | Reject missing or nonfinite HTTP power values. A silent meter breaks the idle hit sequence. Exclude affected daily comparisons and exclude compressor-system comparisons when either compressor has a gap. A late reading can update consumption without reopening an interval. | Tests include an hour of silence, a silent trim compressor, an unrelated motor still earning credit and a malformed batch. Missing days can reduce estimated savings. |
| A truncated export could still pass a chain check | The printable report links to its exact row count and last hash. The verifier warns if no reference hash is provided. Small credits retain nine decimal places in kWh in the ledger. | Tests append a new row after a report, download its earlier snapshot, compare a different head, and reject tampering. Keep the dated report independently. A chain check alone cannot authenticate the underlying readings. |
| Sensor study conflated with operational alarm | Replay encoded packets through the actual gateway. Ignore duplicate or older capture minutes and reset hit sequences on a stopped packet. Exactly 15 kW uses explicitly labelled project screening bands. | `tests/test_audit.py`, `sims/results/sim_a.txt` and the Evidence page. The synthetic model assumes one capture per ten minutes. |

Existing signed-off exports have not been recalculated. Recreate demo runs from clean data for the submission. Preserve any old records separately. The software does not issue retroactive adjustments or authenticate operators. The recommendation to retain a dated report outside the gateway requires an actual retained copy.

## Energy and ledger results

The [savings ledger audit](CREDIT_AUDIT.md) covers four cohorts of 40 factories. Each factory has two active scenarios and a no-action control. All 480 runs used the real gateway on synthetic inputs. Arrows show the previous compressor and checklist release followed by the current release. SEC means energy per unit of output. Operator adoption and production were fixed by the simulator.

| Factory seeds | Scenario | Median SEC reduction | Compressor MAE (kWh) | Ledger absolute P90 | Over-credited | Within 10% now | Worst error now |
|---|---|---:|---:|---:|---:|---:|---:|
| 1000–1039 | Conservative | 3.23% | 24.2 → 14.0 | 3.22% → 3.36% | 9 → 4 | 40/40 | 5.68% |
| 1000–1039 | Moderate | 6.14% | 58.6 → 13.6 | 3.43% → 2.78% | 5 → 3 | 40/40 | 3.45% |
| 2000–2039 | Conservative | 3.13% | 26.7 → 13.6 | 3.74% → 3.62% | 17 → 8 | 40/40 | 9.36% |
| 2000–2039 | Moderate | 5.94% | 57.8 → 15.2 | 3.25% → 2.69% | 5 → 5 | 40/40 | 4.44% |
| 3000–3039 | Conservative | 3.22% | 25.5 → 11.2 | 3.53% → 4.05% | 11 → 7 | 40/40 | 4.78% |
| 3000–3039 | Moderate | 6.01% | 52.5 → 10.8 | 4.02% → 2.44% | 11 → 8 | 40/40 | 3.97% |
| 7000–7039 | Conservative | 3.12% | 25.0 → 20.3 | 4.19% → 4.13% | 16 → 11 | 40/40 | 6.63% |
| 7000–7039 | Moderate | 6.02% | 51.5 → 17.6 | 4.44% → 3.48% | 9 → 8 | 40/40 | 4.35% |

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

From the project directory, install `requirements.txt` and put GCC and G++ on PATH for the two host firmware checks. The verification environment used Python 3.12.14, NumPy 2.3.5, SciPy 1.18.1 and portable GCC/G++ 16.2. All 91 tests passed without skips. Nineteen new tests cover sampling uncertainty, production adjustment, overnight attribution and rest days. A mobile Chrome check at 390 × 844 exercised the report, matching CSV, ledger and evidence page.

```sh
python -m unittest discover -s tests -v
python -m sims.sim_a_bearing
python -m sims.sim_b_factories --workers 6
python -m sims.sim_b_factories --seed-start 2000 --workers 6
python -m sims.sim_b_factories --seed-start 3000 --workers 6
python -m sims.sim_b_factories --seed-start 7000 --workers 6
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

The C test checks DSP against the Python reference. The three sketches were syntax-checked against stubs. No target-board build, physical measurements, EcoStruxure test, field trial, hosted deployment, repository push or submission edit was performed. This report supersedes software figures in the original handoff and historical presentation.
