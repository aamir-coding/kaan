# Reference release and reproduction

The comparison archive is `KAAN_Measurement_Uncertainty.zip`. Its SHA-256 is `1a006e5cef527ad42ed27513f94490752f3078fce7c53fb746918f18bcf8566f`. The [current commands](../../SOFTWARE_VERIFICATION.md) read these files without requiring the preceding software package.

The original two stress candidate tables, production trials, selected shock histories, meter drift, historical diagnostics and paired factory rows were copied from the archived results. Their credit columns are the references for this release. The unchanged power-only and factory studies also use the previously frozen records in [matched](../matched/). The previous release's own comparison is in [uncertainty](../uncertainty/).

The three new references, `uncertainty_stress_fresh.csv`, `history.csv` and `extended.csv`, use new study inputs on the archived gateway. To regenerate them, verify the checksum, extract the archive separately and copy only the current `sims/check_uncertainty.py`, `sims/check_repair_history.py` and `sims/extend_repairs.py` into the extracted `sims` directory. Run the commands below from that separate root.

```sh
python -m sims.check_uncertainty --fresh --record uncertainty_stress_fresh.csv
python -m sims.check_repair_history --record history.csv
python -m sims.extend_repairs --record extended.csv
```

The fresh stress histories use seed 20270103. Seeds 20261224 and 20261225 were examined during development. Independent longer histories use 31000–31159. The extensions retain the original readings and use new draws from the conditional Gaussian process on both sides. Report extensions separately. They have a different horizon and use a selected set of cases.

The numerical checker matches identity and energy truth before evaluating per-order excess, the original changes, short and deferred amounts, and absence of false payments in the stress sets. The unit tests cover ledger integrity, timing, late duplicate protection, original interval dates, missing data, drift, and restart. The screen deliberately exercises only production-sensitive settlement. The full factory reruns confirm that this branch is inactive for the standard factory blower.
