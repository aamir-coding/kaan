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
