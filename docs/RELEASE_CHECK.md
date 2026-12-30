# Phase 2 evidence check · 30 December 2026

The automated suites passed in an isolated copy of the working tree based on `9062db8`. Windows used Python 3.13.17, NumPy 2.5.5, SciPy 1.18.1, pySerial 3.5 and MinGW GCC/G++ 14.2.0. The test process used a writable local temporary directory. It did not need an attached board.

| Suite | Passed | Scope |
|---|---:|---|
| [Gateway and simulation tests](../tests/) | 228 | Includes C feature comparison and host syntax checks with stand-in headers for the industrial sketches. |
| [FAN1 station](../bench/test_station.py) | 23 | Station behaviour, trial decisions, serial fixtures, replay and rejection of inconsistent evidence. |
| [Diagnostics](../bench/test_diagnostics.py) | 7 | Diagnostic processing with test inputs. |
| [Earlier logger](../bench/legacy/test_bench.py) | 10 | Separate regression suite for the earlier recording format. |
| **All four suites** | **268** | No skips in the compiler-enabled run. |

The first run had no host compilers on PATH. Both skipped firmware checks subsequently passed individually and in the complete four-suite rerun. Both reference checks also passed. They are additional analyses and are excluded from the 268.

## What was recalculated

- [Saved result checks](../tools/check_results.py) reconciled the recorded simulation summaries and comparison data. The [pooled report](FACTORY_RESULTS.md) matched the 720 intervention cases and 360 controls. The simulation inputs, including the assumed decision probabilities, remain synthetic.
- The [controlled reference](REFERENCE_INVESTIGATION.md) and shared-load checks recomputed simulated comparisons. A second meter can follow the same unobserved load change. These checks do not certify a real repair.
- The [physical session replay](../bench/report_session.py) read the three saved trials. Its parsed output equalled the complete [session JSON](../hardware/sessions/2026-12-29-evening/report.json). The [web data check](../tools/build_fan1_web.py) also matched the displayed series to all three replays. Over the first 900 seconds per run, the observed difference was 0.324286766 Wh and the estimate was 0.323732 Wh. No independent meter was present. The other two runs earned zero credit.
- The release tool checked local documentation links and packaged the existing 17-image simulation gallery. This step does not capture the current interface or prepare the separate competition uploads.
- Separate [dashboard](../tools/check_dashboard.py) and [repair workflow](../tools/check_repair_browser.py) checks passed in isolated Chrome sessions. These exercised the guided tour, error recovery, mobile routes, FAN1 replay, printable reports, production-matched repair reviews and exports. The tour in English, Hindi and Tamil issued zero write requests. The browser checks used simulated sites and the saved fan series.

## Reproduce

Follow [installation](../README.md#run-the-factory) in a disposable checkout. Put GCC and G++ on PATH and check the output for skipped tests.

```sh
python tools/verify_release.py --reference
python tools/build_fan1_web.py --check
python bench/report_session.py hardware/sessions/2026-12-29-evening/left hardware/sessions/2026-12-29-evening/both hardware/sessions/2026-12-29-evening/stop
```

With Playwright and Chrome installed, run the two additional browser checks from the same directory.

```sh
python tools/check_dashboard.py
python tools/check_repair_browser.py
```

This check reused the archived factory and bearing runs. See [regeneration instructions](SOFTWARE_VERIFICATION.md#reproduce-and-inspect) for full experiment runs and the [earlier validation](VALIDATION.md) for the pre-bench snapshot. The independent FAN1 measurement, startup diagnosis, ten-cycle check, industrial builds, site trial and EcoStruxure test remain open.
