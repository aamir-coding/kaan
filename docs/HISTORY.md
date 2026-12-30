# Engineering record · December 2026

The Phase 1 concept proposed per-motor monitoring, early maintenance warnings and a verifiable savings estimate for small manufacturers. The Phase 2 handoff contained a working gateway, factory twin, simulations and industrial node sources. [The 18 December review](audit/README.md) established the starting evidence.

Each link below opens the report **at that revision**. Later studies reuse some filenames. The dates describe preserved work products. The repository was consolidated on 24 December using current Git timestamps. The supplied handoff contained no earlier Git history. [The import manifest](snapshots.json) records source filenames, original ZIP digests and revision IDs.

## Software investigations

### 1. Close the first audit findings

A restart one minute into an expected nine-minute stop reduced the 6 kW example from 0.90 to 0.10 kWh. Reject empty operator names, stop at data gaps and test controls for tariff credits as well as kWh. Preserve an independent export head.

2026-12-18 · [Report](https://github.com/aamir-coding/kaan/blob/20d23b7e75858f4f866845d6de537845711c6aac/docs/SOFTWARE_VERIFICATION.md) · [Changes](https://github.com/aamir-coding/kaan/commit/20d23b7e75858f4f866845d6de537845711c6aac)

### 2. Reduce checklist volume

Combine the lead and trim compressor loads and model the staging step. Mean absolute compressor error fell from 79.6 to 40.9 kWh per 28 days in 240 active cases. Grouping simultaneous noncritical idle events gave medians of 977.5 motor events and 160.5 checklists. Confirmation remains per motor.

2026-12-18 · [Report](https://github.com/aamir-coding/kaan/blob/bbe9202c3f0ff952dc89ccb62188e33057600fb7/docs/COMPRESSOR_AND_ALERTS.md) · [Changes](https://github.com/aamir-coding/kaan/commit/bbe9202c3f0ff952dc89ccb62188e33057600fb7)

### 3. Separate excess credit from bias

Overestimates fell from 58 to 35 of 240. Mean signed compressor error moved from −37.56 to −3.26 kWh. The worst ledger shortfall reached 9.36%.

2026-12-18 · [Report](https://github.com/aamir-coding/kaan/blob/ac7b6b3dcb607dc8ee7faaae3e249c62d0e21dcd/docs/CREDIT_AUDIT.md) · [Changes](https://github.com/aamir-coding/kaan/commit/ac7b6b3dcb607dc8ee7faaae3e249c62d0e21dcd)

### 4. Track both tails

Overestimates fell from 35 to 29 and the worst shortfall improved to 6.73%. Cases above +1% rose from six to nine. Counting any overestimate alone hid this regression.

2026-12-19 · [Report](https://github.com/aamir-coding/kaan/blob/a548e068db4485cd2684922d490c6e2df0390759/docs/CREDIT_AUDIT.md) · [Changes](https://github.com/aamir-coding/kaan/commit/a548e068db4485cd2684922d490c6e2df0390759)

### 5. Review large excesses

In the same 240 cases, nine above +1% fell to six. Excess fell from 619.99 to 488.33 kWh. Missed credit fell from 8,866.34 to 8,760.05 kWh. A further 80 cases exposed a 42.97 kWh shortfall increase.

2026-12-19 · [Report](https://github.com/aamir-coding/kaan/blob/1332d1f185afe2d488dcaefdd341ddf3c35252d0/docs/CREDIT_AUDIT.md) · [Changes](https://github.com/aamir-coding/kaan/commit/1332d1f185afe2d488dcaefdd341ddf3c35252d0)

### 6. Match alignment and duration estimates

On those 80 cases the next revision recovered 52.81 kWh. Excess fell from 149.44 to 133.63 kWh. Because those traces informed the revision, the study also used a separate cohort.

2026-12-19 · [Report](https://github.com/aamir-coding/kaan/blob/f8c75914e81eccac0ff47f9e46657f5b82bb6948/docs/CREDIT_AUDIT.md) · [Changes](https://github.com/aamir-coding/kaan/commit/f8c75914e81eccac0ff47f9e46657f5b82bb6948)

### 7. Investigate plants 7015 and 2015

Long runs distorted the estimated remaining shift time. Moderate-case shift excess fell from 94.46 to 63.67 kWh and from 87.52 to 40.21 kWh respectively. Residual overestimation remained.

2026-12-19 · [Report](https://github.com/aamir-coding/kaan/blob/513c88b97ebec292ab0cdd43e608d90244ca0473/docs/CREDIT_AUDIT.md) · [Changes](https://github.com/aamir-coding/kaan/commit/513c88b97ebec292ab0cdd43e608d90244ca0473)

### 8. Retain a conservative field default

An ineffective repair fell from 19.71 kWh to zero. After-shift shortfall fell by 24.23 kWh over 720 cases, while individual-stop excess rose 9.38 kWh. Leave optional duration restoration disabled for field ledgers.

2026-12-19 · [Report](https://github.com/aamir-coding/kaan/blob/61bf65183ac0ec80aa7503a35cd1639bcf60483f/docs/CREDIT_AUDIT.md) · [Changes](https://github.com/aamir-coding/kaan/commit/61bf65183ac0ec80aa7503a35cd1639bcf60483f)

### 9. Stress correlated observations

Clustered days supplied less independent information than assumed. At correlation 0.5, ineffective confirmations fell from 446 to 429 per 10,000. A historical 1,898.16 kWh rise in missed credit remained in power-only histories.

2026-12-20 · [Report](https://github.com/aamir-coding/kaan/blob/993e768f29f02b3c9891f82f30d50870f09a1655/docs/CREDIT_AUDIT.md) · [Changes](https://github.com/aamir-coding/kaan/commit/993e768f29f02b3c9891f82f30d50870f09a1655)

### 10. Compare like production levels

Historical records lacked output counters. In a separate 5,200-case study with counts, missing credit fell 10,737.29 kWh and all 1,600 ineffective repairs received zero. This cannot recover the previous power-only shortfall.

2026-12-20 · [Report](https://github.com/aamir-coding/kaan/blob/cc18dc940b05a750a77e5a743eeb61264cd30761/docs/PRODUCTION_MATCHING_AUDIT.md) · [Changes](https://github.com/aamir-coding/kaan/commit/cc18dc940b05a750a77e5a743eeb61264cd30761)

### 11. Model measurement uncertainty

Use repair timing, repeat operating levels and meter drift bounds. Across 276,000 matched histories, excess fell from 640.74 to 278.10 kWh. Missed credit fell only 0.10%. Review genuine repairs separately under high noise.

2026-12-20 · [Report](https://github.com/aamir-coding/kaan/blob/344ae277ba75f070ac9fad0e09b34e6c5a649135/docs/MEASUREMENT_UNCERTAINTY.md) · [Changes](https://github.com/aamir-coding/kaan/commit/344ae277ba75f070ac9fad0e09b34e6c5a649135)

### 12. Test persistence over longer records

The revised checks withheld all 11 earlier false payments and two in an additional set. In 276,000 historical short records they also withheld 221 genuine payments and increased missed savings by 2,686.44 kWh. A separate 1,920-case long-record comparison recovered 31,779.23 kWh. Never net the two studies.

2026-12-20 · [Report](https://github.com/aamir-coding/kaan/blob/6bf686fcf6cded07bd221d233a18325509624867/docs/PERSISTENT_NOISE_AUDIT.md) · [Changes](https://github.com/aamir-coding/kaan/commit/6bf686fcf6cded07bd221d233a18325509624867)

### 13. Keep the reference channel independent

A second meter can share the same change in load. In a 138,000-history simulation, direct substitution increased excess in five orders. Keep the two-point controlled experiment read-only and require output measurements.

2026-12-20 · [Report](https://github.com/aamir-coding/kaan/blob/fcc59e136c53b6458cc8c13aae6ab184e83adc2e/docs/REFERENCE_INVESTIGATION.md) · [Changes](https://github.com/aamir-coding/kaan/commit/fcc59e136c53b6458cc8c13aae6ab184e83adc2e)

## Demonstrator and consolidation

- **20 December** · The reference experiment and the fan experiment answer different questions. The initial [serial logger](../bench/legacy/README.md) preserves K-format fixtures and the comparison utility.
- **24 December** · The [station](../bench/README.md) adds inspection, automatic rehearsal, named live trials, replay and checks against raw USB data. The [design](../hardware/README.md) records the intended electrical connections. The assembly awaits physical acceptance.
- **28 December** · The [equipment record](../hardware/sessions/2026-12-28/README.md) identifies the physical ESP32, current sensor and load. The recorded startup voltage transient remains unresolved.
- **29 December** · [Three FAN1 trial records](../hardware/sessions/2026-12-29-evening/README.md) capture a running control, an acknowledged stop and a stop without acknowledgement. Only the acknowledged stop earned a ledger entry.
- **30 December** · The [guided tour](GATEWAY.md#guided-tour) links a worked example, recorded fan measurements and simulated factory results. The [release check](RELEASE_CHECK.md) records the test totals and a replay against the saved physical session.
- **Next** · Complete the independent reference comparison, resolve startup behaviour and review the [remaining acceptance items](../hardware/acceptance.md). Track the [submission checklist](../submission/README.md) separately.

Use the [pooled factory results](FACTORY_RESULTS.md) for the current simulation. Factory runs, synthetic repair histories, clean controls, laboratory readings and the fan experiment have different denominators and ground truth.
