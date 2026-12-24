# Phase 2 · baseline review

On 18 December 2026 we checked the team handoff against the Phase 2 claims. This folder preserves selected measurements from that **earlier** code. The source fingerprint list identifies the reviewed input. The handoff carried no Git metadata. There is no inferred commit history before this review.

| Reproduction | Why it mattered | Regression required |
|---|---|---|
| A 6 kW motor stopped for one minute, then restarted. The original estimate was 0.90 kWh. | Booking the entire break early overstated the observation by 0.80 kWh. | Stop credit at restart or missing data. A single minute supports 0.10 kWh. |
| A blank name was enough to acknowledge. | Operator attribution was unreliable. | Reject blank names and duplicate acknowledgements. |
| A zero-adoption run still moved a pump. | A monetary credit survived in the control. | Check commands, kWh, money and row counts independently. |
| Dropping the final row left a self-consistent chain. | An internal check alone cannot show that the export is complete. | Compare row count and final hash to a separately retained report. |
| A feature score and a sustained alert use different denominators. | The slide's 88% figure did not describe a three-hit gateway decision. | Replay quantised packets and report both counts. |

See [observations](observations.md), [scenarios](scenarios.csv) and the [input fingerprints](source_sha256.txt). These simulations provide context for the changes. They are superseded as performance estimates. The submission review also flagged an empty code link, outdated slides and unsupported claims about field performance, financial eligibility and measured sensor accuracy.
