# KAAN alignment and shortfall investigation

**19 December 2026 · Simulated meter readings · Before and after software comparison**

The preceding release increased missing credit by **42.97 kWh** on 80 cases. The revision recovered **52.81 kWh** against that release. Excess credit on those cases changed from 149.44 to 133.63 kWh. These 80 cases informed development. The separate 80 cases from seeds 10000–10039 test transfer within the same simulated plant model.

## What failed

1. **The after-shift correction repeated a noisy estimate.** The historical version used unassisted runs. The preceding version also used the demo's assumed 45-minute median. Several motors share the same pool of observations. A small difference between the observed and assumed medians therefore affected many credits. The 80 cases had 532 shorter caps and 375 longer caps. Larger shortfalls in 28 cases added 163.80 kWh, while improvements in 20 saved 120.83 kWh. In a separate commissioning sample, the observed median was 50 minutes. We left the original assumption in place for this comparison.
2. **Baseline error persisted after alignment.** The gateway repeatedly used the same pre-repair mean. The blower in 1026 conservative drew 16.321 kW before the work. Its observed average drop was 0.745 kW. A high baseline and low post-repair draw can make the entire difference look like a repair. The one-standard-error allowance alone left 35.93 kWh of excess alignment credit. That fell to 19.78 kWh.
3. **A named action did not prove a sustained change.** Daily positive differences could be booked immediately. Negative differences could delay later credits but could not undo earlier postings. On noisy readings with an ineffective work order, the archived logic posted credit in 54/80 cases. Ordinary no-action controls cannot reveal this failure.
4. **Component errors sometimes cancelled.** In case 9032 moderate the previous duration adjustment moved a +44.56 kWh shift error to +20.45 kWh. That correction exposed under-credit elsewhere and enlarged the whole-ledger shortfall by 24.11 kWh. In 9026 moderate it went too far, moving +11.89 kWh to −8.42 kWh. Together those cases added 44.42 kWh of shortfall before offsets elsewhere.

## What changed

- Small duration adjustments now grow gradually. For a discrepancy beyond the one-standard-error tolerance, the old bounded step is multiplied by its fraction of one standard error. A half-size step becomes a quarter-size step. Zero and full steps are unchanged. The existing historical mean cap, calendar limit, restart and gap checks still apply.
- New alignment work orders require at least five eligible prior days. Each day needs at least two hours of loaded operation and a complete meter stream. Hold daily estimates until there are at least five eligible post-repair days, the median falls, and the difference in means exceeds four combined standard errors. This is an engineering screen under repeated observations. It does not imply a particular confidence level. If the test still fails on day 20 of eligible readings, release no credit. A new action requires new evidence.
- On confirmation, append the qualifying daily rows once with their original intervals, prices and confirmation day. Provisional entries survive restart. The dashboard and report show the waiting or expired state. Earlier signed records and already active legacy measures keep their prior accounting.
- The optional per-motor `alignment_reference` includes the mean fractional reduction, standard deviation **between repairs**, number of repairs and source. The working example uses rounded values 0.033942 and 0.004327 from 40 separate synthetic blower histories. The calculation uses measured before/after readings, with no access to the evaluation factories' counterfactuals, future data or random seeds.
- At each eligible day use the local variance of the difference in means divided by the sum of that variance and the reference variance in kW to weight the discrepancy. An upward correction requires a local drop within two reference standard deviations of the expected drop. A downward correction must be within three combined standard deviations. Ignore insufficient or incompatible comparisons. Limit a downward change to one local standard error and an upward change to the baseline allowance. Apply only the change in the cumulative adjustment. The day's credit cannot exceed the raw observed drop times eligible equivalent hours.
- Use no reference on a real installation without a documented comparable motor, duty and repair history. The B1 values in the example configuration are synthetic and must be removed or replaced for field use. Without a reference, the sustained-drop check still applies. The duration change still applies where the optional overrun median is present.

## Reconstructing the 80 cases

| Version | Missing kWh | Excess kWh | Positive cases | Above +1% |
|---|---:|---:|---:|---:|
| Before the 42.97 kWh regression | 3,067.66 | 181.06 | 13 | 4 |
| Preceding release | 3,110.62 | 149.44 | 10 | 3 |
| Duration change alone | 3,091.78 | 154.14 | 10 | 3 |
| Alignment change alone | 3,076.66 | 128.94 | 9 | 3 |
| Both changes | 3,057.82 | 133.63 | 9 | 3 |

The isolated rows recombine recorded subtotals on identical meter streams. The independent checker compares plant consumption, operator actions and compressor credits. On these 80 cases the duration change alone added 4.70 kWh of excess. The alignment change was necessary for the combined improvement. Gross errors are recalculated for each row, so changes in the two directions need not add linearly.

| Factory | Scenario | Old alignment error | New alignment error | Old shift error | New shift error | Old ledger error | New ledger error |
|---|---|---:|---:|---:|---:|---:|---:|
| [1026](verification/case_1026.json) | conservative | +35.93 kWh | +19.78 kWh | -17.67 kWh | -17.67 kWh | +1.42% | +0.30% |
| [2002](verification/case_2002.json) | conservative | +11.77 kWh | +3.97 kWh | +0.45 kWh | +0.45 kWh | +0.89% | +0.52% |
| [3029](verification/case_3029.json) | conservative | -14.01 kWh | -14.61 kWh | +15.93 kWh | +15.93 kWh | +0.03% | -0.01% |
| [9032](verification/case_9032.json) | moderate | -42.37 kWh | -36.66 kWh | +20.45 kWh | +20.45 kWh | -0.92% | -0.75% |
| [9026](verification/case_9026.json) | moderate | -3.32 kWh | -7.95 kWh | -8.42 kWh | -1.75 kWh | -0.62% | -0.57% |
| [9034](verification/case_9034.json) | moderate | -10.25 kWh | -12.31 kWh | -7.50 kWh | -7.50 kWh | -0.31% | -0.36% |

## Results by evaluation group

Each factory has a conservative and a moderate case. The original 240 active cases and the next 160 checks preceded the 80 cases under investigation. The first three columns together comprise all 480 previously observed cases. The last 80 are the new holdout. The 280 separate no-action controls are excluded from error percentages.

| Metric | Original 240 | Earlier 160 | Regression 80 | New 80 | All 560 |
|---|---:|---:|---:|---:|---:|
| Positive cases | 28 → 24 | 30 → 28 | 10 → 9 | 13 → 13 | 81 → 74 |
| Above +1% | 6 → 5 | 6 → 6 | 3 → 3 | 0 → 0 | 15 → 14 |
| Above +2% | 3 → 1 | 2 → 2 | 0 → 0 | 0 → 0 | 5 → 3 |
| Excess kWh | 488.33 → 375.33 | 440.61 → 351.50 | 149.44 → 133.63 | 114.96 → 101.96 | 1,193.35 → 962.42 |
| Missing kWh | 8,760.05 → 8,684.32 | 5,779.80 → 5,813.78 | 3,110.62 → 3,057.82 | 2,762.09 → 2,754.23 | 20,412.56 → 20,310.14 |
| Alignment MAE, kWh | 19.23 → 17.60 | 17.62 → 16.67 | 20.23 → 19.18 | 19.10 → 17.97 | 18.89 → 17.61 |
| Alignment excess, kWh | 305.17 → 86.81 | 177.28 → 49.71 | 36.10 → 0.94 | 50.87 → 7.44 | 569.42 → 144.90 |
| Alignment shortfall, kWh | 4,309.50 → 4,136.96 | 2,642.38 → 2,617.99 | 1,582.31 → 1,533.68 | 1,477.21 → 1,430.48 | 10,011.40 → 9,719.11 |
| After-shift MAE, kWh | 24.19 → 24.29 | 26.94 → 27.25 | 27.24 → 27.11 | 22.43 → 22.64 | 25.16 → 25.30 |
| Ledger MAE, kWh | 38.53 → 37.75 | 38.88 → 38.53 | 40.75 → 39.89 | 35.96 → 35.70 | 38.58 → 37.99 |
| Worst negative error, % | -6.73 → -6.54 | -6.30 → -6.27 | -5.00 → -4.87 | -7.00 → -6.54 | -7.00 → -6.54 |
| Worst positive error, % | 2.18 → 2.20 | 3.23 → 3.34 | 1.94 → 1.77 | 0.79 → 0.71 | 3.23 → 3.34 |
| Mean signed error, % | -1.360 → -1.369 | -1.271 → -1.302 | -1.419 → -1.395 | -1.404 → -1.405 | -1.349 → -1.359 |
| P90 absolute error, % | 2.99 → 2.88 | 3.13 → 2.91 | 3.13 → 2.93 | 3.20 → 3.06 | 3.13 → 3.02 |
| Within ±10% | 240 → 240 | 160 → 160 | 80 → 80 | 80 → 80 | 560 → 560 |

Errors are ledger credit minus simulated savings. Positive cases use any positive difference. The +1% and +2% thresholds use unrounded relative errors. Excess sums positive differences. Missing credit sums the magnitudes of negative differences. MAE means mean absolute error. The P90 and maximum errors refer to whole-ledger percentage errors.

Across the previously observed 480, excess changed by -217.93 kWh and missing credit changed by -94.56 kWh. Individual groups differed. For example, in seeds 1000–1039 missing credit rose by 75.42 kWh while excess fell by 21.45 kWh. In 7000–7039 missing credit rose by 34.34 kWh and excess fell by 57.66 kWh. Of all 560 cases, 6 newly over-credited, 13 ceased over-crediting, 226 had larger shortfalls and 264 had smaller shortfalls. There is no per-site guarantee.

For the new 80, the change in mean absolute percentage error was -0.018 percentage points. The 95% paired bootstrap interval was [-0.069, +0.036] points, resampling whole factories 10,000 times to keep the two scenarios together. This describes synthetic variation within one model family.

### Where the revision still over-credits

The maximum whole-ledger overestimate increased from **3.23% to 3.34%** in [7015 moderate](verification/case_7015.json). Its after-shift error grew from +93.89 to +94.46 kWh, spread across 54 credited stops with 20 initial natural durations. Its alignment shortfall shrank from 23.47 to 21.21 kWh. That removed some cancellation against the shift overestimate. Compressor error stayed at +15.23 kWh. The combined change improves aggregate totals and does not enforce a per-factory ceiling.

Across all 560 cases, applying the alignment change alone would have produced 930.79 kWh excess and 20,277.02 kWh missing. Damping the duration adjustment as well improved the targeted 80-case shortfall by a further 18.84 kWh but increased full-study excess by 31.63 kWh and missing credit by 33.12 kWh relative to alignment alone. The duration rule needs independent site validation. Mean signed percentage error also moved slightly lower across the full study.

In [2024](verification/overlap.json), two orders share the B1 meter. The same-day cap reallocated 2.63 kWh in the conservative case and 2.58 kWh in the moderate case from alignment to the other repair. Their combined credit did not change. The paired data include this transfer separately. Alignment columns use the alignment label alone. The isolated alignment comparison includes both labels to avoid counting the transfer as a savings change.

## Sensitivity to the size of the repair

A separate study used 80 synthetic meter histories per effect size, 18 days before and 18 after, with day-to-day variation and a named maintenance action. It excluded switch-offs. Each row compares archived daily accounting to the revised logic with its reference. This is a stress test, separate from the main simulation.

| Actual power reduction | Over-credited cases | Mean excess, kWh | Mean missing, kWh | Mean absolute error, kWh |
|---|---:|---:|---:|---:|
| 0% | 54 → 0 | 3.42 → 0.00 | 0.00 → 0.00 | 3.42 → 0.00 |
| 1.5% | 13 → 13 | 0.99 → 0.99 | 11.98 → 21.60 | 12.98 → 22.59 |
| 3.5% | 13 → 3 | 0.99 → 0.25 | 12.17 → 12.62 | 13.17 → 12.87 |
| 5.5% | 13 → 13 | 0.99 → 0.99 | 12.17 → 14.87 | 13.17 → 15.87 |

The stricter confirmation rule missed some genuine small changes within the 18-day window. The optional reference also pulled some larger changes downward. The same simulated blower model generated both the calibration and factory data. Differences in equipment, duty, production mix or repair scope may invalidate the reference. The simulated alignment truth allocates the repair before idle stops, while the gateway uses actual equivalent run hours. The gateway cannot directly measure avoided running on a stopped motor. Both effects can leave residual underestimation.

## Reproducibility

The baseline is KAAN_Excess_Credit_Review.zip, SHA-256 `a9a298f54a98dfd8161c7a5993dfa94848bc5e1433935c830cda0426ed672def`. The frozen table includes that release's six saved cohorts and a rerun of its unchanged code on 10000–10039. The trial with seeds 9000–9039 is now a development set. The 10000–10039 revised runs were held out until the estimator was fixed.

- [Matched cases](../sims/results/paired.csv) and [grouped metrics including isolated effects](../sims/results/paired.json)
- [Three-version comparison](../sims/results/threshold_review.csv) and [archived totals](verification/before.csv)
- [Synthetic commissioning observations](../sims/results/commissioning.json) and [repair sensitivity](../sims/results/alignment_sensitivity.json)
- [Reproduction commands](SOFTWARE_VERIFICATION.md), [unit test log](verification/unittest.txt) and [numerical checks](verification/check_results.txt)
