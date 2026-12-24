"""Simulation A - does a low-cost wideband accelerometer catch early bearing faults?

1,600 synthetic 2-second recordings of a motor with a 6205 bearing at 1,480 rpm:
400 healthy (to set the alarm threshold for 1 % false alarms per capture) and
100 at each of 12 outer-race fault sizes. Every recording is passed through two
sensor models - ST IIS3DWB (6.3 kHz) and InvenSense MPU-6050 (260 Hz) - and the
SAME envelope-spectrum rule (kaan.dsp.extract_features -> 'bpfo').

Run:  python -m sims.sim_a_bearing
Synthetic signals built on stated assumptions - not field data.
"""
from __future__ import annotations

import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from kaan import bearing, dsp, signals, packet
from kaan.gateway.engine import Engine, ENV_RATIO_ALERT, HITS
from kaan.site import default_site
from sims import svgplot

SEED = 2026
RPM = 1480.0
BEARING = "6205"
N_HEALTHY = 400
N_PER_AMP = 100
AMPS_G = [0.01, 0.02, 0.03, 0.05, 0.08, 0.1, 0.2, 0.4, 0.8, 1.2, 1.6, 2.0]
FS_TRUE = 2 * 26667.0
DUR = 53760 / 26667.0            # 2.016 s (an FFT-friendly 53,760 samples at the IIS3DWB rate)
OUT = os.path.join(os.path.dirname(__file__), "results")


def _one(args):
    idx, amp = args
    rng = np.random.default_rng([SEED, idx])
    orders = bearing.orders_for(BEARING)
    x = signals.synth(rng, FS_TRUE, DUR, signals.MachineVib(shaft_hz=RPM / 60, bearing_amp_g=amp,
                                                           bearing_order=orders["bpfo"]))
    row = {"amp": amp, "true_rms": float(np.std(x))}
    for name in ("IIS3DWB", "MPU6050"):
        y, fs = signals.sense(rng, x, FS_TRUE, name)
        cfg = dsp.NodeConfig(shaft_hz=RPM / 60, orders=orders, bandwidth_hz=signals.SENSORS[name]["bw"])
        f = dsp.extract_features(y, fs, cfg)
        if name == "IIS3DWB":
            row["features"] = f
        row[name] = f["bpfo"]
        row[name + "_vel"] = f["vel_rms"]
    return row


def replay_gateway(rows: list[dict]) -> dict:
    """Independent, non-overlapping groups. Start each group with no alert history."""
    site = default_site()
    asset = next(a for a in site.assets if a.id == "W1")
    asset.rpm, asset.bearing, asset.node_id = RPM, BEARING, 103
    hits = alerts = 0
    for i, row in enumerate(rows):
        j = i % HITS
        if j == 0:
            engine = Engine(site)
        raw = packet.encode(asset.node_id, 10 * j, j, 3600, 35.0, row["features"])
        engine.ingest_health_packet(raw)
        hits += int(engine.health[engine.node_map[asset.node_id]].hits["bearing"] > 0)
        if j == HITS - 1:
            alerts += int(any(a["kind"] == "bearing" for a in engine.alerts))
    return {"captures": len(rows), "bpfo_hits_before_quantization": sum(
                int(r["IIS3DWB"] >= ENV_RATIO_ALERT) for r in rows),
            "packet_hits": hits, "groups": len(rows) // HITS, "alerts": alerts,
            "ungrouped": len(rows) % HITS}


def run(workers: int | None = None) -> dict:
    jobs = [(i, 0.0) for i in range(N_HEALTHY)]
    k = N_HEALTHY
    for a in AMPS_G:
        jobs += [(k + j, a) for j in range(N_PER_AMP)]
        k += N_PER_AMP
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=workers or max(1, (os.cpu_count() or 2) - 2)) as ex:
        rows = list(ex.map(_one, jobs, chunksize=20))
    healthy = [r for r in rows if r["amp"] == 0.0]
    res = {"n_recordings": len(rows), "bearing": BEARING, "rpm": RPM,
           "bpfo_hz": bearing.orders_for(BEARING)["bpfo"] * RPM / 60,
           "healthy_rms_g": float(np.mean([r["true_rms"] for r in healthy])),
           "amps_g": AMPS_G, "threshold": {}, "false_alarm_rate": {}, "detection": {}, "seconds": 0.0}
    for name in ("IIS3DWB", "MPU6050"):
        h = np.array([r[name] for r in healthy])
        thr = float(np.quantile(h, 0.99))
        res["threshold"][name] = thr
        res["false_alarm_rate"][name] = float(np.mean(h > thr))
        res["detection"][name] = [float(np.mean([r[name] > thr for r in rows if r["amp"] == a])) for a in AMPS_G]
    v_h = float(np.mean([r["IIS3DWB_vel"] for r in healthy]))
    v_2g = float(np.mean([r["IIS3DWB_vel"] for r in rows if r["amp"] == AMPS_G[-1]]))
    res["vel_rms_healthy_mm_s"] = v_h
    res["vel_rms_change_at_max_fault_pct"] = 100.0 * (v_2g - v_h) / v_h

    def first_full(name):
        d = res["detection"][name]
        for i, a in enumerate(AMPS_G):
            if all(v >= 0.995 for v in d[i:]):
                return a
        return None

    res["full_detection_from_g"] = {n: first_full(n) for n in ("IIS3DWB", "MPU6050")}
    res["gateway"] = {"threshold": ENV_RATIO_ALERT, "required_hits": HITS,
                      "sensor": "IIS3DWB", "healthy": replay_gateway(healthy),
                      "faults": [dict(amp_g=a, **replay_gateway([r for r in rows if r["amp"] == a]))
                                 for a in AMPS_G]}
    res["seconds"] = round(time.time() - t0, 1)
    return res


def report(res: dict) -> str:
    L = [f"Simulation A - {res['n_recordings']} recordings, {res['bearing']} bearing at {res['rpm']:.0f} rpm "
         f"(BPFO {res['bpfo_hz']:.1f} Hz), healthy background {res['healthy_rms_g']:.3f} g RMS",
         f"Alarm threshold (envelope peak / floor, 1 % false alarms on {N_HEALTHY} healthy captures): "
         f"IIS3DWB {res['threshold']['IIS3DWB']:.2f}, MPU6050 {res['threshold']['MPU6050']:.2f}", "",
         "  impact size (g)   IIS3DWB caught   MPU6050 caught"]
    for a, di, dm in zip(res["amps_g"], res["detection"]["IIS3DWB"], res["detection"]["MPU6050"]):
        L.append(f"  {a:>14.2f}   {100 * di:>12.0f} %   {100 * dm:>12.0f} %")
    fi, fm = res["full_detection_from_g"]["IIS3DWB"], res["full_detection_from_g"]["MPU6050"]
    L += ["", f"All tested single captures detected from: IIS3DWB {fi} g, MPU6050 {fm} g"
              + (f"  (MPU6050 needs ~{fm / fi:.0f}x stronger impacts)" if fi and fm else ""),
          f"ISO velocity RMS (10-1000 Hz) changed by {res['vel_rms_change_at_max_fault_pct']:+.1f} % at "
          f"{res['amps_g'][-1]} g - the classic severity number does not see early bearing faults.",
          "", "Gateway replay | IIS3DWB model | max of three quantized ratios >= "
          f"{res['gateway']['threshold']} for {res['gateway']['required_hits']} consecutive packets.",
          "Each group starts fresh. Leftover packets count only toward single-capture totals.",
          "  impact (g)  BPFO alone (unrounded)   packet hits    groups with bearing alert"]
    for r in [res["gateway"]["healthy"], *res["gateway"]["faults"]]:
        L.append(f"  {r.get('amp_g', 0):>10.2f}     {r['bpfo_hits_before_quantization']:>10}/{r['captures']} "
                 f"           {r['packet_hits']:>4}/{r['captures']}            {r['alerts']:>3}/{r['groups']}")
    L += ["Synthetic captures only. Healthy data reused for calibration. No field false-alert rate inferred.",
          f"(ran in {res['seconds']} s)"]
    return "\n".join(L)


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    res = run()
    with open(os.path.join(OUT, "sim_a.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=2)
    svgplot.line_chart(
        os.path.join(OUT, "sim_a.svg"), "Simulation A - single-capture outer-race detection by sensor model",
        [{"name": "IIS3DWB (6.3 kHz) - KAAN", "x": res["amps_g"], "y": [100 * v for v in res["detection"]["IIS3DWB"]], "color": svgplot.GREEN},
         {"name": "MPU6050 (260 Hz) - hobby-grade", "x": res["amps_g"], "y": [100 * v for v in res["detection"]["MPU6050"]], "color": svgplot.AMBER, "dash": True}],
        "impact size, g (log scale) - healthy background is about %.2f g RMS" % res["healthy_rms_g"], "% caught",
        x_log=True, y_max=100, x_ticks=[0.01, 0.03, 0.1, 0.2, 0.4, 0.8, 2.0],
        note="Synthetic signals on stated assumptions - not field data. 100 recordings per point; threshold = 1 % false alarms on 400 healthy.")
    text = report(res)
    with open(os.path.join(OUT, "sim_a.txt"), "w", encoding="utf-8") as fh:
        fh.write(text + "\n")
    sys.stdout.reconfigure(encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
