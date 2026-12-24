# KAAN · Measurement uncertainty and small repairs

**20 December 2026 | Previous release | Simulated evidence only**

See the [persistent noise audit](PERSISTENT_NOISE_AUDIT.md) for the revised comparison. Historical payment tables are frozen. Shared logs and code describe the latest version.

## Decision

Use timing and repeated production levels together. A genuine efficiency improvement should be visible near the repair and persist at comparable output. Power moving gradually over several days provides weaker evidence. Keep unverified work visible without adding kWh to the ledger.

In **276,000 matched stress histories**, individual excess credit never increased against the preceding gateway. Excess fell from **640.74 to 278.10 kWh**, and missed savings fell from **1,555,565.11 to 1,554,034.66 kWh**. That is a 56.6% reduction in excess and only a 0.10% reduction in missed savings. The biggest gain was for a 1% repair at 0.3% residual noise. At 1% residual noise, more genuine savings went uncredited. The difficult cases remain difficult.

The **1,898.16 kWh historical shortfall increase remains** in the earlier power-only comparison. Those histories lack production counts or an independent bias reference. The gateway now shows the uncertainty behind power-only readings. It did not retroactively pay those orders.

## 1 · What the measurements can distinguish

### Adjacent days repeat some of the same information

A run of low readings can reflect operating conditions that persist, even after matching output. Treating every hour or day as independent makes the apparent change look more precise than it is. The gateway estimates lag-one correlation within each side of the repair, excluding the jump between them. It uses daily observations and clips negative correlations at zero when estimating power-only uncertainty.

The reconstruction below covers the 98 cases that lost credit when the earlier persistence rule was introduced. It is a selected subset of the historical study. Every column shows a separate median.

| Historical group | Orders | Lag one | Effective follow-up observations out of 20 | Raw mean drop | Standard error assuming independent days | Adjusted standard error |
|---|---:|---:|---:|---:|---:|---:|
| Genuine repairs | 79 | 0.536 | 6.53 | 0.107 kW | 0.053 kW | 0.095 kW |
| Ineffective repairs | 19 | 0.530 | 6.64 | 0.084 kW | 0.053 kW | 0.092 kW |

The difference between the two median drops is small relative to their uncertainty. Assuming independence would obscure that problem. An approximate effective count summarizes the information in the observations. It is neither a number of discarded days nor a guaranteed confidence level. [Historical estimates](../sims/results/measurement_history.csv) and [the original attribution](../sims/results/correlated_attribution.csv) preserve the individual cases.

### Repeated output alone cannot establish cause

The earlier matched rule required the smallest pre-work reading to exceed the largest post-work reading at every rate, with an additional allowance of two within-rate standard deviations. Two failures emerged.

- Persistent drift can separate the entire before and after samples while little changes on the service date. In the new stress histories the earlier release incorrectly paid 30 ineffective orders, all at lag correlation 0.95.
- Requiring both an extreme-to-extreme gap and a full allowance for day-to-day variation can withhold a consistent smaller change. A second review is justified only when the timing, repeated operating levels and uncertainty estimates all support it.

### A meter step and an efficiency step can look identical

A meter that starts reading 0.10 kW low during service can make an unchanged motor look exactly like a 0.10 kW improvement. No analysis of that one channel can reliably tell the two apart. The new test deliberately assigns different hidden causes to identical readings and verifies that the gateway cannot see those labels.

## 2 · Gateway changes

1. **Freeze evidence at service.** Keep the existing output model and one-line, full-duty checks. The matched path needs at least 14 complete baseline points, 20 eligible follow-up days, at least two repeated production rates and coverage in both halves. Gaps, mismatched rates, duplicate counts and other work on the same motor retain their existing protections.
2. **Look for a change near the work date.** Remove the frozen output prediction from each reading. Compare the last pre-work residual with the first post-work residual. Estimate normal movement using the larger root mean square of within-period one-day and two-day differences. Never include the work-date jump in those differences. With uninterrupted evidence the earlier strict test also requires the step to exceed normal movement and half the typical matched drop, after allowing for drift.
3. **Review smaller changes once.** If the original separation allowance fails, require a positive gap at every rate and an abrupt step beyond five times normal movement plus the drift allowance. Each rate must have at least two observations in each half of each period. Every original daily payment ceiling must be positive. Interrupted histories and older checkpoints without evidence of continuity cannot qualify through this additional route. The original strict route remains available on those histories.
4. **Account for dependence.** For the secondary review use the larger of 0.5 and the two estimated within-period lag correlations. For a series of visits, the variance multiplier of their mean is the sum of the correlations over every pair of visits, divided by the squared number of visits. Each pair contributes the assumed lag correlation raised to the absolute difference in day numbers. Its reciprocal is the effective count. Use the larger of observed within-rate scatter and the baseline regression residual standard deviation for each side. Combine the two scaled standard errors in quadrature.
5. **Set a conservative amount.** Take the smallest of the worst measured pair gap, the mean reduction less three adjusted standard errors, the work-date step less five times normal movement, and both half-window drops. Each bound allows for meter drift. Keep the existing daily cap, adverse carry-forward, loaded hours, tariffs and duplicate protection. The test selection is frozen before applying the drift allowance so increasing uncertainty cannot promote an order to a more generous review.
6. **Make the reason visible.** The Savings page, report and API show measurement evidence. The ledger and CSV retain the rate, boundaries and uncertainty evidence for released intervals. Power-only orders display their first 20 eligible days or the shorter history available. Their diagnostic does not authorize a payment. Older signed entries remain unchanged.

The comparison thresholds are engineering safeguards. The lag model assumes correlation decays geometrically with elapsed days. Real drift, periodic changes and load mix may behave differently. The check can miss genuine delayed repairs and changes spread across a long shutdown.

[Uncertainty calculations](../kaan/gateway/measurement.py) · [Matched settlement](../kaan/gateway/repair_matching.py) · [Gateway tests](../tests/test_measurement.py)

## 3 · Paired verification against the last release

Excess is the positive part of credited energy minus true energy. Shortfall is the positive part of true energy minus credited energy. Compare both per order before adding them up. Each total below is a sum of synthetic scenarios. Repeated noise paths and scenarios are not independent field trials or annual energy savings.

### Existing matched trials

All 5,200 prior production tests were rerun. The 1,600 ineffective repairs remained at zero. No case exceeded truth. The 17 additional payments comprised five 1% repairs and twelve 1.5% repairs.

| Residual noise | Genuine repairs paid before | Paid now | Missed kWh before | Missed kWh now |
|---|---:|---:|---:|---:|
| 0.03% | 1,440 / 1,440 | 1,440 / 1,440 | 9,208.15 | 9,208.15 |
| 0.3% | 86 / 720 | 103 / 720 | 30,826.61 | 30,727.25 |
| 1% | 1 / 1,440 | 1 / 1,440 | 64,487.04 | 64,487.04 |

The extra 99.36 kWh in the 0.3% group is separate from the historical power-only shortfall. Of the 1,440 genuine cases at 1% residual noise, 1,307 failed the original daily amount test, 96 had overlapping readings at one or more levels, and 36 lacked a sufficiently clear step. The existing 196 sensitivity cases also retained their previous amounts.

[Initial production cases](verification/persistence/production_repairs.csv) · [Additional cases](verification/persistence/production_holdout_repairs.csv) · [Selected shock histories](verification/persistence/production_shocks.csv)

### Larger stress experiment

Two sets of 138,000 histories used independent random seeds, 20261224 and 20261225. Each combined lower, higher and unchanged output mixes with lag correlations 0, 0.5, 0.8 and 0.95. There were 10,000 ineffective repairs and three groups of 500 genuine repairs per combination. The generator advances noise through the excluded maintenance day. During development a test harness initially reversed the baseline chronology relative to the gateway. Both releases were rerun after correcting it. A regression test checks the harness against the full gateway. The second set was run after selecting the timing and amount rules.

| Group | Cases | Excess kWh before | Excess kWh now | Missed kWh before | Missed kWh now |
|---|---:|---:|---:|---:|---:|
| First set | 138,000 | 402.50 | 212.95 | 776,798.42 | 776,370.70 |
| Second set | 138,000 | 238.24 | 65.15 | 778,766.68 | 777,663.96 |
| **Total** | **276,000** | **640.74** | **278.10** | **1,555,565.11** | **1,554,034.66** |

| Actual reduction | Daily noise | Orders | Paid before | Paid now | Change in missed kWh |
|---|---:|---:|---:|---:|---:|
| None | 1% | 240,000 | 30 | 11 | 0 |
| 0.5% | 1% | 12,000 | 28 | 10 | +276.38 |
| 1% | 0.3% | 12,000 | 2,762 | 3,325 | −3,459.90 |
| 1.5% | 1% | 12,000 | 308 | 300 | +1,653.08 |

Across both sets, 683 orders gained credit and 165 received less. Over-credited cases fell from 54 to 27. The 11 remaining false payments all occurred at correlation 0.95. None of the new payments increased individual excess. These scenarios do not establish a field false-alarm rate.

**Coverage.** These are matched-settlement screens. Both releases require a positive gap between the worst pre-work and post-work pair at every rate. That necessary condition excluded 261,833 impossible payments. Both versions of the settlement function ran on the remaining **14,167 candidates**. All cases remain in denominators and true-energy totals. The 5,200 production trials above exercise the gateway and ledger separately.

[First candidate table](verification/persistence/uncertainty_stress.csv) · [Second candidate table](verification/persistence/uncertainty_stress_holdout.csv) · [Study code](../sims/check_uncertainty.py)

### Known drift experiment

The separate 640 scenarios varied the apparent kW drop and the hidden bias on 80 noise paths. The earlier gateway and the new gateway without a drift setting both paid 80 ineffective repairs. With an independently assumed **0.10 kW maximum change in bias**, false payments fell to zero and excess fell from 3,308.63 to zero kWh. Missed savings increased from 9,062.75 to 17,437.06 kWh. The bound protects against a known source of ambiguity by withholding uncertain amounts. It is not a universal setting. [Paired bias scenarios](verification/persistence/meter_drift.csv)

## 4 · Pilot use

- In the asset configuration, use `alignment_drift_kw` only when repeat readings against a stable independent reference establish a credible maximum difference in meter bias across the two periods. Use kW for the applicable operating range. A single-reading accuracy percentage is not directly interchangeable with this difference. No example-site value was enabled.
- A positive bound without a supported production baseline blocks alignment credit. Omitting the setting preserves legacy power-only verification. An omitted bound does not establish that drift is zero.
- Record speed, duty, production mix, shift and service timestamps. Repeat the same operating levels before and after repair and include unchanged controls. For the smallest changes, prioritize a repeatable reference run and independent calibration before adding more highly correlated readings.
- Treat a change close to normal movement, an unsupported output level or a possible gain shift as unverified. Do not claim field accuracy or lender acceptance from this study.

## 5 · Release checks

All 203 automated tests passed, including 13 new measurement tests. The mobile browser test exercised the Savings page, printable report and CSV. The full rerun also included 1,440 shorter alignment cases, 5,760 full power-only cases, 120,000 confirmation decisions, 1,360 selected energy replays, power-only alternatives, commissioning, vibration, compressor controls, duration studies, individual factory traces, battery and impact calculations.

All 1,080 factory totals matched the preceding release. The 360 controls recorded no actions or credit. In the 720 active cases there were still 88 over-credited factories and 13 above 1%. Excess remained 1,027.65 kWh and shortfall 26,621.78 kWh. The 90th percentile absolute error was 3.063%. All 720 were within 10%. No factory order used the matched production fit because the standard blower has an output-independent load. Those runs check for regressions. The separate production and stress studies exercise the new rules.

The software handoff includes code, site configuration, firmware sources, tests, synthetic results, archived comparisons and logs. No board was flashed, site data collected, repository pushed, hosted service deployed or hackathon submission edited.

[Commands](SOFTWARE_VERIFICATION.md) · [Frozen comparison inputs](verification/uncertainty/README.md) · [Automated tests](verification/unittest.txt) · [Independent arithmetic checks](verification/check_results.txt) · [Mobile browser](verification/browser_final.txt) · [All active factories](../sims/results/paired.csv)
