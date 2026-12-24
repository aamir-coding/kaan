# Frozen comparison inputs

These records come from `KAAN_Correlated_Noise_and_Repairs.zip` with SHA-256 `fdbf364d2bbb51cb76a56e224658b71adad873393a896ec2964950c533c71515`. Keep them fixed when rerunning the current gateway. The [main instructions](../../SOFTWARE_VERIFICATION.md) use these files directly. The prior software archive is needed only to regenerate the reference.

## Source of each table

- `paired.csv`, `alignment_window.json`, `noise_repairs.csv`, `noise_holdout_repairs.csv` and `screen_replays.csv` are copies of the archived files from `sims/results`. In these historical noise tables, `previous_kwh` is the earlier comparator used to identify the 1,898.16 kWh. The archived `credit_kwh` is the baseline for the current release.
- `factory.csv` projects each archived factory record onto the columns of its earlier factory baseline. The nine simulation JSONs provide 1,080 rows. Missing cause subtotals come from `by_cause`, defaulting to zero.
- `repairs.csv` comes from the archived alignment sensitivity, holdout, fresh and small studies. The archived reference-enabled amount is actual kWh plus the third signed error in each recorded triple.
- The three production baselines were generated with the archived gateway and the new input generators. The gateway files in the extracted reference were left unchanged. The earlier production comparison, retained in [the subsequent archive](../uncertainty/), contains a copy of the archived payment in `previous_kwh`.

## Regenerating production baselines for comparison

Verify the previous archive digest, extract it in a separate folder and copy only `sims/check_production_repairs.py` and `sims/trace_production.py` from this release into its `sims` directory. From the extracted archive root, run these commands. They write three files in that root so the frozen files here stay untouched.

```sh
python -c "from sims.check_production_repairs import run,write,Path; write(Path('production_baseline.csv'),run())"
python -c "from sims.check_production_repairs import run,write,Path; write(Path('production_holdout_baseline.csv'),run(20000))"
python -c "from sims.trace_production import trace,write,Path; write(Path('production_shocks_baseline.csv'),trace(Path('sims/results/screen_replays.csv'))[1])"
```

Check row identity, true energy and archived credits before comparing aggregate results. The present release checks matched keys and per-case excess in `tools/check_results.py`. An earlier screen that appears in both sets is a regression test.
