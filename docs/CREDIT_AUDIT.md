# KAAN ledger error investigation

**19 December 2026 · Synthetic data · 28 days of evaluation after 14 baseline days**

On the same 240 active scenarios, over-crediting changed from **35 to 29 cases**. The worst underestimate changed from **-9.36% to -6.73%**. Factory 2038 at 40% adoption was the worst underestimate in both versions. The estimate still depends on how long a motor would have continued running without a stop.

**Decision for the prototype.** Treat the result as an improvement in average accuracy and worst shortfall, with mixed results for excess credit. The average signed error moved closer to zero, but the interval for its change includes zero on these 240 runs. The number of errors above +1% rose and the total excess increased. Keep the estimates subject to review before any performance payment. Do not describe the estimator as bias-free.

## The original 35 cases

15 crossed to zero or below, 20 stayed positive and 9 other cases became positive. The [case register](../sims/results/original_over.csv) preserves every original case. The [full comparison](../sims/results/paired.csv) includes all new positive cases and shortfalls.

| Contribution | Largest contributor in the 35 | Mean signed kWh in those cases | Mean signed kWh in original 240 | Mean absolute kWh in original 240 |
|---|---:|---:|---:|---:|
| After-shift | 19 | 11.80 → 11.80 | -17.69 → -17.72 | 25.36 → 25.40 |
| Compressors | 10 | 8.29 → 6.22 | -3.26 → -0.07 | 13.06 → 8.70 |
| Alignment | 6 | -3.45 → -9.36 | -16.15 → -16.68 | 19.58 → 19.23 |
| Break | 0 | 0.02 → 0.02 | 0.01 → 0.01 | 0.07 → 0.07 |

Among the original 35, the remaining positive differences total 486.7 kWh. Newly positive scenarios contribute 133.3 kWh. Across the original 240, excess credit changed from 585.5 to 620.0 kWh, and the number above 1% changed from 6 to 9. In contrast, the aggregate across all 400 cases improved from 1,219.5 to 1,083.2 kWh of excess credit. The reduction came from the other two cohorts. Cases with contributions of opposite signs can change direction after just one component improves.

The largest contributor is the largest positive difference in kWh in each original case. Several components can be high simultaneously. The diagnostic replay attributes the blower alignment change first, then values idle stops at the repaired load. Other maintenance and utilities remain in the residual. The simulator calculates these differences after the gateway has settled the ledger. No simulated truth, case ID or factory seed enters gateway estimation.

### What changed

1. **After-shift duration.** A few very long natural runs raised estimates for many later interventions. In [factory 2015](verification/case_2015.json), one 326-minute baseline run was part of a 30-run sample. The prior after-shift excess in the moderate scenario was 87.5 kWh. The revised after-shift excess is still 87.5 kWh. When at least eight completed runs exceed the elapsed duration, the gateway caps their remaining durations at the upper quartile plus 1.5 times the interquartile range. The gateway compares the capped mean with the raw mean less one standard error. The lower limit applies. A single unusually long observation can raise the raw standard error as well as the mean, so applying both deductions in sequence would count some of the same uncertainty twice. Actual run data are retained. Compared with the archived rule, the extra limit changed the after-shift subtotal in 3 of the original 240. The extra limit did not remove the error in 2015. It cannot recover the unobserved duration after an operator stops a motor. Legitimately long runs can still be underestimated.
2. **Compressor comparison.** The old slope combined days with measured lead capacity and days normalized by the nameplate. The gateway now fits the pre-repair relationship on measured days when at least seven are available. With sufficient post-repair evidence, it fits each period independently and compares at an output inside both observed ranges. The original minimum-change and confirmation gates remain. Days without an eligible paired fit use the pre-period adjustment where available or the unadjusted comparison. In [factory 2017](verification/case_2017.json), compressor error moved from +60.5 to +28.0 kWh.
3. **Maintenance.** Reapplying a rolling post-repair mean gave the earliest readings disproportionate weight. Each eligible day's measured loaded power now enters once, using equivalent operating hours. Longstanding repairs use up to 20 eligible days within the preceding 20 calendar days. Newly detected excess draw still uses up to three days. An adverse day's shortfall offsets subsequent credit for the same measure. The allowance remains one baseline standard error. Existing rows stay intact, so later reversals cannot remove previously posted credits. In [factory 3023](verification/case_3023.json), the conservative alignment overestimate changed from +26.9 to +12.8 kWh.

### Why the 9.36% underestimate occurred

[Factory 2038 meter trace](verification/case_2038.json) shows 12 eligible baseline days, four without enough trim minutes to measure full-load draw. The previous model could not establish a stable output relationship. Demand increased after repair. The old model interpreted part of the higher air demand as a smaller repair. The revised model uses eight measured baseline days and finds 7 post-repair rows with support in both output ranges.

| 2038 conservative | Previous error (kWh) | Revised error (kWh) |
|---|---:|---:|
| Compressors | -99.77 | -45.29 |
| After-shift | -52.17 | -52.17 |
| Alignment | -24.34 | -29.21 |
| Entire ledger | -176.61 | -127.00 |

Most of the improvement here came from the compressors. The after-shift shortfall remained 52.17 kWh. Alignment remained an underestimate. The worst revised underestimate in the original 240 was 2038 conservative at -6.73%. The largest revised over-credit was 3023 conservative at +2.38%.

## Why the two limits are compared

The [first trial](verification/first_trial.json) capped durations before subtracting a full standard error of the capped sample. The original 240 cases then had 27 positive errors, but the mean net shortfall rose from 36.97 to 37.43 kWh per scenario and after-shift absolute error rose from 25.36 to 27.28 kWh. The final rule uses the lower of two calculations on the same readings. It avoids accumulating the two allowances. The commissioning default, meter-gap behavior and acknowledgement requirements did not change.

## Check for new bias

Arrows compare the archived release with the current one. Signed error is credited energy minus simulated saving, divided by that saving for percentage metrics. Every strictly positive error counts. Shortfall is the magnitude of negative errors summed separately. No cancellation occurs in either total.

| Metric | Original 240 | Prior check 80 | Fresh 80 | All 400 |
|---|---:|---:|---:|---:|
| Cases above truth | 35 → 29 | 19 → 20 | 14 → 14 | 68 → 63 |
| More than 1% high | 6 → 9 | 9 → 6 | 0 → 0 | 15 → 15 |
| More than 2% high | 3 → 3 | 4 → 2 | 0 → 0 | 7 → 5 |
| Total over-credit, kWh | 585.5 → 620.0 | 522.1 → 366.9 | 111.8 → 96.3 | 1219.5 → 1083.2 |
| Total shortfall, kWh | 9457.8 → 8866.3 | 3411.7 → 3133.4 | 3382.7 → 2824.5 | 16252.2 → 14824.3 |
| Largest positive error | 2.82% → 2.38% | 3.84% → 3.26% | 0.98% → 0.79% | 3.84% → 3.26% |
| Largest underestimate | -9.36% → -6.73% | -6.63% → -6.29% | -5.48% → -4.87% | -9.36% → -6.73% |
| Mean signed error | -1.471% → -1.357% | -1.417% → -1.338% | -1.559% → -1.286% | -1.478% → -1.339% |
| Mean signed error, kWh | -36.97 → -34.36 | -36.12 → -34.58 | -40.89 → -34.10 | -37.58 → -34.35 |
| Median signed error | -1.37% → -1.26% | -1.42% → -1.37% | -1.52% → -1.27% | -1.40% → -1.27% |
| Mean absolute error, kWh | 41.85 → 39.53 | 49.17 → 43.75 | 43.68 → 36.51 | 43.68 → 39.77 |
| Mean absolute error | 1.67% → 1.56% | 2.01% → 1.77% | 1.69% → 1.38% | 1.74% → 1.57% |
| Median absolute error | 1.45% → 1.31% | 1.65% → 1.68% | 1.52% → 1.27% | 1.48% → 1.33% |
| 90th percentile absolute error | 3.34% → 3.13% | 3.92% → 3.52% | 3.90% → 2.77% | 3.68% → 3.16% |
| Within ±10% | 240 → 240 | 80 → 80 | 80 → 80 | 400 → 400 |

101 of the original 240 cases had a larger absolute error after revision. The overall ledger retains a downward bias. On the fresh 80 cases, the count of positive errors stayed at 14. The signed error moved from −1.56% to −1.29% on average. The fresh cases used the same plant model and do not demonstrate field performance. The component table shows whether a gain in one estimate masks deterioration in another. A change in the count of positive errors alone is insufficient to establish a more accurate ledger.

### Sampling uncertainty

Each entry is the change in percentage points followed by a 95% paired bootstrap interval. A negative signed shift means more under-crediting. A negative absolute error shift means better accuracy. Each resample keeps both scenarios from the same factory together. The comparison uses 10,000 resamples with a reproducible seed. An interval spanning zero does not establish equivalence or eliminate the possibility of further bias.

| Cases | Mean signed error | Mean absolute error | Over-credit frequency |
|---|---:|---:|---:|
| Original 240 | +0.114 [-0.006, +0.233] | -0.110 [-0.202, -0.015] | -2.500 [-7.500, +2.500] |
| Prior check 80 | +0.080 [-0.130, +0.287] | -0.237 [-0.420, -0.048] | +1.250 [-6.250, +7.500] |
| Fresh 80 | +0.273 [+0.076, +0.487] | -0.304 [-0.503, -0.124] | +0.000 [-8.750, +8.750] |
| All 400 | +0.139 [+0.045, +0.233] | -0.174 [-0.255, -0.097] | -1.250 [-5.000, +2.500] |

## Five cohorts

| Seeds | Case | Median SEC reduction | Compressor MAE (kWh) | Ledger absolute P90 | Cases above truth | Within 10% now | Worst error now |
|---|---|---:|---:|---:|---:|---:|---:|
| 1000–1039 | Conservative | 3.23% | 14.0 → 7.7 | 3.36% → 3.32% | 4 → 3 | 40/40 | 4.05% |
| 1000–1039 | Moderate | 6.14% | 13.6 → 8.7 | 2.78% → 2.80% | 3 → 4 | 40/40 | 3.40% |
| 2000–2039 | Conservative | 3.13% | 13.6 → 7.5 | 3.62% → 2.88% | 8 → 5 | 40/40 | 6.73% |
| 2000–2039 | Moderate | 5.94% | 15.2 → 9.2 | 2.69% → 2.90% | 5 → 4 | 40/40 | 3.88% |
| 3000–3039 | Conservative | 3.22% | 11.2 → 9.0 | 4.05% → 3.79% | 7 → 5 | 40/40 | 5.34% |
| 3000–3039 | Moderate | 6.01% | 10.8 → 10.0 | 2.44% → 2.56% | 8 → 8 | 40/40 | 3.86% |
| 7000–7039 | Conservative | 3.12% | 20.3 → 14.5 | 4.13% → 4.08% | 11 → 12 | 40/40 | 6.29% |
| 7000–7039 | Moderate | 6.02% | 17.6 → 12.9 | 3.48% → 3.28% | 8 → 8 | 40/40 | 3.97% |
| 8000–8039 | Conservative | 3.38% | 12.8 → 7.0 | 3.90% → 2.79% | 9 → 8 | 40/40 | 4.31% |
| 8000–8039 | Moderate | 6.10% | 12.2 → 8.5 | 3.13% → 2.77% | 5 → 6 | 40/40 | 4.87% |

The first three cohorts reproduce the question's 240 active cases. Seeds 7000–7039 were previously evaluated. Seeds 8000–8039 were reserved for this revision. Each seed is one simulated factory with two adoption and repair scenarios and one strict no-action control. All 200 controls had zero actions, credits and energy savings. Both releases used the same plant assumptions and random draws. SEC is energy per unit of output. Production is unchanged by design.

P90 increased in 3 of ten subgroups (1000 moderate, 2000 moderate, 3000 moderate). The two compressor no-change passes covered the same 2,880 eligible days at 120 sites, once with production counts and once without. Both credited zero. These runs cannot establish field accuracy.

## The 35 original positive cases, largest first

| Seed | Case | Before | Revised | Largest original positive contribution |
|---|---|---:|---:|---|
| 2012 | conservative | +2.82% | +2.13% | After-shift, +19.8 kWh |
| 3023 | conservative | +2.51% | +2.38% | Alignment, +26.9 kWh |
| 2015 | moderate | +2.21% | +2.26% | After-shift, +87.5 kWh |
| 3023 | moderate | +1.76% | +1.74% | After-shift, +23.5 kWh |
| 2015 | conservative | +1.69% | +1.84% | After-shift, +47.6 kWh |
| 1010 | moderate | +1.22% | +1.22% | After-shift, +63.0 kWh |
| 1019 | moderate | +0.96% | +0.47% | After-shift, +23.1 kWh |
| 2028 | conservative | +0.89% | -0.76% | Compressors, +26.7 kWh |
| 2034 | moderate | +0.75% | +0.97% | After-shift, +31.4 kWh |
| 1019 | conservative | +0.71% | -0.29% | Alignment, +7.9 kWh |
| 2017 | conservative | +0.69% | -2.04% | Compressors, +60.5 kWh |
| 2002 | conservative | +0.63% | +1.30% | After-shift, +8.9 kWh |
| 1038 | conservative | +0.59% | -0.10% | Alignment, +15.4 kWh |
| 3006 | conservative | +0.52% | -1.04% | Compressors, +23.4 kWh |
| 3013 | moderate | +0.46% | +0.07% | Compressors, +30.3 kWh |
| 3006 | moderate | +0.44% | -0.36% | Compressors, +24.5 kWh |
| 3018 | moderate | +0.42% | -0.18% | After-shift, +20.3 kWh |
| 2012 | moderate | +0.41% | +0.07% | Alignment, +11.3 kWh |
| 3020 | conservative | +0.40% | -0.71% | After-shift, +14.6 kWh |
| 3025 | moderate | +0.39% | +0.39% | After-shift, +19.8 kWh |
| 3008 | moderate | +0.34% | -0.15% | Compressors, +12.6 kWh |
| 2034 | conservative | +0.33% | +0.82% | After-shift, +3.7 kWh |
| 3025 | conservative | +0.31% | +0.28% | After-shift, +12.9 kWh |
| 3018 | conservative | +0.31% | -0.89% | Alignment, +3.0 kWh |
| 3013 | conservative | +0.30% | -1.25% | Compressors, +28.9 kWh |
| 3015 | moderate | +0.30% | +0.28% | Compressors, +28.2 kWh |
| 1002 | moderate | +0.28% | +0.85% | After-shift, +45.3 kWh |
| 2023 | conservative | +0.28% | -1.21% | Alignment, +23.3 kWh |
| 2006 | moderate | +0.17% | -0.14% | After-shift, +19.2 kWh |
| 2032 | moderate | +0.15% | +0.43% | After-shift, +33.0 kWh |
| 2006 | conservative | +0.14% | -0.34% | After-shift, +13.3 kWh |
| 1027 | conservative | +0.07% | +0.12% | After-shift, +11.4 kWh |
| 1004 | conservative | +0.06% | -0.56% | Compressors, +14.4 kWh |
| 3030 | moderate | +0.04% | +0.37% | After-shift, +4.0 kWh |
| 3037 | conservative | +0.01% | +0.14% | Compressors, +4.9 kWh |

## The nine newly positive cases

The columns in kWh are revised errors relative to the simulator. A positive entry adds to the overestimate. A negative entry offsets it.

| Seed | Scenario | Previous error | Revised error | After-shift kWh | Compressor kWh | Alignment kWh |
|---|---|---:|---:|---:|---:|---:|
| 1026 | conservative | -2.97% | +1.42% | -17.7 | +2.2 | +35.9 |
| 3029 | conservative | -0.83% | +1.18% | +36.0 | -1.5 | -14.0 |
| 3029 | moderate | -0.18% | +0.76% | +56.7 | -14.4 | -16.4 |
| 3016 | conservative | -0.49% | +0.73% | -2.4 | -0.0 | +15.3 |
| 1002 | conservative | -0.71% | +0.60% | +15.1 | -0.1 | -1.1 |
| 2020 | conservative | -0.12% | +0.53% | +2.3 | +5.0 | +3.5 |
| 3016 | moderate | -0.04% | +0.42% | +2.3 | +2.8 | +11.3 |
| 3002 | moderate | -0.36% | +0.26% | +14.1 | +7.8 | -11.6 |
| 1026 | moderate | -1.75% | +0.05% | -32.7 | +2.0 | +31.7 |

## Reproduce and inspect

The previous package is KAAN_Credit_Verification.zip with SHA-256 c6e1d0d05f01a770216708f99c2bd05888852b36007fbf92cb90e6ef36d5ebd9. The [frozen comparison inputs](verification/before.csv) preserve its four prior cohorts and a run of the same software on seeds 8000–8039. The checker independently reconstructs both signs of the error and verifies identical simulated savings, compressor truth, production ratio, alert totals and staff counts.

[All test and simulation commands](SOFTWARE_VERIFICATION.md) · [Grouped results](../sims/results/paired.json) · [Numerical checks](verification/check_results.txt) · [Unit tests](verification/unittest.txt)

For a real pilot, retain the raw compressor readings, header pressure, flow and production counts. Establish the natural after-shift duration distribution without delaying necessary actions. Confirm that long runs are comparable before treating them as outliers. Reconcile repair credits over a sustained measurement period with an independent reference meter.
