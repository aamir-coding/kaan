"""Health-node battery life, projected from datasheet currents.

The prototype gate is ">= 1 year of battery, projected from MEASURED current".
Until the bench rig exists these are datasheet-typical figures: replace the
numbers in PARTS with what the power profiler shows and re-run.

Run:  python -m sims.battery_model
"""
from __future__ import annotations

import json
import math
import os
import sys

PARTS = {
    "battery_mah": 3000.0,            # one 3.6 V lithium cell; the deck's "3,000 mAh cell"
    "usable_fraction": 0.80,          # self-discharge, cold, cut-off voltage
    "shelf_life_years": 10.0,         # lithium thionyl chloride cells are rated for about 10 years
    "sleep_ua": 6.0,                  # MCU stop mode + RTC, radio asleep, regulator; sensor rail switched off
    "sensor_ma": 1.1,                 # IIS3DWB, all axes, 26.7 kHz
    "sensor_s": 2.2,                  # 2 s capture + settling
    "mcu_active_ma": 6.0,             # low-power MCU (nRF52 / STM32L4 class) at full speed
    "mcu_active_s": 4.0,              # capture (2.2 s) + feature extraction (measured on the bench later)
    "tx_ma": 45.0,                    # SX1262 at +14 dBm
    "lorawan_overhead_bytes": 13,
    "payload_bytes": 45,
}


def lora_airtime_s(payload: int, sf: int, bw: float = 125e3, cr: int = 1, preamble: int = 8) -> float:
    """Semtech AN1200.13 time-on-air, explicit header, CRC on."""
    t_sym = (2 ** sf) / bw
    de = 1 if (sf >= 11 and bw == 125e3) else 0
    n = 8 + max(math.ceil((8 * payload - 4 * sf + 28 + 16) / (4 * (sf - 2 * de))) * (cr + 4), 0)
    return (preamble + 4.25) * t_sym + n * t_sym


def life_years(interval_min: float, sf: int, p: dict = PARTS) -> dict:
    air = lora_airtime_s(p["payload_bytes"] + p["lorawan_overhead_bytes"], sf)
    mas = p["sensor_ma"] * p["sensor_s"] + p["mcu_active_ma"] * p["mcu_active_s"] + p["tx_ma"] * air      # mA.s per capture
    period = interval_min * 60.0
    avg_ma = mas / period + p["sleep_ua"] / 1000.0
    hours = p["battery_mah"] * p["usable_fraction"] / avg_ma
    years = min(hours / 8760.0, p["shelf_life_years"])      # no cell outlives its own shelf life
    return {"interval_min": interval_min, "sf": sf, "airtime_s": air, "airtime_pct": 100 * air / period,
            "mas_per_capture": mas, "avg_ua": avg_ma * 1000, "years": years}


def main() -> None:
    rows = [life_years(i, sf) for i in (10, 30, 60) for sf in (7, 10)]
    # This airtime calculation reflects raw LoRa. A board lifetime needs measured board currents.
    firmware = {"interval_min": 10, "sf": 9, "payload_bytes": PARTS["payload_bytes"],
                "airtime_s": lora_airtime_s(PARTS["payload_bytes"], 9), "years": None}
    L = ["Hypothetical low-power MCU + LoRaWAN only. These are NOT Heltec board lifetimes.",
         f"Cell {PARTS['battery_mah']:.0f} mAh, {100 * PARTS['usable_fraction']:.0f} % usable, sleep {PARTS['sleep_ua']} uA, "
         f"packet {PARTS['payload_bytes']} + {PARTS['lorawan_overhead_bytes']} bytes", "",
         "  capture every   spreading   airtime    share of air   average    battery life"]
    for r in rows:
        L.append(f"  {r['interval_min']:>9.0f} min   SF{r['sf']:<8} {1000 * r['airtime_s']:>6.0f} ms   {r['airtime_pct']:>9.3f} %   "
                 f"{r['avg_ua']:>6.0f} uA   {r['years']:>6.1f} years")
    L += ["", f"Firmware scenario: 10 minutes, raw LoRa SF9, 45 bytes, estimated air time {firmware['airtime_s'] * 1000:.0f} ms.",
          "Board lifetime unknown. Measure sleep, capture, processing and transmit currents before projecting it."]
    text = "\n".join(L)
    out = os.path.join(os.path.dirname(__file__), "results")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "battery.json"), "w", encoding="utf-8") as fh:
        json.dump({"scenario": "hypothetical low-power MCU with LoRaWAN", "parts": PARTS, "rows": rows, "firmware": firmware}, fh, indent=2)
    with open(os.path.join(out, "battery.txt"), "w", encoding="utf-8") as fh:
        fh.write(text + "\n")
    sys.stdout.reconfigure(encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
