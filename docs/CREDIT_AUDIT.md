# KAAN repair verification under correlated noise

This is the preceding release's comparison. See [production matching and missed repair savings](PRODUCTION_MATCHING_AUDIT.md) for the next investigation and [measurement uncertainty](MEASUREMENT_UNCERTAINTY.md) for the subsequent comparison. See [persistent noise and missed savings](PERSISTENT_NOISE_AUDIT.md) for the current release. The shared test logs and factory comparison now reflect the latest rerun.

**20 December 2026 · Matched software comparison · Synthetic meter histories**

## Decision

Keep the extra check for clustered readings and the bounded review for small repairs. Across **7,200 full repair replays**, no individual work order had greater excess credit than the previous release. The separate large screening study found the same result on the 1,360 histories selected for energy replay. The gateway still makes mistakes. Serially correlated low readings can resemble a real repair, and a real small drop can resemble ordinary variation.

At lag-one correlation 0.5 the 20-day confirmation count for ineffective work fell from **446 to 429 per 10,000**. Under independent noise it held at 19. The observed improvement on correlated noise is 0.17 percentage points. In a separate held-out sample the count fell from 17 to 14 out of 240, while two additional genuine repairs remained uncredited. Neither figure is a field failure rate.

**Small genuine repairs remain the harder problem.** The revised method recovered credit for some weak signals under independent noise. Under correlation it withheld some genuine credit to avoid prematurely paying on a transient dip. Do not claim that all small repairs are now measured accurately.

## 1. What caused the errors

1. **Persistence.** The old check divided each side's sample variance by its count. Adjacent readings that move together provide less independent evidence. For an ideal stationary sequence of 18 readings with correlation 0.5 at lag one and geometric decay, the mean has 2.78 times the variance assumed for independent days. That corresponds to about 6.5 independent observations. This example illustrates the risk. The gateway does not assume that real sites have correlation 0.5.
2. **Repeated decisions.** The old gateway could release all accumulated rows at the first favorable check from day 5 through day 20. An unusually quiet cluster could pass before later readings contradicted it. Already-posted rows are immutable. Four estimated standard errors are a screening rule, with no guaranteed false-positive probability.
3. **Daily clipping.** The limited review on day 14 caps each interval separately. When several days show only small reductions, unused capacity cannot automatically move to a day with a larger measured drop. The comparison reference also describes stronger repairs than the smallest effects being tested. The new calculation recovers only supported, previously withheld energy.
4. **Unresolved ambiguity.** The same readings may reflect a different duty cycle, a change in output mix or a genuine repair. Production matching and independently labelled maintenance records remain essential for a pilot.

## 2. What changed

| Check | Implemented behavior |
|---|---|
| First strong signal | Keep five eligible observations on each side, lower median, four-standard-error threshold and the previous variance floor for the first nine follow-up days. |
| Adjacent readings | Center the pre and post series separately, sum adjacent residual products within each series, and divide by total squared residuals. A step between two constant levels creates no serial signal. Positive lag above 1 divided by the square root of the total number of within-series adjacent pairs triggers replication. This threshold is an engineering choice. |
| Replication | For flagged signals require at least ten days on each side. Compare two disjoint pairs of half-windows, each with lower median and a drop above 1.5 standard errors. The original full-period four-error check still applies. |
| Day 14 | Retain the limited path for a drop above three combined standard errors with independent checks on two disjoint seven-day pairs. The two blocks can themselves be correlated. No extra split is imposed on the same observations. |
| Day 18 | Require at least 18 pre-work days, no outstanding debit and nonpositive estimated lag at both reviews. Four other baseline days and four new days must support a third contrast above two standard errors. Also check the new four days and the full post-work series against the locked baseline. |
| Amount released | The smaller of the day-14 and day-18 lower estimates times the eligible hours of positive intervals sets a cumulative ceiling. Subtract both previously paid kWh and the current pending amount. Distribute at most the remaining capacity proportionally across withheld rows at their original tariffs. Keep only the unpaid remainder for later confirmation. |
| Day 20 | A final review requires at least one original four-standard-error hit during the window, a sustained overall drop above 2.5 errors, and lower means and medians in each ten-day half against the full baseline. This path cannot introduce a work order that failed every old strong check. Unconfirmed work expires. |

The follow-up review never initiates a new repair. It respects missing readings, daily meter limits and previous allocations. Old checkpoints without the reconciliation budget remain ineligible for an extra release. The dashboard indicates when correlated readings require another check. A zero booked amount indicates insufficient evidence. A genuine repair may still have saved energy.

## 3. Paired settlement results

For each work order, excess is max(credit − truth, 0) and shortfall is max(truth − credit, 0). Arrows compare the December 19 release with this build. Amounts are summed across each set of synthetic histories. Rows share random inputs across effect sizes, so adding them does not give independent field observations.

Across the fixed 7,200-case test mix, excess fell from 17,909.67 to 17,847.17 kWh. Missing credit rose from 114,324.60 to 114,341.49 kWh. Eighteen work orders received more credit, five received less and the other 7,177 were unchanged. These totals describe the test mix only. The studies below show why real sites with different noise patterns could see different results.

### Ineffective work orders

| Group | Correlation | Credited out of 240 | Excess kWh | Missing kWh |
|---|---:|---:|---:|---:|
| Original, 18 days | 0 | 0 → 0 | 0.00 → 0.00 | 0.00 → 0.00 |
| Development, 20 days | 0 | 0 → 0 | 0.00 → 0.00 | 0.00 → 0.00 |
| Development, 20 days | 0.5 | 10 → 10 | 279.61 → 279.61 | 0.00 → 0.00 |
| Holdout, 20 days | 0 | 1 → 1 | 10.52 → 10.52 | 0.00 → 0.00 |
| Holdout, 20 days | 0.5 | 17 → 14 | 627.20 → 565.13 | 0.00 → 0.00 |

### Genuine power reductions of 0.5%, 1% and 1.5%

Each row covers 720 work orders. The count shows over-credit cases. Small genuine repairs can be confirmed and still underpaid.

| Group | Correlation | Over-credited | Excess kWh | Missing kWh | Received more / less |
|---|---:|---:|---:|---:|---:|
| Original, 18 days | 0 | 93 → 93 | 656.05 → 656.05 | 16,280.14 → 16,273.45 | 8 / 0 |
| Development, 20 days | 0 | 128 → 128 | 1,121.16 → 1,121.16 | 17,253.72 → 17,245.95 | 5 / 0 |
| Development, 20 days | 0.5 | 202 → 202 | 3,566.38 → 3,566.38 | 15,354.73 → 15,354.73 | 0 / 0 |
| Holdout, 20 days | 0 | 137 → 137 | 1,411.32 → 1,411.32 | 16,357.58 → 16,350.01 | 5 / 0 |
| Holdout, 20 days | 0.5 | 238 → 237 | 4,243.23 → 4,242.79 | 14,553.20 → 14,592.14 | 0 / 2 |

All 3.5% and 5.5% repair totals were unchanged in these tests. The late review helped independent small repairs. The correlated holdout showed the cost of stronger evidence requirements. Missing credit rose by 38.94 kWh across 720 small repairs. In the development sample with the same noise model it was unchanged.

### Three simulated repair decisions

- **18043, ineffective.** Consecutive lows met the original threshold on days 6–8. On day 6 the estimated lag was 0.41. The extra check prevented an unsupported 21.52 kWh payment.
- **18143, genuine 1% drop.** The third comparison released part of the holdback. Credit rose from 14.39 to 16.66 kWh against 44.79 kWh actually saved. The evidence records the remaining underpayment.
- **18034, genuine 0.5% drop.** The apparent change on days 7–8 failed replication. The old estimate was 22.80 kWh against a true 22.36 kWh. The new gateway credited zero. This is a missed repair.

The [daily meter evidence](../sims/results/noise_evidence.json) covers all ten changed holdout cases, including the held amounts and subsequent releases.

## 4. Larger noise study

The study uses 10,000 matched histories at each of six effects and two noise settings. That gives 120,000 decisions with shared innovations. Each synthetic series starts at a nominal 16 kW and has daily standard deviation of 1% before the repair. The noise process continues across the repair boundary. After the 18-day baseline the same random sequence receives the specified percentage reduction. Energy truth uses 14 loaded hours per day. The two 20-day screening paths are compared at identical days. The numbers below count eligibility for full or limited credit.

| True drop | Independent noise | Correlation 0.5 |
|---|---:|---:|
| 0.0% | 19 → 19 | 446 → 429 |
| 0.5% | 587 → 587 | 2,035 → 2,001 |
| 1.0% | 3,965 → 3,965 | 5,029 → 5,002 |
| 1.5% | 8,483 → 8,483 | 8,013 → 8,002 |
| 3.5% | 10,000 → 10,000 | 10,000 → 10,000 |
| 5.5% | 10,000 → 10,000 | 10,000 → 10,000 |

The simulator then replayed full energy settlement on all accepted ineffective actions, histories with changed strong confirmation and a conservative superset of possible day-18 increases. The other histories cannot change final credit in this isolated single-repair setup. Both gateways release the same cumulative amount after full confirmation. The selection is reproducible in [check_screen_energy.py](../sims/check_screen_energy.py). These 1,360 energy replays are a subset of the large study.

| Histories | Replayed | Change in excess kWh | Change in missing kWh |
|---|---:|---:|---:|
| Ineffective, correlation 0 | 19 | +0.00 | +0.00 |
| Genuine small repairs, correlation 0 | 255 | 0.00 | -263.32 |
| Ineffective, correlation 0.5 | 446 | -435.29 | +0.00 |
| Genuine small repairs, correlation 0.5 | 640 | -144.08 | +1,898.16 |

The 1,898.16 kWh increase in missing credit under correlation is about 0.063 kWh per scenario across the 30,000 genuine small-repair decisions. It is concentrated among a small number of work orders. The 263.32 kWh decrease under independent noise is about 0.009 kWh per scenario. Do not subtract one from the other to claim a general improvement.

### Rejected alternatives

A broad variance penalty reduced false confirmations but discarded too many genuine signals. Reapplying a split to the already limited two-week path also increased missed savings. Using only the whole baseline for the day-18 release added false credit, which prompted the third disjoint comparison. The final review restored most of the genuine credit withheld by the strict split. A separate experiment with two additional weeks would have passed 17 genuine repairs and two ineffective ones among the 98 correlated histories with reduced credit. That experiment does not post ledger rows.

## 5. Factory regression and delivery checks

All nine existing cohorts were rerun. These 360 factories each have two action scenarios and one no-action control. None is a new field trial. The twin corrects the blower late in the study, leaving fewer than 20 eligible post-repair days. The separate meter studies are needed for the final review.

| Factory metric | Previous | Revised |
|---|---:|---:|
| Excess kWh | 1,027.65 | 1,027.65 |
| Missing kWh | 26,621.78 | 26,621.78 |
| Over-credit cases | 88 | 88 |
| Above +1% | 13 | 13 |
| P90 absolute error | 3.063% | 3.063% |
| Within ±10% | 720/720 | 720/720 |

All 360 controls had zero actions and zero credit. The factory comparisons check each ledger and its alignment and after-shift subtotals separately. The previous opt-in duration policy is unchanged. Keep synthetic references out of field deployments. No hosted service, repository, submission form or prior signed ledger was changed.

**Verification.** All 176 automated tests passed. The mobile browser test exercised the pending, limited, reconciled and confirmed states, report and CSV. The other reruns included commissioning, vibration, duration sampling, compressor controls with and without output data, battery and impact arithmetic, case traces and outlier checks.

## 6. Evidence and recommended next step

The frozen baseline is `KAAN_Bias_and_Repair_Review.zip` with SHA-256 `a8759783d77442190a7a5c246de8354bad1c433a00181bf800bec0c2c5ffd58b`. Original 18-day credits and factory totals came from that archive. The 20-day development, holdout and selected screening baselines used its gateway directly. The 10,000-history study was inspected during development. The separate 18000–18239 cohort was evaluated after the rules were selected. No seeds or simulation truth are inputs to the gateway.

- [Reproduction commands](SOFTWARE_VERIFICATION.md), [test results](verification/unittest.txt), [independent numeric checks](verification/check_results.txt), [browser log](verification/browser_final.txt)
- [Paired factory cases](../sims/results/paired.csv), [20-day development](../sims/results/noise_repairs.csv), [20-day holdout](../sims/results/noise_holdout_repairs.csv)
- [Decision counts](../sims/results/alignment_window.json), [selected energy replays](../sims/results/screen_replays.csv), [holdout traces](../sims/results/noise_evidence.json)

For the pilot, collect matched production rate, motor speed, duty and work-order outcomes. Include unchanged loads and independently verified small reductions. Keep a separate reference meter and time-stamped maintenance observations. The most useful next comparison is a matched-duty one. Longer observation alone can preserve the same confounding conditions. This software does not establish savings on a real site.
