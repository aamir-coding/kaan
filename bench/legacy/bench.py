"""Isolated, read-only bench harness. Run from the extracted kit. No server or persistent ledger."""
import argparse
import csv
from datetime import datetime
import json
import math
from pathlib import Path
import time

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from kaan.gateway.engine import Engine
from kaan.site import Asset, Site

SECONDS = 960


def check(condition, text):
    if not condition:
        raise ValueError(text)


def parse_csv(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        data = csv.reader(f, strict=True)
        check(next(data, []) == ["second", "watts"], "Header must be second,watts")
        watts = []
        for sec, row in enumerate(data):
            check(len(row) == 2 and row[0] == str(sec), f"Missing, duplicate or wrong second {sec}")
            w = float(row[1])
            check(math.isfinite(w) and 0 <= w <= 1e6, f"Bad W at {sec}")
            watts.append(w)
        check(len(watts) == SECONDS, "Expected 960 one-second means, 0 through 959")
        return watts


class Run:
    def __init__(self, rated, mode):
        check(math.isfinite(rated) and 0 < rated <= 1e6, "Check rated watts")
        self.mode = mode
        self.rated = rated
        self.samples = []
        self.ack = None
        # Map elapsed test minutes 0..14 to a scheduled break. Minute 15 closes it.
        self.eng = Engine(Site(id="test", name="Isolated bench", baseline_days=0,
            assets=[Asset("B1", "Bench load", "fan" if mode=="USB" else "machine",
                          rated/1000, "TEST")], shifts=[(0, 60)], breaks=[(0, 15)]))

    def step(self, watts):
        check(math.isfinite(watts) and 0 <= watts <= 1e6, "Invalid reading")
        self.samples.append(watts)
        n = len(self.samples)
        if n % 60 == 0:
            self.eng.ingest_energy_block(n//60-1, [[sum(self.samples[-60:])/60000]])
            return True
        return False

    def done(self, operator):
        check(operator and operator.strip(), "Need a named operator")
        check(self.eng.alerts and self.eng.alerts[0]["status"]=="open" and self.ack is None,
              "No open alert")
        self.eng.ack_alert(self.eng.alerts[0]["id"], operator.strip())
        self.ack = len(self.samples)

    def result(self):
        check(len(self.samples) == SECONDS, "Incomplete run")
        rows = self.eng.ledger.rows
        return dict(source=self.mode, rated_w=self.rated, threshold_w=.05*self.rated,
                    elapsed_done_s=self.ack, break_Wh=sum(self.samples[:900])/3600,
                    estimate_Wh=sum(r["kwh_saved"] for r in rows)*1000,
                    statuses=[a["status"] for a in self.eng.alerts], bench_only_rows=rows)


def replay(ws, rated, second=None, operator=None):
    run = Run(rated, "CSV replay")
    for w in ws:
        run.step(w)
        if len(run.samples) == second:
            run.done(operator)
    return run.result()


def frame(line):
    tag, index, ms, v, current, watts = line.decode("ascii").strip().split(",")
    v, current, watts = map(float, (v, current, watts))
    check(tag == "K" and 10.8 <= v <= 13.2 and -.003 <= current <= 1
          and 0 <= watts <= 13.2, "Invalid fan reading or supply")
    return int(index), int(ms), v, current, watts


def read_serial(args, out):
    import serial
    import msvcrt
    run = Run(args.rated_w, "USB")
    with serial.Serial(args.port, 115200, timeout=3) as port, (out/"serial.txt").open("x") as raw:
        started = time.monotonic()
        last = None
        while len(run.samples) < (15 if args.probe else SECONDS):
            line = port.readline()
            raw.write(repr(line)+"\n")
            raw.flush()
            if last is None and not line.startswith(b"K,") and time.monotonic()-started < 10:
                continue
            check(line.endswith(b"\n"), "Timeout or partial line")
            n, ms, v, amps, w = frame(line)
            if last is None:
                first_ms, first_wall = ms, time.monotonic()
            else:
                check(n == last[0]+1 and 950 <= ms-last[1] <= 1050, "Gap, reset or timing fault")
                check(abs(ms-first_ms-1000*len(run.samples)) <= 100 and
                      abs(time.monotonic()-first_wall-len(run.samples)) < 2, "Timing drift")
            last = n, ms
            run.step(w)
            if not args.probe:
                while msvcrt.kbhit():
                    key = msvcrt.getwch()
                    if key in ("d", "D") and run.ack is None:
                        if run.eng.alerts and run.eng.alerts[0]["status"] == "open":
                            run.done(args.by)
                        else:
                            print("Ignored D. No open alert.")
            status = run.eng.alerts[0]["status"] if run.eng.alerts else "waiting"
            print(f"{len(run.samples):3d} s | {v:6.3f} V  {amps:7.4f} A  {w:7.4f} W  {status}  Done={run.ack}", flush=True)
    if args.probe:
        print("Probe only. No test result.")
        return None
    with (out/"readings.csv").open("x", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["second","watts"])
        writer.writerows(enumerate(run.samples))
    return run.result()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--port", help="Windows USB serial port")
    src.add_argument("--csv", type=Path)
    ap.add_argument("--rated-w", required=True, type=float)
    ap.add_argument("--by")
    ap.add_argument("--done-sec", type=int)
    ap.add_argument("--probe", action="store_true")
    a = ap.parse_args()
    if a.done_sec is not None:
        check(a.csv and 180 <= a.done_sec < 900, "Only use --done-sec 180..899 in CSV replay")
    check(not a.probe or a.port, "Probe requires USB")
    if (a.port and not a.probe) or a.done_sec is not None:
        check(a.by and a.by.strip(), "Give --by with operator name")
    out = Path("runs") / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    out.mkdir(parents=True)
    print("Bench only. No external ledger. Output:", out)
    if a.port:
        result = read_serial(a, out)
    else:
        import shutil
        shutil.copyfile(a.csv, out/"readings.csv")
        result = replay(parse_csv(out/"readings.csv"), a.rated_w, a.done_sec, a.by)
    if result is not None:
        result["input"] = str(a.csv or a.port)
        text = json.dumps(result, indent=2, allow_nan=False)
        (out/"result.json").write_text(text, encoding="utf8")
        print(text)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, csv.Error, KeyError, ImportError) as exc:
        raise SystemExit(f"INVALID RUN. No result. {exc}")
