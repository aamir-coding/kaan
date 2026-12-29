# FAN1 · physical USB trials · 29 December, evening

These runs use the 180 mA FAN1 application and the physical rocker. The operator uses the alias KAAN-01. All times are local (UTC+05:30). See [the earlier diagnostic record](../2026-12-28/README.md) for the measurement range and unresolved startup transient.

The operator reports that an electronics expert reviewed the startup trace and cleared this particular assembly, adapter and USB combination for a demonstration. This is not an independent calibration or certification. No independent reference meter was available. The site gateway measured only the fan branch.

## Baseline

At 19:41:24 the left-running control started after 60 steady samples. The alert opened at 180 seconds. There was no Done event and the fan stayed on. The 15-minute break used **0.486669297 Wh** on this sensor. The ledger credited **0 Wh**. The last minute closes the trial and is excluded from consumption. The file has 960 consecutive packets, sequence 60–1019. The voltage range was 11.2796 to 11.4424 V. The operator turned the fan off after the control and paused.

[Serial input](left/serial.txt) · [One-second readings](left/readings.csv) · [Result](left/result.json)

## Integrity and limits

The inspection stream closed on the first startup reading of 9.5268 V. During the next start a separate diagnostic reader recorded 11.0564 and 9.5136 V and stopped on the consistency check. The station reconnected once the fan was running and required a full steady warm-up. The firmware reports mean instantaneous power, which may differ from the product of mean voltage and mean current during a transition. The exact electrical cause remains unresolved. Startup readings are outside the break intervals and retained separately. No measurement thresholds were changed.

Raw originals and live dashboard captures are retained locally. Repository copies use LF line endings. The station replays each record against the same gateway logic. A match confirms file and arithmetic consistency only.
