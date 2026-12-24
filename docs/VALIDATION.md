# Pre-bench validation · 24 December 2026

This record separates the checks repeated during consolidation from the earlier full studies. No hardware was available to the validation process.

| Check | Result | Scope |
|---|---|---|
| Software imports | 13 of 13 source ZIPs matched their saved SHA-256 digests | Final software ZIP contained 309 files identical to the corresponding working files. Later repository documentation and tools are tracked separately. |
| Gateway | 228 tests passed | Python 3.13.17, NumPy 2.5.5, SciPy 1.18.1 on Windows. Includes GCC C DSP comparisons and G++ stub checks for the industrial sketches. |
| Dashboard | 17 images regenerated and inspected | Chrome, [simulated site gallery](../submission/screenshots/). |
| FAN1 | 21 station tests and 10 earlier logger tests passed | pySerial 3.5, generated inputs, mock USB and negative cases. No live serial device. |
| Browser exercise | Rehearsal and replay each produced 0.12000 Wh used, 0.24000 Wh estimated | Synthetic 120 mA at 12 V. The original mock USB exercise also checked inspection, D acknowledgement, 960 samples and disconnection. |
| Firmware | [FAN1 compiled](../bench/verification/compile.txt), four local image hashes checked | Arduino-ESP32 2.0.17. The source loader is untested on a physical device. |
| Saved results | Numerical checker passed. 720 signed totals matched paired rows. All 360 controls were clean. | [Pooled and per-cohort results](FACTORY_RESULTS.md). A consistency check cannot validate simulator assumptions. |
| Controlled reference | Both check modes completed | Recomputed the controlled comparison, screened 414,000 synthetic histories, reconciled 21,286 candidate settlements and checked shared-load substitution. [Study](REFERENCE_INVESTIGATION.md) |

[Gateway tests](verification/consolidation/gateway.txt) · [Station tests](verification/consolidation/station.txt) · [Saved calculations](verification/consolidation/results.txt) · [Reference checks](verification/consolidation/reference.txt) · [Shared-load replay](verification/consolidation/shared.txt)

## Reproduce

Install the two dependency files in the [quick start](../README.md). Use GCC and G++ on PATH. Run `python tools/verify_release.py` from the root for the three test suites, source link checks, saved result checks and gallery validation. Add `--reference` to recompute both reference studies. The aggregator builds the ignored gallery ZIP. The automated tests use temporary files and mock input. The command does not program any board.

The checks above reuse previously generated factory and vibration datasets. They do not constitute a fresh end-to-end run of every simulation. [Full regeneration instructions](SOFTWARE_VERIFICATION.md#reproduce-and-inspect) and [historical checkpoints](HISTORY.md) preserve the distinction. The independently retained before-tables are inputs for comparisons. Do not regenerate them using the candidate being evaluated.

The first local run encountered Windows temporary-volume replacement errors in 14 checkpoint tests. A writable temporary directory on a normal local volume resolved the issue, without changing the tests or gateway. On Windows, use a writable local path for TEMP and TMP if the default temporary volume cannot perform atomic replacement.

## Next acceptance decision

Record the actual module, firmware revision, meter range and uncertainty. Complete the [hardware record](../hardware/acceptance.md) and review all three trial folders. A cancelled, missing or faulty record has no valid estimate. Before submitting measured values, review their unit, sample count, clock, evidence source and comparison boundary. Retain both positive and zero-credit controls.
