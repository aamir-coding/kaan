# FAN1 · Three physical USB trials

**29 December 2026, evening · One 12 V DC fan · Operator KAAN-01**

The fan stopped twice. Only the acknowledged stop earned a ledger entry. In the 15-minute break with an acknowledgement and a stop, the fan branch used **0.32429 Wh less** than in the separate run with the fan left on. The gateway estimated **0.32373 Wh avoided**. The stop without an acknowledgement used almost the same energy as the acknowledged stop and earned zero credit.

| Trial | First 15 min, Wh | Difference from running, Wh | Ledger, Wh | Records |
|---|---:|---:|---:|---|
| Left running | 0.486669 | — | 0 | [Packets](left/serial.txt) · [Watts](left/readings.csv) · [Result](left/result.json) |
| Done + stop | 0.162383 | 0.324287 | 0.323732 | [Packets](both/serial.txt) · [Watts](both/readings.csv) · [Result](both/result.json) |
| Stop only | 0.163906 | 0.322763 | 0 | [Packets](stop/serial.txt) · [Watts](stop/readings.csv) · [Result](stop/result.json) |

The [machine-readable report](report.json) retains extra digits for reproducibility. One run per condition, one uncalibrated sensor, no reference meter. The difference between readings from two runs is a comparison. It is not a measurement of the counterfactual or evidence of factory-wide savings.

## Experimental record

- The physical fan, ESP32 and INA219 with an R100 shunt used the [180 mA profile](../../../bench/KAAN_Fan_180/KAAN_Fan_180.ino). Voltage was measured on the fan branch after the shunt. The station measures neither wall input nor adapter, gateway or computer losses. The 2.16 W label rating sets a threshold. No simulated power values were substituted.
- Each run followed at least 60 steady ON readings. An isolated FAN1 site opened a scheduled break with learning disabled. The first 900 seconds measure break energy. The last 60 seconds close the gateway run. The station received 960 consecutive packets per run, each averaging ten triggered conversions. Times are local, UTC+05:30. The firmware averages the products of voltage and current.
- **19:41:24, left running.** The fan stayed on through the break. The alert opened at 03:00. No one acknowledged it. The operator switched off after completion and took a pause.
- **20:01:53, Done + stop.** The alert opened at 03:00. At the operator's explicit direction, browser automation clicked Done under KAAN-01 at second 240. See the [acknowledgement record](both/acknowledgement.json). The person physically pressed O at about 05:00. At zero-based index 300, mean power was 1.16016 W during the transition. Sustained OFF readings began at 301. The settled bus averaged 11.692 V with 0.100 mA indicated. The gateway recorded one entry covering ten minutes.
- **20:19:52, stop only.** The alert opened at 03:00. No acknowledgement was sent. The operator switched off near 05:00. Sustained OFF readings began at index 302. The supply remained present. The gateway recorded no entry.
- This demonstrates the software's requirement for a logged acknowledgement plus a meter-observed stop. The assisted acknowledgement does not independently establish operator identity, human response time or adoption.
- The browser recorded each completed second on a separate local view. The time-compressed evidence video plays 16 dashboard snapshots per second. It shows the live readings and decisions. No camera footage of the user's hand operating the rocker was captured by the station.

## Interpreting the numbers

The break totals are sums of one-second watts divided by 3,600. The observed difference was 0.324286766 Wh, or 66.63% of this fan's left-running break consumption. The test intentionally switched a nearly constant load off for about ten of fifteen minutes. This percentage describes that schedule only. The gateway's same-sensor estimate was 0.000554766 Wh lower. This does not establish a meter accuracy specification. Average power in the first four minutes was 1.9644 W, 1.9424 W and 1.9583 W respectively. Run order, startup history and load drift all affect the comparison.

## Startup and limitations

The operator reported that an electronics expert reviewed [the prior startup trace](../2026-12-28/README.md) and cleared this exact adapter and USB combination for the demonstration. The electrical cause remains unresolved. This was a limited demonstration, not a safety certification. The independent meter comparison and formal ten-cycle endurance procedure remain open.

The inspection stream closed on an inconsistent startup packet at [9.5268 V](startup-1.txt). A second diagnostic capture stopped on the same consistency check after [9.5136 V](startup-2.txt). The firmware's mean instantaneous power can differ from the product of average voltage and current during a transition. The station was reconnected to the already running fan and required a full warm-up before the baseline. The next starts were recorded separately [before Done + stop](startup-3.txt) and [before stop only](startup-4.txt). The startup records here are excerpts. These dips preceded the measured break windows and received no savings credit. No trial thresholds were changed. The device was disconnected after the final recording.

## Reproduction

From the repository root, run the following in the project's Python environment. The command reads the original USB records, checks sample sequence and timing, verifies the action record, replays the gateway, computes the energy differences and checks the stop condition. The review uses disposable replay folders, so run it in a writable clone.

```powershell
$d = "hardware/sessions/2026-12-29-evening"
python bench/report_session.py "$d/left" "$d/both" "$d/stop"
```

The output should match [report.json](report.json). The committed copies normalize line endings. Original local records, captures and inspection logs are retained in a separate session directory. The [morning USB-only recording and five simulations](../2026-12-29/README.md) are separate evidence.
