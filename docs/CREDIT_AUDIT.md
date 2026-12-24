# KAAN savings ledger audit

**18 December 2026 · Matched simulation results · 28 days per case**

For the same 240 active scenarios, the number of ledgers above simulated savings changed from **58 → 35**. The combined compressor estimate's mean signed error changed from **-37.56 → -3.26 kWh**. The gateway estimates what would have happened without an intervention. A named confirmation, meter evidence and an intact hash chain cannot establish that counterfactual.

## Results against the previous release

Each cell shows the previous release followed by the revised gateway. Positive error means excess credit. Every positive difference counts, including values below 1%. Errors in percent use actual simulated savings as their denominator. The 160 no-action controls have zero savings and are checked separately.

| Measure | Original 240 | Fresh 80 | All 320 |
|---|---:|---:|---:|
| Ledger above simulated savings | 58 → 35 | 25 → 19 | 83 → 54 |
| Ledger above by more than 1% | 28 → 6 | 19 → 9 | 47 → 15 |
| Ledger above by more than 2% | 11 → 3 | 11 → 4 | 22 → 7 |
| Total excess in positive cases, kWh | 1565.8 → 585.5 | 1162.3 → 522.1 | 2728.2 → 1107.7 |
| Maximum over-credit | 5.02% → 2.82% | 7.17% → 3.84% | 7.17% → 3.84% |
| Median signed ledger error | -1.46% → -1.37% | -1.54% → -1.42% | -1.49% → -1.38% |
| Mean signed ledger error | -1.32% → -1.47% | -0.93% → -1.42% | -1.22% → -1.46% |
| Median absolute ledger error | 1.79% → 1.45% | 2.17% → 1.65% | 1.90% → 1.48% |
| 90th percentile absolute ledger error | 3.52% → 3.34% | 4.23% → 3.92% | 3.81% → 3.62% |
| Worst absolute ledger error | 7.55% → 9.36% | 7.17% → 6.63% | 7.55% → 9.36% |
| Mean absolute ledger error, kWh | 51.7 → 41.8 | 60.6 → 49.2 | 53.9 → 43.7 |
| Within ±10% | 240 → 240 | 80 → 80 | 320 → 320 |
| Mean compressor error, kWh | -37.56 → -3.26 | -29.54 → 0.60 | -35.56 → -2.30 |
| Mean absolute compressor error, kWh | 40.89 → 13.06 | 38.27 → 18.94 | 40.24 → 14.53 |
| Compressor subtotal above truth | 33 → 111 | 22 → 45 | 55 → 156 |

Of the original 58 positive cases, 36 moved to zero or below and 22 stayed positive. Another 13 previously nonpositive cases moved above zero. The after-shift component alone accounted for an average 28.85 kWh of the original 27.00 kWh net excess. Other sources partly offset one another. Across all 240, the after-shift and alignment allowances moved more of the remaining shortfall into those categories. The compressor absolute error decreased in 194 of 240 cases. Removing the downward bias can increase the count of small positive compressor errors. Check magnitude as well as direction.

### Where the original 58 came from

In 51 of the 58 cases the rest of the ledger exceeded the non-compressor saving. On average it was 35.8 kWh high while the compressor subtotal was 8.8 kWh low. The table separates the sources. A near-zero average can conceal large errors in both directions.

| Component | Mean error in the same 58 (kWh) | Mean error in all original 240 (kWh) | Mean absolute error in all original 240 (kWh) |
|---|---:|---:|---:|
| After-shift stops | 28.85 → -1.88 | 4.62 → -17.69 | 25.30 → 25.36 |
| Alignment alone | 6.92 → -9.27 | -5.73 → -16.15 | 17.82 → 19.58 |
| Break stops | 0.02 → 0.02 | 0.01 → 0.01 | 0.07 → 0.07 |
| Both compressors | -8.83 → 5.78 | -37.56 → -3.26 | 40.89 → 13.06 |

For diagnostic attribution the simulator first repairs the blower in a replay with no switch-offs, then measures the avoided break and after-shift use at that repaired load. The compressor subtotal includes both meters, leak repairs and compressor stops. Other utilities and separate maintenance credits are outside these columns. Only the simulator sees the matched no-action trajectories.

### Compressor bias

The old ledger estimated leak savings on running minutes. When the lead compressor was also switched off overnight it credited the lower **post-repair** draw, losing the difference from the original draw on the stopped interval. A second gap occurred when the compressor ran past midnight into a day with no scheduled breaks.

In a [diagnostic replay](verification/compressor_isolation.csv) of the previous compressor model, removing overnight switch-offs reduced the average shortfall from 37.56 to 11.30 kWh. Of the remaining shortfall, 7.17 kWh occurred in scheduled shutdowns, 3.88 during production and 0.26 during breaks. The replay isolates the interaction. That difference depends on the switching schedule.

- A confirmed lead-only stop can use a combined reference. Add at most the same day's corroborated leak reduction to the observed power and cap that increase at the historical low-demand level. The row preserves the measured draw, adjusted reference, repair ID and additional kWh. If the trim meter is silent or running, the additional credit is disabled. Off minutes receive no running credit.
- A lead-only run continuing into a scheduled rest day can use the preceding day's evidence up to the next morning. The first stop, trim start or return to the pre-repair power limit ends the interval. Incomplete compressor days are excluded. A missed break on a workday cannot trigger continuation.
- A smaller risk comes from changing air use during breaks. When production data support a repeatable relationship, compare at the median pre-repair output. Require at least seven daily profiles, an output span of at least 5% of the median, correlation of at least 0.8 and at least 0.7 after omitting any one day. Clamp output to the observed range. With insufficient evidence use the unadjusted comparison. These are design assumptions.

The original 240 scenarios gained a mean 30.54 kWh from the combined stop reference and 2.23 kWh from continuation. The mean change to remaining running credit was +1.52 kWh. Production adjustment can move this credit in either direction. The [paired comparison](../sims/compare_release.py) reconciles the net adjustment against saved totals.

### After-shift and maintenance estimates

Long after-shift runs could dominate small samples. The estimate now uses commissioning data and up to 28 days of subsequently completed natural runs. Interventions, open acknowledgement windows, missing readings and calendar cutoffs do not supply examples of natural stops. When a motor has fewer than 20 examples, pool across the site. Given elapsed run time, require three longer observations to estimate the remaining mean when history is established. Subtract one estimated standard error and floor at zero. With fewer than three total examples the commissioning default is 45 minutes including elapsed time. An earlier restart, meter gap or production boundary still ends credit.

For a loaded-power repair, compare daily means over up to 14 valid days on each side, using up to three before days for a newly detected excess draw. Require two pre-fix days and a current eligible day. Subtract one estimated standard error of the baseline mean and limit equivalent hours by observed running time and energy at the post-repair load. Overlapping maintenance measures still share a single metered drop. Existing saved measures without daily history retain their old calculation. No previous signed rows are changed.

An initial trial charged uncertainty on both the pre- and post-repair means. This compounded the downward error. For seed 2038 conservative it produced −10.43%, compared with −7.55% previously and -9.36% in the final run. In the final 2038 run the ledger missed 176.61 kWh of 1,887.45 kWh. The compressor accounted for 99.77 kWh of the shortfall, after-shift stops for 52.17 kWh and alignment for 24.34 kWh. The production adjustment contributed zero in this case. The final policy reserves for baseline uncertainty and uses the actual metered energy in the exposure calculation. These allowances are reporting choices. They are neither confidence bounds nor guarantees against excess credit.

## Results by cohort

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

The absolute P90 rose in these groups — 1000 conservative (3.22% → 3.36%), 3000 conservative (3.53% → 4.05%). Group labels use the starting seed. The overall result therefore does not imply uniform gains. Individual absolute ledger error grew in 91 of the original 240 cases.

SEC is energy per unit of output. Both scenarios include repair actions. The conservative and moderate cases respectively assume 40% and 75% switch-off adoption and different leak reductions. Production is unchanged by design. A seed appears in both active cases and one no-action control. The two active cases are related, so 320 runs represent 160 simulated factories. The last 40 seeds, 7000–7039, were reserved for evaluation. They use the same plant model as the earlier factories.

## Largest remaining positive ledger errors

| Seed | Scenario | Ledger error | Total kWh error | Compressor | After shift | Alignment |
|---|---|---:|---:|---:|---:|---:|
| 7001 | conservative | +3.84% | +71.1 | +42.9 | +13.7 | +14.5 |
| 7015 | moderate | +3.46% | +91.7 | +15.2 | +94.8 | -18.3 |
| 2012 | conservative | +2.82% | +40.3 | +5.7 | +19.8 | +15.1 |
| 3023 | conservative | +2.51% | +41.1 | -2.0 | +16.2 | +26.9 |
| 7029 | conservative | +2.23% | +41.4 | +50.7 | -13.8 | +4.3 |

Do not market the ledger as guaranteed savings. An upcoming stop time is unobservable after intervention. Changes in air demand, pressure, material and duty cycle may mimic repairs. A pilot should record both compressor meters, header pressure, air flow, output and maintenance timestamps. Compare stage transitions and operating shifts under similar conditions. Retain independent meter records for review.

## Evidence

The previous software archive SHA-256 is b4b23b1b66e973f0e96095d77e1d29a9b30bf5806e7eeb02ffffe56f59226a47. The first three cohorts use archived results. The fresh cohort was also run through that unmodified release. The comparison checks energy, compressor truth, output ratio, action and acknowledgement counts, idle events and checklists. All 160 no-action cases had zero credits and no actions. Separately, a reported leak repair with no actual change earned zero on 2,880 eligible days both with and without production data. These are two passes over the same 120 simulated sites.

[Reproduction and complete test results](SOFTWARE_VERIFICATION.md) · [Frozen comparison inputs](verification/before.csv) · [Each matched case](../sims/results/paired.csv) · [Grouped statistics](../sims/results/paired.json) · [Numerical checks](verification/check_results.txt)
