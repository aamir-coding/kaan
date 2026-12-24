# KAAN over-credit investigation

**19 December 2026 · Software verification · Synthetic data**

The archived 240 active cases went from **9 to 6 above +1%**. The sum of positive errors changed from **619.99 to 488.33 kWh**. Missing credit changed from 8866.34 to 8760.05 kWh. The worst underestimate was -6.73%, in 2038 conservative.

## Where the increase came from

The comparison covers three software versions. Historical refers to the release with six cases above +1%, previous to the release with nine, and revised to the current gateway. The three newly high cases added **55.17 kWh** of excess. The other 237 offset 20.69 kWh, leaving a net increase of 34.48 kWh. The six original cases all stayed above 1% in the previous release. Their excess fell by 7.92 kWh in aggregate.

- [1026 conservative](verification/case_1026.json) had an unusually high measured alignment reduction. The alignment error grew from +19.40 to +35.93 kWh. Compressor error moved from −44.71 to +2.23 kWh, exposing that excess. The after-shift subtotal was already low. An adjustment to after-shift duration cannot fix this case.
- [2002 conservative](verification/case_2002.json) had an alignment estimate that shifted from −2.36 to +11.77 kWh. Its shift and compressor errors were already +8.94 and +6.37 kWh. The old alignment shortfall had partially offset those errors.
- [3029 conservative](verification/case_3029.json) had +36.02 kWh after-shift error in both earlier releases. The compressor and alignment shortfalls shrank by a combined 35.00 kWh. That brought the earlier overestimate into view. The same factory's moderate case contributed another 25.97 kWh of excess below the 1% threshold.

The shift, alignment and compressor columns below show **signed component errors in the previous release**. They describe the calculation that gave rise to the nine cases. The percentages show signed whole-ledger error. The table includes any case above +1% in any version of the original cohort.

| Seed | Case | Historical | Previous | Revised | Shift kWh | Alignment kWh | Compressor kWh |
|---|---|---:|---:|---:|---:|---:|---:|
| 3023 | conservative | +2.51% | +2.38% | +2.18% | +16.2 | +12.8 | +9.8 |
| 2015 | moderate | +2.21% | +2.26% | +2.18% | +87.5 | -13.7 | +9.0 |
| 2012 | conservative | +2.82% | +2.13% | +2.13% | +19.8 | +5.5 | +5.4 |
| 2015 | conservative | +1.69% | +1.84% | +1.84% | +47.6 | -9.8 | +1.2 |
| 3023 | moderate | +1.76% | +1.74% | +1.68% | +23.5 | +9.7 | +16.8 |
| 1026 | conservative | -2.97% | +1.42% | +1.42% | -17.7 | +35.9 | +2.2 |
| 2002 | conservative | +0.63% | +1.30% | +0.89% | +8.9 | +11.8 | +6.4 |
| 1010 | moderate | +1.22% | +1.22% | +0.78% | +63.0 | -21.2 | +5.1 |
| 3029 | conservative | -0.83% | +1.18% | +0.03% | +36.0 | -14.0 | -1.5 |

[All 240 case histories](../sims/results/threshold_review.csv) · [All paired cases](../sims/results/paired.csv)

## What the gateway changed

Only the duration estimate for after-shift stops changed. The strongest contributor to high credits was often the estimated natural stop time, which cannot be observed once the operator switches off the motor. The previous estimator used completed, unassisted durations longer than the elapsed time, with both sampling and upper-outlier limits. Those limits do little when many runs in a small sample are long together.

1. Preserve the history-only estimate. Use an optional commissioning median of the **full** natural run length. The example site uses 45 minutes, the project's existing commissioning default. Treating this as a median is a new modeling assumption. No real site measurement supports that value yet.
2. Require at least eight surviving observations and a reference inside their 10th–90th percentile range. Ignore it when the elapsed time reaches the reference or at least one quarter of the history has ended. The old rule also remains in force with zero sample variation or no reference.
3. Multiply the reference by the site's observed mean-to-median ratio for total durations, then subtract elapsed time. If this estimate lies within one standard error of the history-only estimate, leave the credit alone. Otherwise move toward the nearest edge of that tolerance band by at most one standard error. The same limit applies in either direction.
4. Bound the result between zero and the observed conditional mean. With a supported reference the adjustment may restore part of the earlier outlier allowance. Round to whole minutes. The production calendar, observed restart, first meter gap and named confirmation still govern posting. The evidence includes the reference, sample median, standard error, previous cap and revised estimate. Prior signed ledger rows are unchanged.

The reference could be evaluated on 7,121 posted stops in the original 240 cases. It reduced 1,253 rounded time limits and increased 1,005. No per-seed logic, simulated counterfactuals or labels enter the estimator. The comparison verifies that other credits, simulated consumption and action counts agree across releases.

### Configuration and limits

Provide a representative commissioned median as `typical_overrun_min` in the site file. Use minutes, strictly between zero and 1,440. Omit it or set it to null to preserve the original history-only rule. Real sites should leave it unset until independent observations establish a typical duration for comparable shifts. A single site median can be misleading for mixed operating regimes. The matched examples here exercise the same plant model. Existing site files without a reference do not receive the adjustment automatically.

## Results by direction

| Metric | Original 240 | Prior checks 160 | Fresh 80 | All 480 |
|---|---:|---:|---:|---:|
| Above +1% | 9 → 6 | 6 → 6 | 4 → 3 | 19 → 15 |
| Above +2% | 3 → 3 | 2 → 2 | 0 → 0 | 5 → 5 |
| Any over-credit | 29 → 28 | 34 → 30 | 13 → 10 | 76 → 68 |
| Excess credit, kWh | 620.0 → 488.3 | 463.2 → 440.6 | 181.1 → 149.4 | 1264.2 → 1078.4 |
| Missing credit, kWh | 8866.3 → 8760.1 | 5957.9 → 5779.8 | 3067.7 → 3110.6 | 17891.9 → 17650.5 |
| Worst underestimate | -6.73% → -6.73% | -6.29% → -6.30% | -5.07% → -5.00% | -6.73% → -6.73% |
| Largest overestimate | +2.38% → +2.18% | +3.26% → +3.23% | +1.94% → +1.94% | +3.26% → +3.23% |
| Mean signed error | -1.357% → -1.360% | -1.312% → -1.271% | -1.385% → -1.419% | -1.346% → -1.340% |
| Mean signed error, kWh | -34.36 → -34.47 | -34.34 → -33.37 | -36.08 → -37.01 | -34.64 → -34.53 |
| Mean absolute error, kWh | 39.53 → 38.53 | 40.13 → 38.88 | 40.61 → 40.75 | 39.91 → 39.02 |
| Mean absolute error | 1.557% → 1.523% | 1.578% → 1.526% | 1.585% → 1.589% | 1.569% → 1.535% |
| Median absolute error | 1.31% → 1.35% | 1.39% → 1.36% | 1.33% → 1.28% | 1.33% → 1.32% |
| 90th percentile absolute error | 3.13% → 2.99% | 3.40% → 3.13% | 3.13% → 3.13% | 3.14% → 3.09% |
| Within ±10% | 240 → 240 | 160 → 160 | 80 → 80 | 480 → 480 |
| Largest individual shortfall, kWh | 142.91 → 145.22 | 167.16 → 153.06 | 121.66 → 124.67 | 167.16 → 153.06 |

Positive error is credited energy minus the paired plant's actual avoided use. Excess credit sums only positive differences. Missing credit sums only the magnitudes of negative differences. The +1% count uses unrounded errors and a strict threshold. Net signed error combines the two directions and can move differently from either total.

For the original 240, cases 2002 conservative, 3029 conservative and 1010 moderate fell to +1% or below. No new case crossed above the threshold. The count is back to six, though 1026 conservative remains above +1% and 1010 moderate has left that group. Shortfalls grew in 66 cases and shrank in 65. The other 109 were unchanged. Across all 480 active cases, shortfalls grew in 119 cases and shrank in 135. The other 226 were unchanged. The original cohort's largest individual shortfall in kWh increased from 142.91 to 145.22. Its worst percentage shortfall remained 6.73%. Its mean signed error also moved slightly lower because the reduction in excess kWh was larger than the reduction in missing kWh. The change does not guarantee an improvement for any particular site.

The original 240 cases informed development, including a comparison of candidate duration rules. The prior checks reuse 160 cases from seeds 7000–7039 and 8000–8039. The fresh 80 from seeds 9000–9039 were held apart until the implementation was fixed. Each factory seed has a conservative case, a moderate case and a no-action control. The two active cases share a plant. All 240 controls had no actions, no credits and zero simulated savings.

### Why the fresh cases need caution

On the 80 fresh cases, excess fell by 31.62 kWh, while missing credit rose by 42.97 kWh. There were 532 shorter and 375 longer duration limits. Shortfalls grew by a total of 163.80 kWh across 28 cases and shrank by 120.83 kWh across 20. The other 32 were unchanged.

- In 9032 moderate the after-shift overestimate fell from 44.56 to 20.45 kWh. Other categories already undercounted savings. Correcting part of the shift error therefore widened the whole-ledger shortfall by 24.11 kWh.
- In 9026 moderate the adjustment went too far. The shift estimate went from 11.89 kWh high to 8.42 kWh low, adding 20.31 kWh to the shortfall. A typical duration can be unrepresentative even when it lies within the observed range.

The combined results support testing this option where independent commissioning data exist. They do not establish that the option will reduce underestimation in a new factory. Keep the fresh sample separate in reporting.

The paired change in mean absolute percentage error on the fresh sample was +0.004 [-0.052, +0.062] percentage points. The change in average signed percentage error was -0.034 [-0.100, +0.031] points. Brackets show 95% percentile intervals from 10,000 paired resamples of whole factories. These intervals describe simulated variation. They do not establish accuracy in a real factory.

## Results for each scenario

| Seeds | Scenario | Median energy per unit reduction | Above +1% | Excess kWh | Missing kWh | P90 absolute error |
|---|---|---:|---:|---:|---:|---:|
| 1000–1039 | Conservative | 3.23% | 1 → 1 | 36.5 → 31.3 | 1212.4 → 1192.8 | 3.32% → 3.13% |
| 1000–1039 | Moderate | 6.14% | 1 → 0 | 101.2 → 61.0 | 1750.6 → 1676.8 | 2.80% → 2.75% |
| 2000–2039 | Conservative | 3.13% | 3 → 2 | 125.0 → 112.2 | 1203.1 → 1196.5 | 2.88% → 2.88% |
| 2000–2039 | Moderate | 5.94% | 1 → 1 | 137.4 → 125.9 | 1877.6 → 1837.6 | 2.90% → 2.41% |
| 3000–3039 | Conservative | 3.22% | 2 → 1 | 81.1 → 54.6 | 1275.7 → 1284.1 | 3.79% → 3.95% |
| 3000–3039 | Moderate | 6.01% | 1 → 1 | 138.7 → 103.3 | 1546.9 → 1572.3 | 2.56% → 2.42% |
| 7000–7039 | Conservative | 3.12% | 4 → 4 | 190.6 → 183.9 | 1261.2 → 1231.2 | 4.08% → 3.95% |
| 7000–7039 | Moderate | 6.02% | 2 → 2 | 176.3 → 173.5 | 1872.2 → 1792.8 | 3.28% → 3.16% |
| 8000–8039 | Conservative | 3.38% | 0 → 0 | 49.4 → 42.6 | 991.6 → 979.2 | 2.79% → 2.80% |
| 8000–8039 | Moderate | 6.10% | 0 → 0 | 46.8 → 40.6 | 1832.9 → 1776.6 | 2.77% → 2.26% |
| 9000–9039 | Conservative | 3.33% | 3 → 2 | 123.8 → 101.9 | 1192.2 → 1214.3 | 3.58% → 3.60% |
| 9000–9039 | Moderate | 6.17% | 1 → 1 | 57.3 → 47.5 | 1875.5 → 1896.4 | 2.83% → 2.80% |

Each row has 40 active cases. Adoption assumptions and leak reductions differ between scenarios. Production is fixed by design. The [grouped statistics](../sims/results/paired.json) also include the signed distribution and absolute error in kWh.

## Evidence and reproducibility

The frozen baseline is KAAN_Ledger_Balance.zip, SHA-256 87e41b8be125d3152bde9726229b41b25416d7b98db1eca91b38ff7412d773a5. The [historical comparison](verification/regression_history.csv) preserves the six-to-nine regression. The [frozen totals](verification/before.csv) include the five existing cohorts plus the archived code's fresh run. No real hardware measurements were used.

[Commands and verification results](SOFTWARE_VERIFICATION.md) · [Test output](verification/unittest.txt) · [Numerical checks](verification/check_results.txt) · [Mobile browser](verification/browser_final.txt)
