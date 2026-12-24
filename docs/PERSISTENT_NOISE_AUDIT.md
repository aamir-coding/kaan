# KAAN · False payments and small repairs in persistent noise

**20 December 2026 | Software audit | All inputs synthetic**

## Finding

The updated gateway withheld all **11** previously identified false payments. It also withheld the two false payments found in a fresh stress set. No tested order increased its excess credit against the preceding release. Genuine repairs can still be overpaid.

**The 20-day tradeoff is real.** On the original 276,000 histories the stricter rule also withheld 221 genuine payments. Missed savings increased by **2,686.44 kWh**, including **946.04 kWh** for repairs under 1% daily noise. The shorter records cannot safely establish all of those savings.

A separate review now uses longer records when available. In 1,920 independent scenarios with 1% daily noise and 120 measured production days on each side, missed savings fell by **31,779.23 kWh**. The improvement came from independent and moderately correlated readings. No later review succeeded at the two highest persistence settings. The results below keep the short and long comparisons separate.

## 1 · Trace of all 11 payments

Each ineffective repair passed the original matched separation rule. Its post-work readings were all below the lowest pre-work reading at each production rate, even after the dispersion allowance. Serial correlation of **0.95** allowed the measurements to remain in different ranges for weeks without a physical improvement.

The original timing rule accepted a change larger than usual movement that explained at least half the measured drop. For these histories the change near the work date explained just 52–72% of the average matched kW decrease. The secondary review with a five-movement requirement caused none of the 11 payments. The error occurred in the earlier route.

| Random seed | Output mix | History index | Prior false kWh | Change / usual movement | Revised kWh |
|---|---|---:|---:|---:|---:|
| 20261224 | Lower | 6455 | 21.25 | 3.30 | 0 |
| 20261224 | Lower | 8922 | 11.00 | 3.22 | 0 |
| 20261224 | Higher | 558 | 16.70 | 2.60 | 0 |
| 20261224 | Higher | 2692 | 21.51 | 3.35 | 0 |
| 20261224 | Higher | 8724 | 4.72 | 2.04 | 0 |
| 20261224 | Higher | 8922 | 13.72 | 2.54 | 0 |
| 20261225 | Lower | 1601 | 7.20 | 2.95 | 0 |
| 20261225 | Lower | 1670 | 19.35 | 3.81 | 0 |
| 20261225 | Higher | 4138 | 5.50 | 3.16 | 0 |
| 20261225 | Higher | 4759 | 14.36 | 2.63 | 0 |
| 20261225 | Higher | 7617 | 12.49 | 2.89 | 0 |

Amounts total 147.80 kWh before rounding individual entries. The ratio uses proportional deviations from the fitted power curve. Index 8922 appears at two output mixes. These are 11 scenarios from ten distinct disturbance histories. [All changed payments](../sims/results/payment_changes.csv) include the recorded kW step, normal movements, normalized changes and both signed error changes.

## 2 · Why small genuine repairs were missed

The preceding release withheld credit from 18 previously paid 0.5% repairs and 64 previously paid 1.5% repairs at 1% daily noise. Of these 82 cases, 81 had correlation 0.95. A drifting signal can swamp the first day's improvement, while the lowest pre-work and highest post-work readings can overlap even after a real repair.

We tested less restrictive comparisons of mean changes, timing and ordinary variation. Some accepted ineffective work. The gateway therefore uses two time horizons. The first makes fewer uncertain payments. The second looks for sustained evidence across additional production periods.

### The short comparison

The previous separation test and absolute kW timing test remain. Before releasing a clearly separated order, the gateway now divides each reading by the frozen expected kW at its production rate and subtracts one. It measures ordinary proportional variation using the larger root mean square of one-day and two-day differences within periods. It excludes the maintenance boundary from this calculation.

The step near service, net of any configured drift allowance, must exceed **four times** ordinary proportional movement. Intermittent records cannot bypass this veto. A nonpositive fitted power at the minimum rate blocks the ratio check. The existing secondary review for smaller separations still requires five times normal kW movement, replication in both halves and a lower estimate after serial uncertainty.

Four times ordinary movement is an engineering choice informed by the historical failures. It is not a confidence guarantee. We evaluated a separate seed after selecting the check. Nothing in the gateway uses scenario IDs, simulator truth or the assumed noise correlation.

### A single later review for unpaid orders

This review uses existing gateway data and requires no new sensor. Its eligibility is deliberately limited.

1. At service, lock the last **120 complete production days** within 180 calendar days on the same line. Only motors with an established output response qualify. Do not manufacture missing readings. Scheduled zero-output days can be skipped.
2. If the short comparison cannot verify the order, retain it only with the required pre-work history and complete matched data. A previous payment, overlapping intervention, invalid meter day, missing counts or unsupported output blocks later release. A higher drift setting cannot open a new route solely by suppressing an otherwise payable short claim.
3. Wait for 120 eligible follow-up days within 180 calendar days. Compare six non-overlapping pairs of 20-day periods at the actual post-work production mix. Require equal follow-up loaded minutes, two or more output levels and at least two observations of each follow-up level in every block on both sides.
4. All six block differences must be positive after drift. Reject a within-period lag estimate above 0.6. Otherwise inflate the larger estimated lag by two divided by the square root of 120. Compute the uncertainty of the weighted mean under geometric correlation and the standard error from the six block results. Use the larger.
5. Limit average credit to the smaller of half the weakest block's reduction and the average reduction less four estimated standard errors. Subtract adverse readings within every output level before allocating any amount. Pay only positive intervals, preserving original dates, loaded minutes, effective tariffs and operator. The review closes once. It never extrapolates beyond the measured 120 days.

The later review changes when evidence can be recognized. The ledger can book several historical intervals on day 120. The review day and covered dates are separate in the evidence. There is no automatic adjustment to already signed historical entries.

[Timing rule](../kaan/gateway/measurement.py) · [Matched settlement](../kaan/gateway/repair_matching.py) · [Longer comparison](../kaan/gateway/repair_history.py) · [Regression tests](../tests/test_repair_history.py)

## 3 · Short histories compared with the previous release

Excess is the positive part of credited kWh minus true kWh. Shortfall is the positive part of true kWh minus credited kWh. The checker compares each history before pooling amounts. Synthetic histories share noise across output mixes and repair sizes. These totals do not represent annual savings or field accuracy.

| Cohort | Screened | False payments | Orders overpaid | Excess kWh | Shortfall kWh |
|---|---:|---:|---:|---:|---:|
| Original two groups | 276,000 | 11 → 0 | 27 → 16 | 278.10 → 130.30 | 1,554,034.66 → 1,556,721.11 |
| Fresh seed 20270103 | 138,000 | 2 → 0 | 12 → 9 | 68.81 → 33.73 | 777,179.18 → 778,098.50 |

Each cohort used 18 baseline observations, an excluded maintenance day, and 20 follow-up observations. A positive separation at every level is necessary for either short method. Of the 414,000 screened histories, 21,286 met that prerequisite and went through both settlement functions. All other histories have zero possible short credit under either release. Their true kWh remain in the totals. None of the 360,000 ineffective orders in these stress sets received credit in the revised version.

| Original two groups | Paid before | Paid now | More missed kWh |
|---|---:|---:|---:|
| 0.5% repair, 1% noise | 10 | 2 | 114.30 |
| 1% repair, 0.3% noise | 3,325 | 3,153 | 1,740.41 |
| 1.5% repair, 1% noise | 300 | 259 | 831.74 |

The separate 5,200 production trials retained zero excess. Twenty-seven genuine orders lost 320.53 kWh of credit. The 196 selected shock trials remained unchanged. A meter shift can still mimic a repair. In the distinct 640 bias scenarios the unconfigured gateway still paid 80 ineffective repairs. A known 0.10 kW allowance prevented those payments in both releases. No default allowance was introduced.

[Initial cases](../sims/results/uncertainty_stress.csv) · [Second set](../sims/results/uncertainty_stress_holdout.csv) · [Fresh cases](../sims/results/uncertainty_stress_fresh.csv)

## 4 · What more history resolved

Both gateways received identical longer histories in each comparison. Additional readings are new synthetic evidence, never observed factory measurements. Neither of the following studies can be subtracted from the short-history totals.

### Independent histories

The 1,920 scenarios used 160 seeds, four lag correlations and three repair sizes, all with 1% daily variation. Each used 120 pre-work and 120 follow-up production days.

| Reduction | Cases | Paid before | Paid now | Shortfall before | Shortfall now |
|---|---:|---:|---:|---:|---:|
| 0% | 640 | 0 | 0 | 0 | 0 |
| 0.5% | 640 | 1 | 9 | 85,915.53 | 85,763.48 |
| 1.5% | 640 | 18 | 279 | 256,018.97 | 224,391.79 |

Amounts are kWh. Excess was zero for both releases. The later review verified 273 orders. Nine had a 0.5% improvement and 264 had a 1.5% improvement. Four earlier payments were withheld by the revised timing check. All additional verifications were at correlation 0 or 0.5. The 0.5% gain remains difficult to measure.

### Extended versions of the original high-noise candidates

We retained all 38 input readings and added conditional synthetic readings before and after them for 4,932 selected cases. The additional history also changes the short baseline from 18 to 20 points. This is a sensitivity study on a selected group.

| Reduction | Cases | Paid before | Paid now | Change in missed kWh |
|---|---:|---:|---:|---:|
| 0% | 2,267 | 11 | 0 | 0 |
| 0.5% | 416 | 6 | 1 | +322.55 |
| 1.5% | 2,249 | 276 | 335 | −10,053.12 |

Total missed savings fell by 9,730.57 kWh. **The original 82 lost genuine cases received no additional deferred payments.** Their strongly persistent histories still lack adequate support. All 11 original false orders stayed at zero after extension. No amount increased individual excess. Some genuine repairs were still overpaid.

[Independent histories](../sims/results/repair_history.csv) · [Selected extensions](../sims/results/extended.csv) · [Input generation](../sims/extend_repairs.py)

## 5 · Verification and field implications

All **217 automated tests passed** with no skips. The mobile browser verified pending and released states on days 119 and 120, the printable report and the CSV with evidence. Other reruns included commissioning, vibration, no-change compressor controls, duration, outlier analysis, individual cases, battery, impact, power-only controls and the preceding noise studies.

All **1,080 factory runs** matched the prior totals. The 360 controls had zero actions and zero credit. The 720 active cases retained 88 over-credited factories, including 13 above 1%. Excess remained 1,027.65 kWh, missed savings 26,621.78 kWh and the 90th percentile absolute error 3.063%. All were within 10%. Each factory reported zero production-sensitive repair fits. These runs test compatibility with the blower whose load is independent of output. The new matched studies exercise the revised logic.

The earlier **1,898.16 kWh** increase in the power-only study remains. Those records lack the repeated output evidence needed by this method. The package contains software, tests, simulated inputs and results, firmware sources and audit records. No board was flashed, service deployed, repository pushed or submission edited.

For a pilot, keep a daily log of production mix, motor speed, duty, changes to the meter and the service date. When movement persists or a repair is smaller than ordinary variation, obtain a controlled repeat run checked against an independent meter. An unverified amount is a limit on what KAAN can support. It does not show that the repair saved nothing.

[Reproduction commands](SOFTWARE_VERIFICATION.md) · [Baseline provenance](verification/persistence/README.md) · [Tests](verification/unittest.txt) · [Numerical checks](verification/check_results.txt) · [Browser check](verification/browser_final.txt)
