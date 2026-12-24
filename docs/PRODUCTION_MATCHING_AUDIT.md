# KAAN · Production matching and missed repair savings

**20 December 2026 | Earlier software comparison | Synthetic inputs only**

Read the [measurement uncertainty audit](MEASUREMENT_UNCERTAINTY.md) for the subsequent study and the [persistent noise audit](PERSISTENT_NOISE_AUDIT.md) for the current calculation. The production tables below are frozen copies. The shared verification logs now describe the updated software.

## Decision

Use the new alignment check where a motor's power demonstrably follows line output. It stops an output decline from being mistaken for a repair and can identify a small saving even when a busier line raises raw kW. Keep the existing persistence check on power-only histories.

**The historical 1,898.16 kWh increase in missed savings remains.** The old recordings contain no counter data. The revised gateway gave the same answer for every original power-only replay. Releasing more credit on those readings alone would require evidence we could not establish safely. Two alternative rules admitted ineffective work orders.

In a **separate** 5,200-case comparison with production counts, total missed savings fell by **10,737.29 kWh**, from 115,259.09 to 104,521.80 kWh. No individual case gained excess credit. All 1,600 ineffective repairs received zero, compared with 780 false payments before. Most of the benefit came from stable loads. At 1% residual noise the new method verified only **one of 1,440 genuine repairs**. Treat the remainder as unverified, even though the simulator knows they saved energy.

These are sums over repeated synthetic work orders. They do not measure annual factory savings, model accuracy on a real plant or the financial value of deploying KAAN.

## 1 · Reconstructing the 1,898.16 kWh

The large study screened 10,000 histories at each of six effect sizes and two correlations. It replayed 1,360 selected histories through the gateway to measure changes in energy. That subset includes all possible changes under the two earlier rules and the historical ineffective acceptances. It is unsuitable for estimating a population-average error. Each history supplies 18 pre-repair and 20 post-repair loaded-power averages at 14 hours per day.

The earlier comparison added a persistence check. With lag-one correlation 0.5, low readings cluster together. An early drop can pass a four-standard-error test and then disappear as readings return toward their usual level. Positive correlation also reduces the number of independent observations. A genuine small change and a transient dip are difficult to distinguish.

| True reduction | Fewer kWh credited, cases | Left at zero | Net change in missed kWh | Change in excess kWh |
|---|---:|---:|---:|---:|
| 0% | 19 | 17 | 0.00 | −435.29 |
| 0.5% | 36 | 34 | +759.48 | −130.67 |
| 1.0% | 31 | 27 | +767.54 | −13.03 |
| 1.5% | 12 | 11 | +371.13 | −0.38 |
| **Total** | **98** | **89** | **+1,898.16** | **−579.37** |

Totals use unrounded values. Individual rows may differ by 0.01 kWh when added. For each order, missed kWh equals the positive part of truth minus credit. Excess equals the positive part of credit minus truth. A reduction in a previously inflated payment can affect both quantities.

- **79 genuine repairs** received less. Of these, 72 fell to zero and seven retained a partial payment. At expiry 73 failed the overall 2.5-standard-error test. Six passed the full-period contrast but failed a half-window mean or median check. The gross shortfall increase was 1,900.52 kWh.
- **Three other genuine repairs** gained 2.37 kWh in total from limited-credit reconciliation. The net change was 1,898.1558 kWh. Neither the 3.5% nor the 5.5% cases contributed.
- **19 ineffective repairs** lost 435.29 kWh of false credit. The earlier screen reduced ineffective confirmations from 446 to 429 per 10,000 at correlation 0.5. The remaining false confirmations still matter.

[101 order-level changes](../sims/results/correlated_attribution.csv) · [Selected replays](../sims/results/screen_replays.csv) · [Earlier persistence study](CREDIT_AUDIT.md)

### Why the old cases were left unchanged

The history generator supplies loaded kW, loaded minutes, on-time and energy. A 14-hour day tells us how long a motor ran. It tells us nothing about output per minute. The original study supplied no production messages, speed, product mix or independent maintenance outcome. The regular factory twin's B1 blower is also modeled as output-independent. We never inferred output from the power being verified.

Two non-posting tests reconsidered expired orders that had an early strong signal. The first relaxed the final threshold to two standard errors while requiring four favorable five-day blocks. It admitted five additional genuine orders in the original correlated cohort. The second used 14 fresh days, two weekly comparisons and a correlation-adjusted uncertainty allowance. It admitted two. Across nine null screens of 10,000 cases each, the alternatives admitted **two and three additional ineffective orders**, respectively. The samples share random inputs. These are counts of decision changes, with no new ledger amounts. Both rules were rejected.

[Alternative decisions and indices](../sims/results/power_only_alternatives.json) · [Reproduction code](../sims/review_power_only.py)

## 2 · What changed in the gateway

The root problem with raw kW is confounding. Even an unchanged motor draws less power when a line slows. Conversely, an efficient motor can draw more after a repair if production rises. A proportional limit alone left small false payments, so an eligible motor now has one matched verification path.

1. **Join observations.** Match hourly counts to the same production minutes as the meter. Require positive finite counts on one line, no duplicate or missing production hours, at least 120 minutes and a motor running throughout production. Incomplete meter days are excluded. Loaded power is energy during production divided by loaded hours. The rate is counted units per production minute.
2. **Freeze the baseline at the work order.** Look back up to 20 days. Require 14 or more complete points, a rate span of at least 10% of its mean, positive slope, an explained fraction of at least 85% and agreement of the two half-window slopes within 25% of the full fit. Apply the range and fit checks to both halves. Reject an implausible slope that implies a deeply negative no-load intercept. A clear response on at least seven valid points with inadequate replication blocks raw credit. Absent usable evidence of sensitivity, the existing power-only screen remains in use. It can still be confounded by unobserved duty changes.
3. **Require repeated operation.** Wait for 20 eligible post-work days. Require at least two exact daily output rates spanning at least 10% of the baseline mean. Each follow-up rate must have at least four observations on each side and occur in both halves of each period. A missing counter day, different line, unsupported rate or overlapping same-motor power intervention prevents release. A missing meter day is skipped. Unconfirmed claims expire without payment. A gap can therefore delay or prevent credit.
4. **Bound the amount.** At each rate use the lowest pre-repair kW minus the highest post-repair kW, less twice the larger within-rate sample standard deviation. This must be positive at every matched level. Also cap the daily amount by predicted baseline kW less two fitted-mean standard errors and actual kW. Carry adverse balances forward in kWh. These are engineering safeguards, with no guaranteed confidence level for serially correlated data.
5. **Post once.** Use observed loaded minutes and the original day's effective tariff. Preserve the original dates, operator, fit, sample counts, separation and bounds in each ledger row. A checkpoint preserves the evidence and last settled day. Later payments are limited to previously certified rates and the retained separation. A rebound can stop payment. The screen does not reverse previously signed rows or mix the synthetic blower reference into the production estimate.

[Matching implementation](../kaan/gateway/repair_matching.py) · [Settlement](../kaan/gateway/engine.py) · [Regression tests](../tests/test_production_matching.py)

## 3 · New paired production tests

The archived gateway and the revised code received identical counter messages and hourly meter aggregates. Before repair, a simulated motor follows 10 + 3 × output rate in kW at 1, 1.5, 2.5 and 3 units per minute. Follow-up moves to lower rates, higher rates or the same mix. Separate ineffective controls go below the observed range. True reductions are 0%, 0.5%, 1% or 1.5%. Each period uses 14 loaded hours per day. The independent counterfactual uses the same power disturbances without the reduction. The gateway never receives the effect or the counterfactual.

Each row below comprises 720 genuine work orders plus 320 ineffective controls. The first 80 seeds are 19000–19079. A separate set of 80 seeds, 20000–20079, tests higher persistence. The same seeds recur across effects and duties. The counts describe this deliberately challenging mix of output shifts. They are not independent field trials.

| Cohort | Residual SD | Lag correlation | Genuine paid now | Earlier excess kWh | Earlier missed kWh | Current missed kWh |
|---|---:|---:|---:|---:|---:|---:|
| Initial | 0.03% | 0 | 720 | 171,435.75 | 23,015.73 | 4,624.76 |
| Initial | 1% | 0.5 | 0 | 173,908.19 | 23,038.14 | 32,233.04 |
| Additional | 0.03% | 0.5 | 720 | 171,174.75 | 23,016.10 | 4,583.38 |
| Additional | 0.3% | 0.5 | 86 | 171,831.92 | 23,016.96 | 30,826.61 |
| Additional | 1% | 0.8 | 1 | 178,873.54 | 23,172.17 | 32,254.00 |

**Current excess was zero in all five groups.** The earlier gateway overpaid 1,973 cases, including 1,193 genuine repairs. A reduction in output was much larger than the repair effects. Missed savings rose by 26,086.38 kWh across the three noisier groups and fell by 36,823.68 kWh across the two quiet groups. The large raw excess reflects the deliberately large simulated output shifts. The result depends on this scenario mix.

[Initial cases](verification/uncertainty/production_repairs.csv) · [Additional cases](verification/uncertainty/production_holdout_repairs.csv) · [Study design](../sims/check_production_repairs.py)

### Same noise patterns, different motor

A separate sensitivity test reused the standardized shocks of the 79 genuine and 19 ineffective cases that lost credit. It supplied a **new** production-sensitive motor and a higher post-work output schedule. Both raw power and the true kWh changed. This selected test only answers what happens under those assumed conditions.

| Residual noise at correlation 0.5 | Genuine paid | Ineffective paid | True kWh | Earlier credit | Revised credit |
|---|---:|---:|---:|---:|---:|
| 1% | 0/79 | 0/19 | 3,426.29 | 0 | 0 |
| 0.03% | 79/79 | 0/19 | 3,423.78 | 0 | 2,758.01 |

The second row requires much quieter measurements. Matching alone did not reduce residual noise. The 2,758.01 kWh must never be subtracted from the original 1,898.16 kWh.

[196 sensitivity cases](verification/uncertainty/production_shocks.csv) · [Trace generator](../sims/trace_production.py)

## 4 · Verification and limits

The frozen reference was `KAAN_Correlated_Noise_and_Repairs.zip`, SHA-256 `fdbf364d2bbb51cb76a56e224658b71adad873393a896ec2964950c533c71515`. The new production generators also ran against that archived gateway. [Frozen evidence](verification/matched/) contains the comparison rows. The older noise CSVs retain the preceding study's original comparator to reproduce its 1,898.16 kWh. The checker separately requires the current power-only results to match the immediate prior release.

All **190 automated tests** passed without skips, including 14 new production tests. The mobile browser verified the pending and confirmed states, printable report, exported amounts, evidence and chain. The rerun covered 1,440 shorter alignment cases, 5,760 full power-only noise cases, 120,000 screening decisions, 1,360 targeted energy replays, 5,200 new production comparisons and 196 sensitivity cases. The power-only credit rows and screen counts matched the preceding release. Separate reruns covered commissioning, vibration, compressor controls with and without production, shift duration, individual case traces, battery and impact estimates.

All 1,080 factory totals matched the prior release. The 360 controls recorded zero actions and zero credit. Across **720 active scenarios**, excess remained **1,027.65 kWh** across 88 over-credited cases, including 13 above 1%. Missed savings remained **26,621.78 kWh**. The 90th percentile absolute error was **3.063%** and all 720 were within 10%. The paired checks cover factory, alignment and after-shift excess individually. Those results exercise the existing blower model. The new production tests exercise different duty patterns.

The software handoff includes the application, firmware sources, tests, simulations, frozen tables and verification records. It excludes old slide and portal assets. No field test, board flash, hosted deployment, repository push or portal edit was performed.

[Run commands](SOFTWARE_VERIFICATION.md) · [Automated tests](verification/unittest.txt) · [Arithmetic and paired checks](verification/check_results.txt) · [Mobile browser](verification/browser_final.txt) · [Factory rows](../sims/results/paired.csv)

**Pilot recommendation.** Before service, record repeat runs at two or more reproducible setpoints, on one line with synchronized output counts. Repeat the same setpoints after service. Independently record motor speed, product, duty, service outcome and reference power. Include unchanged controls. Check measurement stability before relying on a 0.5% signal. A changing product mix, sensor gain shift or speed change can still imitate a saving at the same daily output. Continuously varying rates may never satisfy exact matching. Keep those entries unverified until evidence supports them. These simulations establish software behavior only.
