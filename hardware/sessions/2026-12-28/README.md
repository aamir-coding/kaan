# FAN1 · 28 December 2026

## Equipment and scope

The unit carries a NISIKI NIS8025HS-12VDC fan labelled 12 V, 0.18 A and 3,500 RPM. Enter **180 mA** in the station. Its 2.16 W nameplate calculation is a configuration input. The adapter's 12 V / 1 A label states capacity. The INA219 breakout has an R100 shunt. The operator reports both fan faces protected, a prior demonstration with both supplies and an earlier OFF reading. No reference meter was available in this session.

Windows initially reported a failed installation for a CP2102 bridge. A matching Silicon Laboratories driver from Microsoft Update was installed after checking the hardware ID, catalog digest and Microsoft signature. The serial device then reported OK. The board identified as a classic ESP32-D0WD-V3 rev 3.1 with 4 MB flash. Espressif's read-only checks matched the partition table and existing KD1 application. A full 4 MB read stalled. A separate 115200-baud read of the 278,528 bytes covering the application sectors matched the diagnostic image byte-for-byte plus erased padding. The local backup stays outside this repository.

## USB-only diagnostic

No external fan supply during these checks. Device readings use the [diagnostic protocol](../../../bench/diagnostic/README.md). The shunt conversion assumes the marked 0.100 Ω resistance. These readings cannot measure the accuracy of the current channel.

An initial acquisition returned 200 copies of an incomplete line. That failed acquisition was excluded. The reader now discards stale buffer contents, saves the initial potentially partial line separately and checks individual frames, timing and sequence. A repeat at 115200 baud yielded the evidence below.

| Adapter | Switch | Valid frames | Bus mean | Indicated mean | Range flags |
|---|---|---:|---:|---:|---:|
| Disconnected | O | 200/200 | 0.81874 V | −6.807 mA | 200 negative |
| Disconnected | I | 100/100 | 0.53208 V | -6.775 mA | 100 negative |

[Initial complete trace](usb-off.txt) · [Decoded values](usb-off.json)

The open-supply reading is below the demo firmware's −5 mA floor. The original diagnostic data and limits are retained. This does not prove that a disconnected fan draws reverse current. A powered OFF check and a load test are distinct experiments.

[usb-switch-closed trace](usb-switch-closed.txt) · [Decoded values](usb-switch-closed.json)

With USB as the sole supply, the operator observed a stationary fan. Closing the switch moved the indicated bus level by about −0.287 V. The shunt indication shifted by only 0.032 mA. We cannot identify the cause of this persistent zero-load discrepancy from the two captures.

## Software rehearsal with the label rating

For this separate test the simulator supplies a constant 2.16 W while running and zero while stopped. Each 960-second recording was replayed through the gateway. All five files matched the saved decisions and energy values. These are synthetic checks. Actual fan consumption is unknown.

| Scenario | Simulated break Wh | Gateway estimate Wh |
|---|---:|---:|
| Done at 4 min, stop at 5 min | 0.180 | 0.360 |
| Left running | 0.540 | 0 |
| Stop only | 0.180 | 0 |
| Done only | 0.540 | 0 |
| Done, stop, restart after one minute | 0.504 | 0.036 |

Run `python bench/test_station.py Bench.test_fan1_nameplate_rehearsals` from the repository root. The full station suite passed 22 tests and the diagnostic suite passed five.

## Powered OFF investigation

The operator confirmed an earlier fuse and wiring check, intact guards and no electrical changes. During an adapter-only check with the rocker at O the fan stayed stationary and the ESP32 LEDs remained dark. This observation does not establish USB isolation. The [next USB trace](discharge.txt) started after adapter removal. It fell from 7.296 to 2.996 V in 21.2 seconds, consistent with stored charge. The initial acquisition mistook residual voltage for a supply edge. We excluded it from the powered test.

Using a 9 V rising threshold, we skipped two seconds after crossing and retained the next [100 KD1 readings](original-off.txt) at O. Their mean bus voltage was 11.74744 V (11.696–11.812 V). All 100 failed current at −6.9 to −6.2 mA, mean −6.61 mA. The fan was stationary. This was a failed test. We kept the thresholds unchanged.

The [KD2 range comparison](../../../bench/diagnostic/README.md) interleaved eight settings. We repeated the USB-only measurement, then used 96 readings beginning two seconds after the 9 V threshold with the adapter connected and switch at O. Each table cell gives mean indicated mA for one conversion and for 32-sample averaging respectively.

| Shunt range | [USB, 40 each](range-usb.txt) | [Repeat, 20 each](range-usb-repeat.txt) | [Powered OFF, 12 each](range-off.txt) |
|---|---:|---:|---:|
| ±40 mV | −0.103 / −0.100 | −0.100 / −0.100 | +0.092 / +0.100 |
| ±80 mV | −0.160 / −0.113 | −0.170 / −0.125 | +0.033 / +0.100 |
| ±160 mV | −3.448 / −3.403 | −3.470 / −3.410 | −3.258 / −3.200 |
| ±320 mV | −6.795 / −6.768 | −6.835 / −6.755 | −6.608 / −6.558 |

The error depends strongly on the selected range. Averaging alone leaves it in place. The cause inside the module is unresolved. We restored the original KD1 application and verified it on the ESP32. Its return to −6.73 mA over 20 USB-only frames reproduced the symptom.

## Station application

The [FAN1 180 mA build](../../../bench/KAAN_Fan_180/KAAN_Fan_180.ino) uses ±80 mV, leaving more startup headroom than ±40 mV. The 0.1 Ω marking implies 18 mV at the label current. We compiled with Arduino ESP32 core 2.0.17 for a classic ESP32 with DIO, 40 MHz and 4 MB flash. Each write targeted only application offset 0x10000. Partition and application checks passed after each change. Firmware SHA-256 digests for the local builds follow.

- KD2 · `bb30158433fc398ca9aa18e5a3941a62207b99944b24520c5d646082905236c1`
- FAN1 180 mA · `e1ff2a32d5f16f9b9a276ae04c2a239a0eea0c04a77f51a928ecfa24a69f7e88`

With the new firmware the station recorded five one-second OFF readings at 11.74976 V and +0.10 mA on average. The operator observed a smooth start, steady rotation and coast-down. A second five-reading OFF check averaged 11.73936 V and +0.10 mA. Both OFF checks passed. The [first switch trace](first-switch.csv) covers sequences 84–177. At steady operation (154–168) the mean indicated values were 11.392 V, 180.68 mA and 2.058 W. The nameplate is not a reference instrument.

At startup sequence 148 reported 10.6324 V, below the station's 10.8 V lower operating limit. The next second recovered to 11.3808 V. We stopped before endurance to investigate this excursion. The original one-second average does not resolve its duration or cause.

## Startup investigation and decision

**Powered acceptance paused.** The operator saw a normal second start and stop. The [interactive replay](startup.html) shows [1,200 raw readings](startup-kd3.txt) from that attempt. Download the HTML and open it locally. [Technician brief](technician.html) accompanies the trace. Leave the rig disconnected pending inspection.

- The [KD3 diagnostic](../../../bench/diagnostic/KAAN_Transient/KAAN_Transient.ino) ran on the same ESP32 and INA219 at 100 Hz with 0x299B. The application SHA-256 was `4a1df71c8a63e88e2f50ee412b8e70d176e083678981e741b7a1e0a73da2dec6`. The first USB reader used a KD1 parser by mistake and rejected the tag. A fresh KD3 check validated 300 frames. The subsequent 17,528-frame recording had no missing sequence numbers, missed timing checks or device flags. Low bus voltage is checked separately.
- The shared 12-second excerpt starts at sequence 18517. Every interval is 10 ms. The voltage was 11.708 V at 18616. Six successive readings were 8.632, 5.180, 3.824, 2.872, 2.616 and 2.560 V. It recovered to 11.196 V at 18623. The below-limit samples span 50 ms from first to last. Minimum, current peak and continuous duration between samples remain unknown. The largest sampled current was 288.6 mA.
- A one-second average beginning with the first low KD3 sample is 10.91936 V. That would hide the dip. The earlier 10.6324 V station value came from a separate start with different sampling and alignment. Do not substitute a better-looking average or discard the first second.
- Possible causes include an adapter response to startup demand, an intermittent or resistive connection, or an error in the measurement path. [TI's fan startup note](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/196/TPS2592AA_2D00_APP-NOTE_2D00_DC-BRUSHLESS-SAFE-START-UP.pdf) explains the general mechanism of startup inrush. An independent measurement at multiple points is needed to distinguish the causes on FAN1.
- Restored the 180 mA application, verified the application and partition digests, checked seven station readings on USB alone, closed COM3 and confirmed both cables removed and switch O. The diagnostic and demo firmwares have no fan control outputs.

The five-minute endurance test, ten cycles, three meter comparisons and live savings trials remain open. After the technician resolves the startup issue, repeat the OFF checks, capture a fresh startup trace, compare steady current, and follow the [station procedure](../../../bench/README.md). Record real operating observations. Never use the label current as the reference value.

### Software demo

With the hardware disconnected, the offline station completed its 20× **Rehearsal** of Done + stop. The synthetic 16-minute record had 960 points. The gateway credited 0.360 Wh and measured 0.180 Wh simulated break consumption. Recalculation returned MATCH. All 22 station and seven diagnostic tests passed, including a comparison of every plotted point with its raw KD3 frame. These results establish no physical savings.
