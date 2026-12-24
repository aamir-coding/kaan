# Measurement uncertainty reference data

All reference results come from `KAAN_Production_Matched_Repairs.zip`, SHA-256 `155b2ee097f114487620b2de02a2c48ccddff1547e98444a41863a1e4cf517be`. Regenerating the current study uses the CSVs in this folder and the [standard commands](../../SOFTWARE_VERIFICATION.md). Only the optional step of rebuilding these reference files needs the archived application.

- `production_repairs.csv`, `production_holdout_repairs.csv`, `production_shocks.csv`, `paired.csv` and `correlated_attribution.csv` are unchanged copies from the prior archive's `sims/results`. Compare the current credit to the **credit_kwh** column in this folder. An older `previous_kwh` column refers to the preceding comparison.
- The factory totals, shorter repair cases and power-only histories remain identical to the files in [the earlier reference folder](../matched/). The current checker compares individual amounts and confirms the original historical attribution.
- `stress.csv`, `stress_holdout.csv` and `drift.csv` were generated against the archived gateway with the new study drivers. To regenerate them, extract the archive separately and copy `sims/check_uncertainty.py` and `sims/measurement_diagnostics.py` from the current release into that copy's `sims` folder. Keep its gateway and site code unchanged. From that copy's root run the following commands.

```sh
python -m sims.check_uncertainty --record stress.csv
python -m sims.check_uncertainty --holdout --record stress_holdout.csv
python -m sims.measurement_diagnostics --record drift.csv
```

The stress tables cover every case capable of payment under either method. At each output level the lowest baseline power must exceed every subsequent reading, a necessary condition in both implementations. Other cases contribute zero credit and remain in the denominator and true-energy sums. The stress harness passes newest-first baseline samples, just as the gateway does. Its equivalence check is in `tests/test_measurement.py`. The drift table uses the archived gateway's unadjusted amount as its comparator because the earlier release lacks the setting.
