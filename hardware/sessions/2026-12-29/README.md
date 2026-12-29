# FAN1 demo · 29 December 2026

The 3 min 56 s demo uses hardware photos, animated replays of recorded sensor readings, software rehearsals and saved simulated factory views. The hardware segment covers 00:15.5–02:00. The powered stop starts at 00:56. The team has a narrated version using the Windows Hazel voice, a silent version for a team voiceover, and an offline chapter player. Video files remain outside Git. See the [script](Narration.md) and [captions](KAAN.srt).

## What the hardware showed

| Capture | Evidence | Interpretation |
|---|---|---|
| 29 Dec, 11:34 IST | [30 original packets](usb-only.txt) and [receipt times](timestamps.json), sequences 30–59 | ESP32 USB data link with rocker O, external adapter unplugged. The fan was unpowered. The residual indications are not a fan load. |
| 28 Dec, first start and stop | [Power trace](../2026-12-28/first-switch.csv), sequences 84–177 | The real-time video excerpt begins at 154. The preceding startup is retained in the source. Packet 169 is the transition. |
| 28 Dec, separate start | [Fast diagnostic](../2026-12-28/startup-kd3.txt), 1,200 frames | First reading below 10.8 V at packet 18617. The minimum indicated voltage was 2.560 V. The video shows 31 points around this event in slow motion. |

The indicated mean across packets 154–168 was 2.058212 W, and across 170–177 it was 0.001174 W. The difference was **2.057038 W**. The supply stayed present after the switch moved. Summing the 15 consecutive running seconds gives **8.576 mWh used**. The transition is excluded from both means. These uncalibrated readings do not establish an avoided runtime, a utility cost reduction or a completed hardware ledger trial.

The fast trace fell from 11.708 to 2.560 V, a 78.1% indicated reduction. All six low samples and the recovery remain visible in the [interactive trace](../2026-12-28/startup.html). Their cause is unresolved. The drop receives no savings credit. Powered endurance and live trials remain on hold. No new 12 V run or firmware change took place on 29 December.

## Reproduce the data

From the repository root, use the project's Python environment and a new output directory. This command reads saved files and generates five synthetic station trials. It never opens a serial port.

```powershell
python tools/fan1_demo.py bench/runs/demo29-reproduction
```

The command checks packet continuity, the USB receipt intervals and diagnostic timing. It runs the actual single-asset gateway, verifies each ledger chain, rereads every trial, checks the results and writes `evidence.json`. Generated trial folders contain their readings and results. The raw input to these five runs is **simulated at a constant 2.16 W**. Repeating the recorded fan segment or extending its duration would not be a valid 16-minute physical trial.

| Simulation | Break consumption Wh | Estimated avoided Wh |
|---|---:|---:|
| Done and stop | 0.180 | 0.360 |
| No action | 0.540 | 0 |
| Stop only | 0.180 | 0 |
| Done only | 0.540 | 0 |
| Restart after one minute | 0.504 | 0.036 |

The [factory comparison](../../../docs/FACTORY_RESULTS.md) is a separate nine-cohort simulation. Its P90 error applies to those scenarios only. The [prior hardware log](../2026-12-28/README.md) records the two distinct starts, equipment and pending checks.
