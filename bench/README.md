# FAN1 station · verify, rehearse and record

**29 December · [Physical trials and scope](../hardware/sessions/2026-12-29-evening/README.md).** The operator reported expert clearance for this demonstration after review of the startup dip. The cause remains unresolved. This limited run does not certify the device for unattended use or clear a new setup. No independent reference meter was used.

The station runs the project's [gateway engine](../kaan/gateway/engine.py) in a separate one-asset site. Each trial begins a scheduled 15-minute break with the learning period disabled. The station supplies mean kW for each completed minute from one-second power samples. It closes the record at 16 minutes. No control signal is sent to the fan. Factory records and station records stay separate.

## Install and run from a clone

Use Python 3.13 on Windows x64. From the repository root, use a virtual environment. If you already have the project's environment, skip its creation.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r bench/requirements.txt
.venv\Scripts\python bench/test_station.py -v
.venv\Scripts\python bench/app.py
```

After installation, `bench/START.cmd` launches the same app. Keep the terminal open and use the exact 127.0.0.1 address shown if the browser fails to open. The separate portable Windows package bundles a Python runtime. This source tree uses your installed interpreter. The browser and the USB bridge driver are external prerequisites.

## Choose a language

Use the language selector on the local station for English, Hindi or Tamil. Switching during a trial
changes the display and keeps the same recording. The browser remembers the selection for that local
server address. The [printable trial sheet](Trial_Sheet.html) has its own language selector.
Keep the original CSV, JSON and serial records for review.

## View the completed trials

For the synchronized three-run comparison use **Fan trials** in the [gateway dashboard](../docs/GATEWAY.md#compare-the-recorded-fan-trials).
This view can run without the bench station or USB. The local station below is for inspections, rehearsals,
new acquisitions and replay of individual runs. It stays on the laptop loopback interface.

## Rehearse first

Open **Rehearse**, choose 120 mA, select **Done + stop** and run. The synthetic 1.44 W trace runs at 20× speed. It should use 0.120 Wh in the break and estimate 0.240 Wh avoided. The other two main scenarios both estimate zero. Practice and replay automate the actions.

![Synthetic station rehearsal](../docs/img/rehearsal.png)

## Connect a verified assembly

Follow the [electrical checks](../hardware/README.md) with a technician. Close other serial software. Use **Inspect**, select the confirmed COM port and enter the label current in mA. For 0.12 A enter 120. The rating used for the ON threshold is 12 V × label current in A. Keep the ESP32 connected throughout a trial.

| Serial data at 115200, 8N1 | Supported use |
|---|---|
| `KAAN,seq,V,mA,W,10` | [Current sketch](KAAN_Fan/KAAN_Fan.ino). Ten triggered conversions averaged over one second. |
| `K,seq,millis,V,A,W` | [First implementation](legacy/README.md). Current converted from amps. |
| `12.04 V 118.6 mA 1.43 W` | [Optional diagnostic](Shop_Test/Shop_Test.ino) using Adafruit INA219. Inspection only. |

Wait for fresh data. With 12 V present and S1 OFF, wait ten seconds and use **Record OFF**. It checks five readings. After the technician inserts the reference meter safely, run steadily and enter the meter's mA using **Compare ON** three times, about ten seconds apart. Confirm the meter's resolution and use the [record sheet](../hardware/acceptance.md). After restoring the original wiring, reconnect and choose **Begin reliability check** after five steady ON seconds. Follow the prompts for 300 seconds and ten cycles. Each state requires three matching readings. Each connection creates an inspection folder.

**A KD1 line means the board is in diagnostic mode.** Close the station and use the [read-only diagnostic reader](diagnostic/README.md). These frames have their own checksum and a ten-times higher sample rate. Never count them as normal trial seconds.

## FAN1 180 mA hardware profile

The [180 mA sketch](KAAN_Fan_180/KAAN_Fan_180.ino) is a dedicated application for the tested 12 V, R100 unit. Select **180** in the current field. It keeps the KAAN packet format. The original saved firmware and loader still target the generic sketch. Reinstalling the generic build would restore its ±320 mV range. See the [measurements](../hardware/sessions/2026-12-28/README.md) before choosing a sketch.

A nominal 180 mA across 0.100 Ω produces 18 mV. The 0x29EB configuration selects ±80 mV range and 32 internal shunt samples. It checks configuration readback, rejects readings at or above 750 mA before the nominal 800 mA rail, and retains the −5 mA floor, bus limits, signed results and station checks. No correction is subtracted. Ten triggered readings are averaged per second. This measures steady operation and cannot certify a startup transient. The firmware has no protective switching function.

Build with the same board, core and layout as below using the sketch folder `bench/KAAN_Fan_180`. The new sketch is specific to this load. A passing zero check cannot qualify loaded accuracy. Keep any trials without a reference comparison labelled as uncalibrated demonstrations.

## Firmware when needed

Use existing compatible firmware first. Only a technician should program a confirmed classic 4 MB ESP32-WROOM-32 DevKit in normal, unencrypted development configuration. No S2, S3 or C3. Verify R100, address 0x40, 3.3 V logic, GPIO21 SDA and GPIO22 SCL. Back up existing software and data and obtain permission. An upload changes the program and can replace the partition layout. Exit the station, disconnect 12 V and other boards, and use USB power only.

- **Source build** · Open `KAAN_Fan/KAAN_Fan.ino` in Arduino IDE 2 with [Espressif core 2.0.17](https://github.com/espressif/arduino-esp32/releases/tag/2.0.17). Choose ESP32 Dev Module, default partitions, DIO, 40 MHz and 4 MB. The sketch uses Wire. Verify, then upload only to the confirmed port.
- **Saved build** · The [binary manifest](firmware/manifest.json) records the exact four files from the local build. Run `python bench/upload.py --check-only` for a file check without accessing USB. The repository version of the optional loader requires esptool 4.5.1 in the active environment. Install it with `python -m pip install esptool==4.5.1` if needed. A technician can run `python bench/upload.py --technician`, select the verified port, type CHECK and review the chip and flash size before any write. Stop for any mismatch. The final explicit WRITE confirmation programs the board. Keep USB connected. See the [Espressif command reference](https://docs.espressif.com/projects/esptool/en/release-v4/esp32/esptool/basic-commands.html).
- **After programming** · Confirm the KAAN stream over USB, repeat inspection and compare the meter again. USB-only voltage can float. NO_SENSOR calls for an unpowered wiring and address check. An operating-system USB driver may be needed. Select the driver for the actual USB bridge.

Rebuild from the repository root with Arduino CLI and the specified core installed.

```sh
arduino-cli compile --fqbn esp32:esp32:esp32:FlashMode=dio,FlashFreq=40,FlashSize=4M --export-binaries bench/KAAN_Fan
```

The stored [build log](verification/compile.txt) documents compilation. This is the generic pre-bench build. See the dated session for the newer profile and hardware observations. The other three sketches have host checks.

## Three separate live trials

Print the [trial sheet](Trial_Sheet.html) locally. Allow 65–90 minutes. Use one laptop operator and a second person on the switch. Select **Live trial** after 60 seconds of continuous ON. Enter an operator name. Start a fresh run for each column. Use the station timer.

| Time | Done + stop | Left running | Stop only |
|---|---|---|---|
| 00:00 | Running | Running | Running |
| 03:00 | Look for alert | Look for alert | Look for alert |
| 04:00 | Click Done or press D once | No acknowledgement | No acknowledgement |
| 05:00 | Switch OFF | Keep ON | Switch OFF |
| 15:00 | Keep OFF | Keep ON | Keep OFF |
| 16:00 | Expect positive estimate | Expect zero | Expect zero |

USB and the adapter stay connected. For an optional fourth test acknowledge and keep running. Expect zero. For an early restart only the observed OFF period should count. A late switch can move a minute boundary. Verify action times and measured power before interpreting a result. Missing sequence numbers, long gaps, restarts and supply faults invalidate the run. Keep failed recordings and repeat separately.

## Evidence

For completed physical trials of the same fan under comparable conditions, run the following from the repository root with the two original run directories, control first.

```powershell
python bench/compare_breaks.py "path/to/USB_left" "path/to/USB_both"
```

The tool checks run labels, timestamps, action log, meter sequence and gateway replay. It subtracts the intervention’s first 900 seconds of energy from the control’s corresponding 900 seconds. Compare the first four minutes of power and the actual operating conditions before interpreting that difference. Use [report_session.py](report_session.py) to verify all three runs, including the unacknowledged stop.

Use **Results** and **Open runs**. Preserve each original `bench/runs/` folder with `serial.txt`, `readings.csv` and `result.json`. Close the station, activate the environment and run `python bench/review.py`. A MATCH means the numerical result can be reproduced. It cannot establish operator identity or meter calibration. The review CSV separates inspections from trials. **Replay** uses completed originals at 20×, with the original acknowledgement time. Label each replay clearly.

The observed break energy is the sum of the first 900 watt readings divided by 3,600. Avoided energy is a counterfactual estimate from the gateway. For a steady 1.44 W fan off for ten minutes, the illustrative estimate is 0.24 Wh. A change in the device's own measured Wh between two runs is useful context. Independent accuracy requires a suitable external reference. Never extrapolate fan Wh to industrial savings.
