# KAAN after-shift durations and small alignment repairs

**19 December 2026 · Matched software comparison on simulated inputs**

The previous gateway assigned too many remaining minutes to some after-shift stops. In addition, the evidence requirement for a genuine but small alignment improvement could keep the entire saving off the ledger. These errors came from different decisions. We tested them separately.

## 1. The two factories

| Seed | Scenario | Earlier shift error | Revised shift error | Earlier ledger error | Revised ledger error |
|---|---|---:|---:|---:|---:|
| 7015 | moderate | +94.46 kWh | +63.67 kWh | +3.34% | +2.17% |
| 7015 | conservative | +24.66 kWh | +23.14 kWh | +0.65% | +0.54% |
| 2015 | moderate | +87.52 kWh | +40.21 kWh | +2.20% | +0.91% |
| 2015 | conservative | +47.60 kWh | +26.06 kWh | +1.74% | +0.73% |

The long runs pulled up the mean. They also affected the mean-to-median ratio used to convert a commissioned median into an expected duration. A larger spread widened the tolerance for ignoring departures. Pooling the same durations across motors repeated the effect. The 7015 baseline included three runs over 200 minutes among 20 observations. In 2015 the longest run lasted 326 minutes.

| Moderate case | Baseline runs | Baseline mean / median, min | Matched stops | Old mean remaining, min | Revised, min | Unassisted, min |
|---|---:|---:|---:|---:|---:|---:|
| [7015](verification/case_7015.json) | 20 | 80.1 / 59.0 | 50 | 55.52 | 49.46 | 40.22 |
| [2015](verification/case_2015.json) | 30 | 88.3 / 64.5 | 31 | 62.65 | 48.77 | 36.32 |

The [stop-level comparison](../sims/results/duration_stops.csv) reconstructs the plant's uninterrupted signal after each observed switch-off. It holds the alignment state fixed and checks the energy difference against both archived and revised shift errors. No unassisted future duration is available to the gateway. The original trace included a settling day. The revised trace applies the same 28-day window as the ledger, which was already reporting the correct interval. This leaves 50 eligible stops in 7015 instead of 54.

### Duration rule

The earlier commissioning median and local history rule still set the initial estimate. The demo keeps its assumed 45-minute median. Where the reference is supported, check whether the 90th percentile of the surviving full run lengths exceeds twice their median. For those long-tailed samples only, use an optional independent histogram of comparable unassisted durations. Exclude reference runs that would already have ended. With at least 30 survivors, cap the existing estimate at the independent average of the remaining minutes. The ceiling can only shorten or preserve the previous estimate. A restart, a gap or the next production interval can shorten the credit further.

The demo uses 3,205 natural stops across 40 independent simulated commissioning factories, seeds 12000–12039. These readings were already saved by the preceding study. Their median was 50 minutes. The histogram is a new input to the gateway. Its provenance and survivor count are recorded in affected rows. The fallback for sites without this profile is the prior duration rule. The 90th percentile, twice-median and minimum-sample checks are engineering choices. Unusually long real runs may be valid and a different reference population could understate them.

## 2. Small but genuine repairs

The previous rule looked for a lower median and a drop above four combined standard errors on at least five eligible days per side. In the original 1.5% stress cases it paid 59 of 80 genuine reductions by day 18. A noisy baseline can prevent confirmation even when both post-repair weeks show a reduction. Applying a less demanding test every day would add repeated opportunities for false credit.

The revision preserves that rule and adds a **single check on the 14th eligible day**, with at least 14 eligible pre-repair days. It requires a pooled reduction above three combined standard errors, lower medians and two separate seven-day comparisons each above 1.5 combined standard errors. Each block uses different pre-repair days. These tests are screens, not calibrated confidence probabilities. A day with a meter gap or less than two hours of loaded operation cannot count.

If only the secondary test passes, cap each eligible interval's original estimate at the observed average reduction less two combined standard errors. This cap remains in place unless stronger evidence arrives. If the original test passes by eligible day 20, append only the withheld difference at the original tariff. Otherwise the withheld balance expires. Old ledger rows stay intact. The dashboard and printable report show limited credit separately. Tests cover the check across restart, expiration and the sum credited per interval.

| Repair group | True drop | Credited cases out of 80 | Over-credited | Mean missing kWh | Mean excess kWh |
|---|---:|---:|---:|---:|---:|
| Original | 0% | 0 → 0 | 0 → 0 | 0.00 → 0.00 | 0.000 → 0.000 |
| Original | 1.5% | 59 → 70 | 13 → 13 | 21.60 → 19.49 | 0.994 → 0.994 |
| Original | 3.5% | 80 → 80 | 3 → 3 | 12.62 → 12.62 | 0.247 → 0.247 |
| Original | 5.5% | 80 → 80 | 13 → 13 | 14.87 → 14.87 | 0.994 → 0.994 |
| New | 0% | 1 → 1 | 1 → 1 | 0.00 → 0.00 | 0.246 → 0.246 |
| New | 1.5% | 64 → 69 | 15 → 15 | 18.00 → 17.03 | 1.108 → 1.108 |
| New | 3.5% | 80 → 80 | 5 → 5 | 11.75 → 11.75 | 0.272 → 0.272 |
| New | 5.5% | 80 → 80 | 14 → 14 | 12.64 → 12.64 | 1.082 → 1.082 |

Two extra effect sizes were run on the same 160 independent histories. At 0.5% the total missing credit changed from 3,104.97 to 3,082.28 kWh, with the same six excess cases and 60.08 kWh of excess. At 1% the total missing credit changed from 4,831.09 to 4,558.85 kWh, with the same 24 excess cases and 159.36 kWh of excess. The [additional results](../sims/results/alignment_small.json) show that very small changes remain hard to identify reliably.

These are synthetic 18-day before and 18-day after histories with a named work order, 1% daily load variation and no idle-stop actions. The same random histories are reused across six effect sizes, so each group has 80 distinct seeds and 480 scenarios. The comparison disables only the new day-14 review to reproduce the preceding release. The original four effect sizes also reconcile to the previous release’s saved stress data. The new group uses separate seeds 14000–14079. These synthetic results cannot establish field false-credit rates. The small-repair results are separate from the factory runs, which model a larger repair.

## 3. Factory validation

Arrows compare the archived release with the revised gateway. A positive error means credit exceeded simulated avoided use. Excess is the sum of positive errors. Missing credit is the sum of the magnitudes of negative errors. Neither measure cancels the other. Thresholds are strict and use unrounded errors. The 320 no-action controls are excluded from percentages.

| Metric | Prior 560 active cases | New 80 active cases | All 640 active cases |
|---|---:|---:|---:|
| Over-credited cases | 74 → 70 | 7 → 7 | 81 → 77 |
| Above +1% | 14 → 12 | 1 → 1 | 15 → 13 |
| Above +2% | 3 → 2 | 1 → 0 | 4 → 2 |
| Excess kWh | 962.42 → 827.40 | 82.72 → 77.05 | 1,045.14 → 904.45 |
| Missing kWh | 20,310.14 → 20,452.12 | 3,009.63 → 3,022.16 | 23,319.77 → 23,474.28 |
| After-shift excess kWh | 1,901.19 → 1,709.70 | 221.08 → 208.21 | 2,122.27 → 1,917.91 |
| After-shift shortfall kWh | 12,268.24 → 12,353.75 | 1,671.41 → 1,676.75 | 13,939.65 → 14,030.50 |
| After-shift mean absolute error, kWh | 25.30 → 25.11 | 23.66 → 23.56 | 25.10 → 24.92 |
| Ledger mean absolute error, kWh | 37.99 → 38.00 | 38.65 → 38.74 | 38.07 → 38.09 |
| Largest overestimate, % | 3.34 → 2.17 | 2.05 → 1.89 | 3.34 → 2.17 |
| Largest underestimate, % | -6.54 → -6.54 | -5.54 → -5.54 | -6.54 → -6.54 |
| Mean signed error, % | -1.359 → -1.377 | -1.402 → -1.411 | -1.364 → -1.382 |
| P90 absolute error, % | 3.02 → 2.97 | 3.07 → 3.07 | 3.05 → 3.02 |
| Within ±10% | 560 → 560 | 80 → 80 | 640 → 640 |

Each factory runs a conservative and moderate response scenario and a no-action control. The same plant model is used throughout. The previous 560 cases include the flagged cases. Seeds 11000–11039 were held out until the rule was fixed. On those 40 additional factories the change in mean absolute percentage error was +0.002 percentage points. The 95% paired bootstrap interval was [-0.005, +0.011] points based on 10,000 resamples of whole factories. Independent simulated draws cannot establish field accuracy.

Across all 640 active cases, gross excess fell by 140.69 kWh. The change in missing credit was **+154.51 kWh**. The new ceiling only lowers estimates, so some existing shortfalls can grow. Shortfalls grew in 61 cases and were unchanged in the other 579. Mean absolute error for the whole ledger rose from 38.07 to 38.09 kWh, even as after-shift mean absolute error fell from 25.10 to 24.92 kWh. Some overestimated durations had partially offset shortfalls in other categories. The replay checked each case for any increase in excess, including cases that were already high. The separate small-repair study does not offset these factory totals.

| Recombined factory credits | Excess kWh | Missing kWh |
|---|---:|---:|
| Earlier gateway | 1,045.14 | 23,319.77 |
| Duration ceiling alone | 904.45 | 23,474.28 |
| Small-repair review alone | 1,045.14 | 23,319.77 |
| Both changes | 904.45 | 23,474.28 |

The isolated figures use recorded cause totals from matched runs with identical energy, production and action counts. The study checks compressor and other credits separately. Comparisons are made on unrounded data.

## 4. Residual risks and field setup

- A separate ineffective work order still earned **19.71 kWh** in both releases. For seed 14070 the first five noisy days averaged 15.826 kW against 16.067 kW before work. The apparent change exceeded four combined standard errors (0.056 kW each), so the original strong test released credit on day five. The new day-14 review had no role. The [archived replay](verification/archived_repair_holdout.json) confirms the same result. The original 80 ineffective controls stayed clean. One should not claim zero false credit across the two studies.
- A reference cannot reveal what any particular stopped motor would have done. The remaining gap on the two flagged factories is sizeable. The rule deliberately never raises the duration estimate to recover missed savings. Some genuine small repairs also remain unconfirmed.
- For field use omit the synthetic B1 alignment reference and the optional site `overrun_profile` and `typical_overrun_min` until comparable readings exist. The profile requires a source and a histogram of complete, unassisted run lengths keyed by positive whole minutes. Avoid mixing dissimilar duties or patterns. Confirm time coverage, interventions and restarts before interpreting credited savings. The demo's additional histogram does not establish performance on an unconfigured site.

## Verification and records

The starting package was KAAN_Alignment_Review.zip, SHA-256 `713de614a4c7c5ddeaae41c1f292a8e6c79c23045a5e8b1a0d0503bb6fa4e541`. The comparison uses that release's seven archived groups plus its direct rerun on the new factory seeds. The four original effect sizes on the new repair histories also used a direct rerun of the archived estimator.

- [Matched rows](../sims/results/paired.csv), [summary and paired intervals](../sims/results/paired.json), [three-release history](../sims/results/threshold_review.csv)
- [Original repair stress study](../sims/results/alignment_sensitivity.json) and [new holdout](../sims/results/alignment_holdout.json)
- [Independent commissioning data](../sims/results/commissioning.json), [old 7015 evidence](verification/before_7015.json) and [old 2015 evidence](verification/before_2015.json)
- [Rerun commands](SOFTWARE_VERIFICATION.md), [unit tests](verification/unittest.txt), [result checks](verification/check_results.txt), [browser results](verification/browser_final.txt)
