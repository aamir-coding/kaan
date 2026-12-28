# FAN1 · diagnostic reader

Use this only with an ESP32 already running [the KD1 diagnostic sketch](KAAN_Sensor_Diag/KAAN_Sensor_Diag.ino). That sketch polls an INA219 at 0x40, reads back its configuration, bus and shunt registers, and sends diagnostic frames at 115200 baud. The physical switch remains manual. The reader does not send commands, update firmware, acknowledge alerts or alter the ledger.

## USB-only check

Start with the external supply disconnected and the fan switch OFF. Use the specific CP210x port shown in Device Manager. Close all other tools using it. With the [bench dependencies](../requirements.txt) installed, choose a new local directory for each acquisition.

```sh
python bench/diagnostic/capture_kd1.py COM3 bench/runs/usb-check-01 --count 200
python bench/test_diagnostics.py -v
```

The reader requests DTR and RTS deasserted, clears stale input after settling and saves the first possibly partial line separately. Opening a port can still reset some boards. Check the complete summary including flags before drawing conclusions. Keep incomplete attempts separate. Folder names, local USB ports and capture times are session-specific.

| Field | Interpretation |
|---|---|
| Frame | `KD1,seq,uptime_ms,stage,rc,config,bus,shunt,mask*CRC16` |
| Integrity | CRC-16 with polynomial 0x1021 and initial value 0xffff over the ASCII bytes before the asterisk. Check monotonic sequence and the 100 ms device interval separately. |
| Configuration | 0x399B, triggered conversion. Stage and return code must both be zero. |
| Bus | Use bits 15 through 3 at 4 mV/count. Require conversion-ready and no overflow. |
| Shunt | Signed 16-bit value at 10 µV/count. The reported mA assume a 0.100 Ω shunt. |
| Status | Keep out-of-range conversions visible. Negative below −5 mA, high current above 1,000 mA and bus above 13.2 V are diagnostic flags. See the source for timing and sensor errors. |

A CRC confirms a frame was received consistently. A negative indicated current with no fan supply is a diagnostic finding. The sensor cannot distinguish a floating input, bias, a wiring problem or another electrical cause from these numbers alone. Do not zero out a measured offset or reverse a sign to obtain a pass. Do not use a diagnostic capture for a savings trial.

The [TI INA219 datasheet](https://www.ti.com/lit/ds/symlink/ina219.pdf) describes the voltage registers. The demo and diagnostic sketches share the same conversion settings. Only the demo supplies one-second station packets. A physical test needs the separate [acceptance procedure](../../hardware/README.md).

## Comparing the sensor ranges

The [KD2 comparison sketch](KAAN_Gain/KAAN_Gain.ino) alternates between ±40, ±80, ±160 and ±320 mV, first using a single conversion, then 32 internal shunt samples. The range changes every 100 ms. The bus stays at 12 bits, with triggered shunt and bus conversions. The sequence number modulo eight selects the setting. KD2 uses the same wire fields as KD1 with its own tag and expected configuration. The status bits alone cannot qualify an OFF reading. In particular, −3 mA fails OFF even though it lies above −5 mA.

Keep the load switched off for this comparison. Do not use KD2 to operate the station. Review an uninterrupted multiple of eight complete lines with the [analysis tool](gain_review.py). From the repository root run

```sh
python bench/diagnostic/gain_review.py hardware/sessions/2026-12-28/range-off.txt
```

The tool checks CRC, complete configuration cycles, time, sequence, flags and conversion status. See the [INA219 register tables](https://www.ti.com/lit/ds/symlink/ina219.pdf) for the shunt conversion, ADC sample counts and ranges. A change with the range setting does not identify a chip defect or establish calibration.

## Startup capture

[Transient diagnostic KD3](KAAN_Transient/KAAN_Transient.ino) uses the ±80 mV range and one 12-bit conversion each for the shunt and bus (0x299B). This permits 10 ms sampling. Its 750 mA range guard reports a flag, with all original values retained. It uses the same frame fields as KD1 except for the tag, timing, configuration and stricter upper current limit. It is a separate diagnostic from the station's 32-sample shunt averaging. Voltage and current conversions are sequential. Short events between conversions may be missed. A one-second station value cannot be reconstructed exactly from this mode.

Run `python bench/diagnostic/transient_review.py <KD3-trace.txt>` to check a recorded trace. The summary reports consecutive-sample timing violations, hardware flags and a count of bus readings below 10.8 V. Each array shows minimum, mean and maximum. Select only a known powered interval to assess low voltage. The hardware flags do not themselves include a low bus check.
