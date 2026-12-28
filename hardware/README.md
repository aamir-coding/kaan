# FAN1 · design and acceptance

**FAN1 hold · 28 December.** Do not run further powered tests on this unit until the startup voltage drop is checked and resolved. See the [record and technician brief](sessions/2026-12-28/README.md). Hardware-free rehearsal remains available.

**28 December 2026** · See the [FAN1 session log](sessions/2026-12-28/README.md) for board identification and diagnostic measurements. The operator reports a prior check of the fuse and wiring. Reference comparison, endurance and recorded live trials remain open. This is the proposed circuit from the 20 December design. Confirm the actual board and routing before use. Record any substitutions in the [acceptance record](acceptance.md).

The team selected a guarded DC fan to exercise one part of the product with a real load. The experiment asks whether a manual intervention, a measured stop and a named acknowledgement agree. The instrument sees the fan branch. Laptop, adapter losses and ESP32 consumption are outside the measurement boundary. The fan cannot establish bearing sensitivity, mechanical output, three-phase power, or a 0.5% repair improvement.

## Electrical design

```text
Isolated 12 V adapter
 centre + ── F1 ── J1+ ──── VIN+ [INA219 R100] VIN− ── J2-1 ── S1 ── J2-2 ── J2-3 ── FAN +
                    │
              D1 ∥ C1 ∥ C2
                    │
 sleeve − ──────── J1− ────────────────────────────────────────────── J2-4 ── FAN −
                    └──── common ground to INA219 GND and ESP32 GND

Laptop USB ── ESP32 DevKit            INA219 logic header
                 3V3 ───────────────── VCC
              GPIO21 ───────────────── SDA
              GPIO22 ───────────────── SCL
                 GND ───────────────── GND
```

F1 is in the positive lead near the socket. S1 is the manual switch **downstream** of the sensor. In the intended wiring VIN− stays near 12 V when the fan is off. This makes a genuine stop distinguishable from lost supply. D1, C1 and C2 are parallel branches on the fused rail. D1's band and C1's positive terminal face J1+. The ESP32 receives USB power only. Keep 12 V off the logic pins. No software output drives S1.

## Planned materials and budget

| Item | Design specification | Quantity | Estimated ₹ |
|---|---|---:|---:|
| Controller | Classic ESP32-WROOM-32 DevKit, 30 pins, USB serial | 1 | 399 |
| Current monitor | INA219 breakout, R100 (0.100 Ω), address 0x40 | 1 | 109 |
| Fan | 12 V DC, two wires, 80 mm, check label current | 1 | 239 |
| Adapter | Enclosed regulated isolated 12 V 1 A, centre-positive 5.5 × 2.1 mm | 1 | 369 |
| Guards | Both fan faces | 2 | 90 |
| S1 | Manual SPST, DC rated at least 2 A at 12 V | 1 | 40–80 |
| F1 | Holder, T500mA slow-blow fuse with suitable DC rating and spare | 1 set | 80–230 |
| Wiring | DC socket, 2- and 4-way terminals, 22 AWG power leads, logic leads, insulation | 1 set | 100–220 |
| Board | Perfboard, headers, P6KE15A, 100 µF 25 V and 100 nF | 1 set | 50–150 |
| Mounting | Insulated base, brackets, fasteners, spacers, cover and strain relief | 1 set | 150–350 |
| USB | Compatible data cable | 1 | 80–180 |

The eleven specified lines sum to ₹1,706–2,416. Adding ₹100–300 for local price differences and shipping gives ₹1,806–2,716 before contingency. Reconcile the final amount against receipts before quoting actual spend. The team budget was ₹3,000 including assembly.

## Verification gates

1. Have a competent technician inspect the disconnected assembly, fuse, polarity, continuity, wiring, mounting, guards, cover and insulation. Do not open the mains adapter. Isolate USB and adapter before wiring changes. Do not run with a loose fan or exposed blades.
2. Identify the controller, flash size and shunt. Preserve the current sketch. After clearance, connect USB with S1 OFF and the adapter unplugged. Confirm the port and serial format. Continue with the [station procedure](../bench/README.md).
3. With the approved adapter connected and S1 OFF, check 11.5–12.5 V, current within ±2 mA and stationary blades after coast-down. ON should give positive current and power. Stop on unusual heat, rubbing, smoke, unstable wiring or loss of readings.
4. Ask the technician to compare three steady ON readings with an independent meter suitable for startup and operating current. Only the technician inserts the meter in series, while de-energised. Never put a current input across the supply. Record range, resolution and uncertainty. A coarse range leaves the comparison pending. Target absolute difference ≤5% of each reference reading. This is a functional comparison at one load.
5. Restore normal wiring with both supplies disconnected. After inspection, log five minutes continuously ON and ten OFF/ON cycles, allowing full settling. Record resets, vibration, heat and signal gaps. Preserve failed checks. An electrician or technician must resolve any unsafe observation before continuing.

## What would establish a repair improvement?

The separate laboratory route needs repeatable load points, torque and speed, before/after input power and a declared measurement budget. Use the [reference plan](../docs/REFERENCE_INVESTIGATION.md), [template](../docs/reference/blank.csv) and [read-only reviewer](../tools/review_reference.py). A second power meter alone cannot exclude shared load changes. The [industrial hardware review](../docs/HARDWARE_REVIEW.md) covers the proposed larger system. Keep the FAN1 circuit away from industrial panels.

Component references include the [TI INA219 documentation](https://www.ti.com/product/INA219) and [Espressif development board guide](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32/esp32-devkitc/user_guide.html). Confirm the exact board variant against its own pinout.
