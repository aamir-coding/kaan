# Audit of after-shift savings and ineffective repairs

**19 December 2026 · Simulated validation only**

The revised gateway posted zero kWh for the ineffective repair that previously earned 19.71 kWh. It also reduced the after-shift shortfall by **24.23 kWh** across 720 active factory scenarios. The effect on total missing credit was 0.091%. No fresh factory saw a change. At the level of individual stops, excess credit increased by 9.38 kWh. **Keep duration restoration disabled for field ledgers.** The opt-in feature is suitable for evaluating a comparable survey in parallel with the original estimate. Two risks remain. A mismatched reference can overstate avoided running time, and conservative confirmation misses small genuine repairs.

## 1. Does the whole ledger improve?

Every factory ran once without action and twice with action. Both versions saw the same inputs. The 40 new factories used seeds 15000–15039, set aside from duration rule development. The other 320 factories are regression evidence. Excess is the positive part of credited energy minus true avoided energy, computed separately in each scenario. Missing credit is the opposite positive part. Neither number is a net total.

| Active cases | Excess kWh | Missing kWh | Over-credit cases | Above +1% | P90 absolute error |
|---|---:|---:|---:|---:|---:|
| Original 240 | 278.92 → 278.92 | 8,736.64 → 8,726.74 | 22 → 22 | 3 → 3 | 2.885% → 2.885% |
| Previous 640 | 904.45 → 904.45 | 23,474.28 → 23,450.05 | 77 → 77 | 13 → 13 | 3.016% → 3.016% |
| Fresh 80 | 123.21 → 123.21 | 3,171.73 → 3,171.73 | 11 → 11 | 0 → 0 | 3.417% → 3.417% |
| All 720 | 1,027.65 → 1,027.65 | 26,646.02 → 26,621.78 | 88 → 88 | 13 → 13 | 3.063% → 3.063% |

All 360 no-action controls had zero credit and zero actions. No matched factory had more excess in its whole ledger or after-shift subtotal. The original 240 active cases retained the previous reduction from 5 to 3 cases above +1% and from 375.33 to 278.92 kWh excess. The worst signed ledger error across all nine groups was -7.93% on the low side and +2.17% on the high side. 720 of 720 stayed within ±10%. These are software checks against the twin.

The shortfall fell in 18 cases and stayed unchanged in the other 702. The mean signed change in credit was +0.0337 kWh per active case, with a paired 95% bootstrap interval of +0.0119 to +0.0599 kWh. The resampling unit was the factory, with both adoption levels kept together. This interval does not account for the selection of rules on earlier histories. All 80 fresh cases had zero change, so resampling that group provides no evidence of a benefit elsewhere.

| Credit category | Earlier excess kWh | Revised excess kWh | Earlier missing kWh | Revised missing kWh |
|---|---:|---:|---:|---:|
| After-shift | 2,254.45 | 2,254.45 | 16,139.07 | 16,114.83 |
| Alignment | 163.10 | 163.10 | 12,562.87 | 12,562.87 |

## 2. Why the duration estimate was low

The demo retains the existing assumption of a 45-minute typical total duration in both releases. The independent histogram of 3,205 completed runs across 40 other factories (12000–12039) has a 50-minute median. These are separate inputs. The former sets the local support check and the latter supplies the full distribution of run times. Neither represents a measured client site.

A short set of natural runs can underrepresent the longer runs even when its median is typical. Subtracting a sampling allowance from a mean that is already low can understate remaining minutes twice. The previous long-tail limit only reduced estimates. Simply reducing the allowance for every site would add credit even where local runs really end sooner.

The revised rule uses **only completed, unassisted runs and a separately supplied reference**. The gateway never sees the twin's unassisted outcome for the intervention. The existing long-tail ceiling remains in force for a local 90th percentile greater than twice the median. The two adjustments cannot apply together.

1. For an early stop, require at least eight local survivors, positive dispersion, less than one quarter of the history already ended, and the commissioned median between the observed 10th and 90th percentiles. Remaining time is calculated only for runs longer than the elapsed time.
2. Require explicit permission to restore credit, at least 30 surviving reference runs and a local median at least as long as the commissioned one. The reference mean must exceed the local mean and be no higher than the local 90th percentile of remaining minutes.
3. Compute the standard error of the difference using both sample variances. The addition is the smallest of one local standard error, the gap to the raw local mean and the positive difference beyond 2.5 combined standard errors. This threshold is an engineering choice explored on historical simulations. It has no claimed statistical confidence level.
4. Apply the existing whole-minute rounding, next production boundary, restart and missing-meter limits. The ledger retains the earlier estimate, adjustment, profile source, count, conditional mean, dispersion and local limits.

A trial without the local median check added about 0.16 kWh to an already high shift subtotal in factory 9020. Its 42-minute median was shorter than the commissioned 45 minutes. The final rule declines this adjustment even if the whole ledger would remain conservative.

### What actually changed

18 factory scenarios had a changed after-shift total. Of their stops, 132 changed after rounding. On **those individual stops**, excess changed from 73.47 to 82.85 kWh and missing credit from 239.49 to 224.64 kWh. Excess rose on 58 individual stops. A plant total can conceal this. These are simulated counterfactuals, reconstructed only after gateway replay. All changed minutes were matched against [archived event rows](verification/archived_stops.csv) by factory, scenario, motor and stop time. See the [stop evidence](../sims/results/duration_recovery.json).

| Factory and case | Shift bias before | Shift bias after | Ledger error before | Ledger error after |
|---|---:|---:|---:|---:|
| 1007 conservative | -43.39 kWh | -39.29 kWh | -2.166% | -1.962% |
| 1007 moderate | -105.14 kWh | -104.79 kWh | -2.786% | -2.777% |
| 2015 conservative | +26.06 kWh | +26.06 kWh | +0.729% | +0.729% |
| 2028 conservative | -6.21 kWh | -6.02 kWh | -0.776% | -0.766% |
| 2037 conservative | -27.11 kWh | -25.26 kWh | -1.150% | -1.050% |
| 2015 moderate | +40.21 kWh | +40.21 kWh | +0.912% | +0.912% |
| 2037 moderate | -61.49 kWh | -58.43 kWh | -1.980% | -1.881% |
| 3035 conservative | -23.76 kWh | -23.41 kWh | -2.345% | -2.328% |
| 7015 conservative | +23.14 kWh | +23.14 kWh | +0.538% | +0.538% |
| 7015 moderate | +63.67 kWh | +63.67 kWh | +2.175% | +2.175% |
| 7029 moderate | -76.99 kWh | -74.05 kWh | -1.389% | -1.298% |
| 7033 moderate | -99.52 kWh | -98.27 kWh | -3.971% | -3.938% |
| 8005 conservative | -17.20 kWh | -17.11 kWh | -2.742% | -2.735% |
| 8000 moderate | -68.96 kWh | -65.30 kWh | -1.563% | -1.484% |
| 9019 conservative | -60.65 kWh | -60.63 kWh | -2.803% | -2.802% |
| 9020 conservative | +5.79 kWh | +5.79 kWh | -0.274% | -0.274% |
| 9025 conservative | -18.93 kWh | -18.67 kWh | -1.952% | -1.941% |
| 9020 moderate | -2.05 kWh | -2.05 kWh | -0.355% | -0.355% |
| 9025 moderate | -78.97 kWh | -76.93 kWh | -2.588% | -2.538% |
| 10005 conservative | -37.83 kWh | -37.78 kWh | -3.051% | -3.047% |
| 10034 moderate | -34.32 kWh | -33.89 kWh | -1.488% | -1.475% |
| 11012 conservative | -71.48 kWh | -71.09 kWh | -4.411% | -4.389% |
| 11012 moderate | -69.10 kWh | -68.80 kWh | -3.001% | -2.991% |
| 11017 moderate | -64.03 kWh | -61.13 kWh | -2.075% | -1.977% |

The two previously flagged factories retain substantial residual errors. The [matched natural stop replay](../sims/results/duration_stops.csv) compares their moderate-adoption stops. No software rule can observe the exact moment an assisted motor would have stopped by itself.

### When to leave restoration off

A separate [sampling test](../sims/results/duration_sampling.json) drew 5,000 synthetic histories each of 20 and 50 runs. The check compares credited whole minutes at elapsed minute ten with the known conditional population mean. Only changed estimates contribute to the differences below. It tests bias against a known mean rather than predicting a particular natural stop.

| Local run lengths relative to the survey | Changed estimates out of 10,000 | Change in excess minutes | Change in missing minutes |
|---|---:|---:|---:|
| 75% | 122 | +79.58 | -227.42 |
| 100% | 51 | +0.00 | -109.00 |
| 125% | 6 | +0.00 | -11.00 |

An independent survey only helps if duties and stopping patterns are comparable. A stale survey can overstate remaining time at faster sites. Existing configurations keep their original duration limits. The demo and example file explicitly enable `overrun_profile.allow_restoration`. In the field leave this absent or false until a held-out survey supports it. Omit the synthetic `overrun_profile`, `typical_overrun_min` and B1 `alignment_reference` when configuring a real installation. The optional profile contains a source and a histogram of completed whole-minute runs.

## 3. Why a repair with no physical effect earned credit

History **14070** had 18 pre-work days averaging 16.067 kW. The first five post-work days averaged 15.826 kW with unusually low spread. The gateway treated that small sample as precise. It released credit on day five after the gap exceeded four estimated standard errors. Later readings erased most of the apparent effect, but earlier rows had already posted. The separate day-14 review did not trigger the false credit.

For five to nine eligible post-work days the new screen uses the larger of observed follow-up variance and baseline variance for the follow-up term. It preserves the requirement for a lower median and a mean drop above four combined standard errors. From day ten the original calculation resumes. The limited day-14 check and 20-day expiry remain unchanged.

| Eligible follow-up day | Previous drop in standard errors | Revised drop in standard errors |
|---|---:|---:|
| 5 | 4.301 | 3.404 |
| 6 | 4.964 | 3.804 |
| 7 | 4.736 | 3.748 |
| 8 | 2.908 | 2.908 |
| 14 | 1.957 | 1.957 |
| 18 | 1.889 | 1.889 |

The [daily evidence](verification/repair_14070.json) shows no qualifying day in this 18-day test. Posted credit fell from **19.71 to 0 kWh**. Previously exported ledgers are unchanged.

### Genuine repairs and missed savings

The [archived gateway](verification/repair_baseline.csv) and revised gateway each evaluated the same 240 histories at six true effects. Each uses 18 pre-work and 18 post-work days of 14 loaded hours. The same underlying draws recur across effects. The totals below belong to this separate stress test and must not be added to factory savings.

| True power reduction | Credited out of 240 | Over-credited | Gross excess kWh | Missing kWh |
|---|---:|---:|---:|---:|
| 0.0% | 1 → 0 | 1 → 0 | 19.71 → 0.00 | 0.00 → 0.00 |
| 0.5% | 13 → 11 | 9 → 7 | 103.02 → 96.38 | 4,612.66 → 4,652.98 |
| 1.0% | 97 → 91 | 39 → 38 | 272.47 → 272.23 | 6,780.60 → 7,028.78 |
| 1.5% | 206 → 205 | 48 → 48 | 287.44 → 287.44 | 4,504.50 → 4,598.39 |
| 3.5% | 240 → 240 | 16 → 16 | 66.58 → 66.58 | 2,934.72 → 2,934.72 |
| 5.5% | 240 → 240 | 46 → 46 | 280.52 → 280.52 | 3,318.99 → 3,318.99 |

The stricter confirmation removed all credit for **nine genuine repairs** and reduced credit for **five more**. Across genuine repairs, missing credit rose by 382.38 kWh. No repair had larger excess. The results at 3.5% and 5.5% stayed unchanged. These findings argue for a longer, independently measured follow-up on weak signals. Treat an unconfirmed repair as inconclusive.

### A larger check for noise and persistence

We also simulated 10,000 paired histories for each setting over 18 prior and 20 follow-up days. The [decision study](../sims/results/alignment_window.json) compares the first passing strong or limited review. It uses a vectorized calculation cross-checked against gateway decisions on deterministic samples. It counts **eligibility**, independent of the subsequent calculation of credited kWh. Each setting uses the same random innovations, with either independent daily noise or first-order correlation of 0.5. The day-to-day standard deviation is 1% of the nominal 16 kW load.

| True power reduction | Accepted by day 20, independent | Accepted by day 20, correlated |
|---|---:|---:|
| 0.0% | 36 → 19 | 587 → 446 |
| 0.5% | 701 → 587 | 2,344 → 2,035 |
| 1.0% | 4,160 → 3,965 | 5,288 → 5,029 |
| 1.5% | 8,570 → 8,483 | 8,183 → 8,013 |
| 3.5% | 10,000 → 10,000 | 10,000 → 10,000 |
| 5.5% | 10,000 → 10,000 | 10,000 → 10,000 |

Even with the change, a persistent run of low readings can trigger confirmation. A zero count on the 240 inactive histories does not establish a zero false-positive rate. The next software investigation should test serial dependence with matched production states and disjoint confirmation periods. Compare time to confirmation, genuine credit lost and false kWh together. Before making a field claim, reproduce the checks on independently labelled maintenance and idle-run records.

## 4. Reproduction and limits

The baseline is `KAAN_Duration_and_Small_Repairs.zip` with SHA-256 `975f0bccecf06622d80559de87842d070f1b313f236c51bd3cf9f30ab81586e7`. The first eight groups came from the archived results. The ninth and all 1,440 repair baselines were run with that archived estimator. Neither rule uses a seed, a simulation label or future readings. The reported outcomes are internal synthetic validation. They cannot establish site savings or financing eligibility.

- [Commands and all cohort results](SOFTWARE_VERIFICATION.md), [tests](verification/unittest.txt), [browser check](verification/browser_final.txt), [numeric checks](verification/check_results.txt)
- [Frozen factory baselines](verification/before.csv), [paired comparisons](../sims/results/paired.csv), [summary and intervals](../sims/results/paired.json), [three releases](../sims/results/threshold_review.csv)
- [Synthetic commissioning data](../sims/results/commissioning.json), [repair study](../sims/results/alignment_sensitivity.json), [prior holdout](../sims/results/alignment_holdout.json), [fresh repair histories](../sims/results/alignment_fresh.json), [small effects](../sims/results/alignment_small.json)
