# Compressor estimates and operator alerts

**18 December 2026 · Earlier engineering findings**

The [pooled table](FACTORY_RESULTS.md) contains the current factory results. This note documents the earlier changes to compressor staging and operator checklists. The original three sets of factory seeds are the basis for the operator counts below.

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

### Overlapping repair estimates

Another error became visible when compressor underestimation fell. In the conservative run for seed 2024, a B1 alignment fix and a general repair both credited a reduction on the same meter. Together the two credits amounted to about 344 kWh. Signed ledger error in this case was +8.50% in the original release and +11.83% after the compressor change alone. The revised engine keeps both actions and attributes only the additional drop beyond any already credited on that motor that day. This reduces overlapping credits in 2 active cases. For seed 2024 conservative it removed 169.40 kWh. The final ledger error for that case was +1.16%. See the [intermediate replay before overlap correction](verification/seed2024_by_mode.json).

## Reproduction

See the [current paired study](CREDIT_AUDIT.md) and [reproduction steps](SOFTWARE_VERIFICATION.md). The historical figures above describe the preceding release.

For a pilot, record simultaneous lead and trim kW, compressor states, header pressure, air flow, production counts and timestamps for verified repairs. Track time spent per checklist, response rates and missed high-priority events. The software runs do not establish field accuracy, usability or safety.
