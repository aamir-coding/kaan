# Compressor estimates and operator alerts

**18 December 2026 · Simulated inputs · 72 automated tests passed, zero skipped**

Across 240 active runs the mean absolute error in **combined compressor savings** fell from **79.6 to 40.9 kWh** per 28 days. The whole motor ledger's 90th-percentile absolute percentage error fell from **6.57% to 3.52%**. Simultaneous switch-off events generated **83.6% fewer operator cards**. The simulation preserves every motor event and holds staff behavior and production constant.

## Compressor estimation

The lead machine can approach full load while a smaller trim compressor remains off. Once the lead machine reaches capacity, the second machine incurs a fixed running load as well as the additional load needed for air delivery. An hourly straight-line regression smooths away that step. Comparing only break power misses the same effect. Changes in production make both errors more pronounced.

I replayed the old estimator on the six earlier misses. At the end of the evaluation, its 1.5× ceiling was binding in **none** of the six. For seed 2038 in the conservative scenario, the regression predicted only 23.1 kWh of production savings. Its lower bound supplied 196.8 kWh. Changing the ceiling alone would leave that result unchanged. See [original estimator traces](verification/original_leak_estimates.json).

The new calculation uses the two meters and shift calendar. The gateway learns how much power the lead unit draws when the trim unit runs. It requires evidence of both operating states, multiple days of observed staging and a plausible trim load. It normalizes break power by measured full-load power when available, then compares recent break readings with the pre-repair period. For each running minute it adds the estimated drop back to observed demand. Only production minutes that cross the estimated lead limit with the trim unit off qualify for additional fixed-load credit. The estimate excludes pre-confirmation minutes, stopped equipment, incomplete days and unavailable capacity. Evidence includes both meters, the estimated variable and fixed contributions, and the number of qualifying minutes.

For sites with insufficient staging evidence, the older aggregate comparison remains available. The two-meter estimate assumes lead/trim operation, comparable incremental efficiency and stable pressure and break demand. Rotating leads, changing pressure or variable-speed drives need separate validation. No live air flow or pressure was measured.

## Negative controls

All 120 end-to-end no-action runs had no staff actions, ledger rows, monetary credits or energy savings. A separate stress test deliberately reported a repair without changing the leak. The first estimator incorrectly credited 7 of 960 eligible days. A 1% minimum change in lead full-load input plus a robust baseline-noise threshold still allowed one false credit across 1,920 days. The final rule takes the higher of 1% and three robust standard deviations. A change below twice that threshold must also exceed the threshold on the preceding eligible day. The first marginal day is never backfilled. The new floor and confirmation requirement were selected after examining stress-test results. All of these cutoffs are design assumptions to validate.

**Final stress result** was 0 false-credit days out of 2,880 eligible days across 120 estimator-only trials, including 40 additional seeds (6000–6039). Small genuine repairs can be under-credited. See [initial](verification/no_change_initial.json), [threshold only](verification/no_change_floor_only.json) and [final](../sims/results/compressor_no_change.json) results.

## Operator workload

The baseline raised a separate event for each motor during six scheduled breaks per workday and at shift close. The gateway now groups noncritical idle events with the same cause and detection minute. It keeps different minutes, different rules and health alerts separate. Critical alerts come first. The checklist ranks motors by estimated cost and keeps each motor's instructions, confirmation, evidence and ledger entry independent. There is no bulk confirmation.

The median over 28 days was **977.5 motor events and 160.5 switch-off cards**, equivalent to 34.9 and 5.7 per calendar day. Across active runs the totals were 234,560 events and 38,582 cards. This measures operator work items. It does not establish a reduction in SMS messages, individual switches or staff visits. Raw events and the existing SMS limits are preserved. A mobile Chrome check verified that three simultaneous events appeared in one checklist, a single tap confirmed only the selected motor, and the Hindi floor view displayed one grouped card.

## Paired results

Each row below represents 40 matched scenarios. Each factory runs 14 baseline days, 28 evaluation days and a settlement day. The old release and the revision use identical random seeds and actions. Two cohorts were used in the previous audit. Seeds 3000–3039 were added for this comparison. These are synthetic scenarios from the same simulator. The additional cohort tests generalization to new random draws within that model.

| Seeds | Scenario | Energy per unit reduction | Compressor MAE, kWh before → after | Ledger P90 before → after | Within 10% now | Worst error now |
|---|---|---:|---:|---:|---:|---:|
| 1000–1039 | Conservative | 3.23% | 60.3 → 24.2 | 6.96% → 3.22% | 40/40 | 7.52% |
| 1000–1039 | Moderate | 6.14% | 105.0 → 58.6 | 6.37% → 3.43% | 40/40 | 4.73% |
| 2000–2039 | Conservative | 3.13% | 56.3 → 26.7 | 8.12% → 3.74% | 40/40 | 7.55% |
| 2000–2039 | Moderate | 5.94% | 101.9 → 57.8 | 5.52% → 3.25% | 40/40 | 5.56% |
| 3000–3039 | Conservative | 3.22% | 60.3 → 25.5 | 7.28% → 3.53% | 40/40 | 6.44% |
| 3000–3039 | Moderate | 6.01% | 94.0 → 52.5 | 5.18% → 4.02% | 40/40 | 4.70% |

MAE is mean absolute error in kWh over 28 days for both compressors together, including compressor switch-offs. Ledger error is the absolute difference between ledger and simulated savings divided by simulated savings across all metered motors. Energy per unit reduction is the median versus the paired no-action factory. The 40% and 75% switch-off scenarios also include different leak reductions and an alignment repair.

- Compressor error improved in **172/240** active cases. The remaining mean signed compressor error is **-37.6 kWh**, so there is still systematic bias.
- **240/240** active ledger results were within 10% compared with **233/240** previously. The ledger over-credited 58 runs versus 48 previously. Maximum over-credit was 5.02%. These are estimates of avoided consumption.
- The fresh cohort's ledger P90 was 6.19% before and 3.90% after. Its compressor MAE fell from 77.2 to 39.0 kWh.
- Seed 2038 conservative moved from -16.47% to -7.55% signed ledger error.

### Overlapping repair estimates

Another error became visible when compressor underestimation fell. In the conservative run for seed 2024, a B1 alignment fix and a general repair both credited a reduction on the same meter. Together the two credits amounted to about 344 kWh. Signed ledger error in this case was +8.50% in the original release and +11.83% after the compressor change alone. The revised engine keeps both actions and attributes only the additional drop beyond any already credited on that motor that day. This reduces overlapping credits in 2 active cases. For seed 2024 conservative it removed 169.40 kWh. The final ledger error for that case was +1.16%. See the [intermediate replay before overlap correction](verification/seed2024_by_mode.json).

## Reproduction

Run the commands in [software verification](SOFTWARE_VERIFICATION.md). The original software archive SHA-256 was 2deee307b843de62c0a4f51b069bc7b705f45fc37bc003d6f7df700c08ea7d01. Before-change metrics for all three cohorts are retained in [before.csv](verification/before.csv). The comparison checks identical energy, output ratios, staff actions, acknowledgements, counts and non-repair credits. It reconstructs the previous compressor subtotal by substituting the original leak credit and leaving the unchanged switch-off credits in place.

[Paired factory results](../sims/results/paired.csv) · [Aggregate comparison](../sims/results/paired.json) · [Test log](verification/unittest.txt) · [Browser check](verification/browser.txt) · [Independent numerical checks](verification/check_results.txt)

For a pilot, record simultaneous lead and trim kW, compressor states, header pressure, air flow, production counts and timestamps for verified repairs. Track time spent per checklist, response rates and missed high-priority events. The software runs do not establish field accuracy, usability or safety.
