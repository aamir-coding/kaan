"""The KAAN site gateway engine.

Readings go in; alerts, a savings ledger and per-motor scores come out.
Everything here runs offline on a Pi-class computer.

Energy side (panel nodes, one kW / PF reading per motor per minute)
  * running with nothing to do: on during a break, after the shift, overnight
  * compressed-air leak-down: compressor power in breaks, when nobody uses air
  * flexible loads running in the peak tariff window
  * a motor drawing more than its own normal for the same work (after baseline)

Health side (health nodes, one 45-byte feature packet per capture)
  * ISO 20816-3 vibration zone, with a 1x / 2x diagnosis
  * bearing defect frequencies in the envelope spectrum
  * temperature
  * per-motor anomaly score against its own two-week baseline

An alert needs 3 hits in a row. A saving is credited only when a person
acknowledged the alert AND the meter saw the result (two keys).
"""
from __future__ import annotations

import math
import os
import pickle
import threading
from collections import deque

import numpy as np

from .. import packet
from ..bearing import iso_zone, zone_limits, zone_standard
from ..site import BREAK, DAY, PROD, SHUT, WEEK, Site
from .ledger import Ledger
from . import compressor, repair_history, repair_matching, uncertainty

IDLE_KINDS = ("break_idle", "after_shift", "overnight")
ZONE_KINDS = ("misalignment", "unbalance", "vibration")
HITS = 3                    # consecutive positive readings / captures before an alert
ENV_RATIO_ALERT = 3.2       # envelope peak / floor; simulation A puts the 1 % false-alarm point at 2.7
UNLOAD_FRAC = 0.30          # unloaded screw compressor draw, fraction of full load (BEE: 25-35 %)
LEAK_DUTY_ALERT = 0.10      # leak-down above 10 % of compressor capacity
LEAK_MODEL_CAP = 1.5        # production-hour leak credit: at least the leak-down figure, at most 1.5x it
ACK_WINDOW = 15             # minutes between "done" and the meter seeing it (either order)
DEFAULT_OVERRUN = 45        # minutes, until the baseline has measured the site's own
RING = 2 * DAY
MEASURE_OF = {"leak": ("leak_repair", "leak_repair"), "misalignment": ("kw_drop", "alignment_fix"),
              "unbalance": ("kw_drop", "balance_fix"), "vibration": ("kw_drop", "vibration_fix"),
              "drawing_more": ("kw_drop", "repair"), "peak_shift": ("peak_shift", "peak_shift")}
ANOM_FEATS = ("vel_rms", "hf_rms", "acc_rms", "kurtosis", "env_max", "temp_c")


class DayAgg:
    """Per-asset totals for one calendar day."""

    def __init__(self, n: int):
        z = lambda: np.zeros(n)
        self.kwh, self.cost, self.peak_kwh, self.solar_kwh, self.on_min = z(), z(), z(), z(), z()
        self.np_break, self.np_after, self.np_cost = z(), z(), z()
        self.prod_kw, self.prod_min = z(), z()
        self.incomplete: set[int] = set()  # no full-day comparison for these meters
        self.units = 0.0
        self.prod_minutes = 0
        self.matched_hours = set()
        self.match_line = None
        self.match_invalid = False
        self.matched_minutes = 0
        self.matched_units = 0.
        self.comp_break_kw = 0.0
        self.comp_break_n = 0
        self.leak_kw = None       # compressor power in breaks, above the unloaded level
        self.leak_duty = None


class HealthState:
    def __init__(self):
        self.hist: deque = deque(maxlen=2500)
        self.base: dict | None = None
        self.learn_from = 0            # the motor's "own normal" is learned from captures in this window
        self.learn_to = 0
        self.hits = {"zone": 0, "bearing": 0, "temp": 0, "anom": 0}
        self.clear = {"zone": 0, "bearing": 0, "temp": 0, "anom": 0}
        self.cooldown = {"zone": -1, "bearing": -1, "temp": -1, "anom": -1}
        self.zone = None
        self.health = None
        self.anomaly = 0.0
        self.last: dict | None = None
        self.last_seen = None
        self.battery_mv = None


def operator_name(value: object) -> str:
    """Validate operator input at entry, before any side effects on the plant."""
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= 60:
        raise ValueError("Provide a non-blank operator name of up to 60 characters")
    return value.strip()


class Engine:
    def __init__(self, site: Site, db=None, store_raw: bool = True, credit_requires_ack: bool = True):
        self.site = site
        self.db = db
        self.store_raw = store_raw and db is not None
        if not credit_requires_ack:
            raise ValueError("savings always require an operator acknowledgement")
        self.lock = threading.RLock()
        A = self.A = len(site.assets)
        self.idx = site.asset_index()
        self.ids = [a.id for a in site.assets]
        self.rated = np.array([a.rated_kw for a in site.assets])
        self.rated_in = np.array([a.rated_kw / a.eff for a in site.assets])
        self.on_thr = 0.05 * self.rated
        exempt = np.array([a.role == "flexible" for a in site.assets])
        off_brk = np.array([a.off_in_breaks for a in site.assets])
        self.np_mask = {PROD: np.zeros(A, bool), BREAK: off_brk & ~exempt, SHUT: ~exempt}
        self.comp = np.array([i for i, a in enumerate(site.assets) if a.role == "compressor"], dtype=int)
        self.lead = int(self.comp[np.argmax(self.rated[self.comp])]) if self.comp.size else None
        self._order_pair()
        self.flex = [i for i, a in enumerate(site.assets) if a.role == "flexible"]
        self.baseline_end = site.baseline_days * DAY
        self.ledger = Ledger(site.tariff.co2_kg_per_kwh, db)

        self.t = -1
        self.kw = np.zeros(A)
        self.pf = np.zeros(A)
        self.on = np.zeros(A, bool)
        self.nonprod = np.zeros(A, bool)
        self.kwh_total = np.zeros(A)
        self.waste_total = np.zeros(A)
        self.last_energy_t = np.full(A, -1, dtype=np.int64)      # last minute each motor's meter reported
        self.silent: dict[int, set] = {}       # recent minute -> motors whose meter said nothing (late data may fill it)
        self.late_booked = 0                   # late minutes whose energy was booked after all
        self.stale_minutes = 0                 # readings for minutes already closed, with nothing to fill: set aside
        self.ring = np.zeros((RING, A), dtype=np.float32)
        self.days: dict[int, DayAgg] = {}
        self.cur_day = None
        self.cur: DayAgg | None = None

        # running-with-nothing-to-do episodes
        self.ep_active = np.zeros(A, bool)
        self.ep_alerted = np.zeros(A, bool)
        self.ep_start = np.zeros(A, dtype=np.int64)
        self.ep_n = np.zeros(A)
        self.ep_kwsum = np.zeros(A)
        self.ep_kind: list = [None] * A
        self.ep_alert: list = [None] * A
        self.episodes: list[dict] = []
        self.baseline_overruns: dict[int, list] = {i: [] for i in range(A)}
        self.pending: dict[int, dict] = {}

        self.alerts: list[dict] = []
        self._new_alerts: list[dict] = []
        self.measures: list[dict] = []
        self.leads: list[dict] = []
        self.baseline: dict | None = None
        self.leak_hits = 0
        self.peak_hits = {i: 0 for i in self.flex}

        # hourly energy-vs-throughput model
        self.hr_kw = np.zeros(A)
        self.hr_min = np.zeros(A)
        self.hr_prod_minutes = 0
        self.hours: dict[int, tuple] = {}
        self.e_base: dict[int, list] = {i: [] for i in range(A)}
        self.e_model: dict[int, tuple] = {}
        self.e_hits = np.zeros(A, dtype=int)
        self.e_score = np.zeros(A)
        # compressed-air system power per production hour: (hour, output rate, kW, production minutes)
        self.comp_hours: deque = deque(maxlen=24 * 60)

        # health nodes: node id 101.. in asset order
        self.node_map: dict[int, int] = {}
        self.health: dict[int, HealthState] = {}
        n = 0
        for i, a in enumerate(site.assets):
            if a.critical:
                self.node_map[getattr(a, "node_id", None) or 101 + n] = i
                self.health[i] = HealthState()
                self.health[i].learn_to = self.baseline_end
                n += 1
        from .commission import Commissioning
        self.comm = Commissioning(site)
        if db is not None:
            db.write_site(site)

    def _order_pair(self):
        # Site files may list the smaller trim unit before the lead machine.
        if self.comp.size == 2 and self.comp[0] != self.lead:
            self.comp = self.comp[::-1].copy()

    # ================================================================== energy
    def ingest_energy_block(self, t0: int, kw: np.ndarray, pf: np.ndarray | None = None) -> None:
        """kw, pf: arrays [minutes, assets]; one row per minute starting at t0."""
        kw = np.atleast_2d(np.asarray(kw, dtype=np.float64))
        pf = np.zeros_like(kw) if pf is None else np.atleast_2d(np.asarray(pf, dtype=np.float64))
        with self.lock:
            for i in range(kw.shape[0]):
                t = t0 + i
                if t <= self.t:
                    self.stale_minutes += 1       # duplicates / out-of-order minutes are not re-run
                    continue
                self._minute(t, kw[i], pf[i])

    def book_late(self, t: int, a: int, kw: float) -> bool:
        """A meter that was silent at minute t sends its buffered reading later (the panel node keeps
        10 minutes through a Wi-Fi drop). Book the energy into that day's totals; raise no alerts and
        change no ledger row, because nobody could have acted on it at the time."""
        with self.lock:
            s = self.silent.get(int(t))
            if not s or a not in s or not np.isfinite(kw):
                self.stale_minutes += 1
                return False
            s.discard(a)
            agg = self.days.get(int(t) // DAY)
            if agg is None:
                return False
            e = max(float(kw), 0.0) / 60.0
            agg.kwh[a] += e
            agg.cost[a] += e * self.site.rate(int(t))
            self.ring[int(t) % RING, a] = kw
            self.late_booked += 1
            return True

    def _minute(self, t: int, kw: np.ndarray, pf: np.ndarray) -> None:
        site = self.site
        mw = t % WEEK
        mode = int(site.week_mode[mw])
        day = t // DAY
        gap = t != self.t + 1
        if gap:
            if self.cur_day is not None and (self.t + 1) // DAY == self.cur_day:
                self.cur.incomplete.update(range(self.A))
            self.hr_kw.fill(0)
            self.hr_min.fill(0)
            self.hr_prod_minutes = 0
            self.e_hits.fill(0)
        if day != self.cur_day:
            self._rollover(day, t)
        agg = self.cur
        if gap and t % DAY:
            agg.incomplete.update(range(self.A))
        missing = ~np.isfinite(kw)
        if missing.any():
            # A meter that says nothing confirms nothing. Hold each silent motor's last known state
            # (so a dropped panel node can never look like a switch-off) and book no energy for it.
            held = np.where(missing, self.kw, kw)
            kw = np.where(missing, 0.0, kw)
            self.silent[t] = set(np.flatnonzero(missing).tolist())
            agg.incomplete.update(self.silent[t])
            self.e_hits[missing] = 0
            for old in [k for k in self.silent if k < t - 30]:
                del self.silent[old]
            pf = np.where(np.isnan(pf), 0.0, pf)
            self.last_energy_t[~missing] = t
        else:
            held = kw
            self.last_energy_t[:] = t
        on = kw > self.on_thr
        e = kw / 60.0
        rate = site.week_rate[mw]
        agg.kwh += e
        agg.cost += e * rate
        self.kwh_total += e
        if site.week_peak[mw]:
            agg.peak_kwh += e
        if site.week_solar[mw]:
            agg.solar_kwh += e
        agg.on_min += on
        nonprod = on & self.np_mask[mode]
        if mode == PROD:
            agg.prod_kw += kw * on
            agg.prod_min += on
            agg.prod_minutes += 1
            self.hr_kw += kw * on
            self.hr_min += on
            self.hr_prod_minutes += 1
        else:
            w = e * nonprod
            if mode == BREAK:
                agg.np_break += w
                if self.comp.size:
                    agg.comp_break_kw += float(kw[self.comp].sum())
                    agg.comp_break_n += 1
            else:
                agg.np_after += w
            agg.np_cost += w * rate
            self.waste_total += w

        # A held value keeps the display stable but is never evidence of a hit or stop.
        if self.ep_active.any() and (gap or missing.any()):
            interrupted = self.ep_active if gap else self.ep_active & missing
            for a in np.flatnonzero(interrupted):
                self._ep_end(int(a), self.t + 1, True, interrupted=True)
        if nonprod.any() or self.ep_active.any():
            started = nonprod & ~self.ep_active
            if started.any():
                for a in np.flatnonzero(started):
                    self._ep_start(int(a), t, mode)
            self.ep_kwsum += held * nonprod
            self.ep_n += nonprod
            ended = self.ep_active & ~nonprod
            if ended.any():
                for a in np.flatnonzero(ended):
                    self._ep_end(int(a), t, bool(on[a]))
            due = self.ep_active & ~self.ep_alerted & (self.ep_n >= HITS)
            if due.any():
                for a in np.flatnonzero(due):
                    self._ep_alert(int(a), t)
        if self.pending:
            for aid, info in list(self.pending.items()):
                a = info["asset"]
                if "end" not in info:
                    if info.get("lead_only") and (missing[self.comp[1]] or on[self.comp[1]]):
                        info["lead_only"] = False
                    if t > info["t_off"] and (gap or missing[a]):
                        info.update(end=self.t + 1, ended_by="meter_gap")
                    elif on[a]:
                        info.update(end=t, ended_by="restart")
                    elif t + 1 >= info["expected"]:
                        info.update(end=info["expected"], ended_by="limit")
                self._settle_idle(self.alerts[aid - 1], info, t)

        self.ring[t % RING] = kw
        if self.store_raw:
            ids, tot = self.ids, self.kwh_total
            self.db.add_energy([(t, ids[a], round(float(kw[a]), 3), round(float(tot[a]), 3), round(float(pf[a]), 3))
                                for a in range(self.A)])
        self.kw, self.pf, self.on, self.nonprod, self.t = held, pf, held > self.on_thr if missing.any() else on, nonprod, t
        if t % 60 == 59:
            self.hours[t - 59] = (self.hr_kw.copy(), self.hr_min.copy(), self.hr_prod_minutes)
            self.hr_kw[:] = 0
            self.hr_min[:] = 0
            self.hr_prod_minutes = 0
            if len(self.hours) > 72:
                self.hours.pop(min(self.hours))

    # ---------------------------------------------------------------- episodes
    def _ep_start(self, a: int, t: int, mode: int) -> None:
        self.ep_active[a] = True
        self.ep_alerted[a] = False
        self.ep_start[a] = t
        self.ep_n[a] = 0
        self.ep_kwsum[a] = 0.0
        self.ep_alert[a] = None
        if mode == BREAK:
            self.ep_kind[a] = "break_idle"
        else:
            self.ep_kind[a] = "overnight" if self.site.assets[a].after_hours == "overnight" else "after_shift"

    def _overruns(self, a: int) -> list:
        """Baseline after-shift overrun lengths: this motor's own if there are enough, else the site's."""
        own = self.baseline_overruns[a]
        return own if len(own) >= 5 else [d for v in self.baseline_overruns.values() for d in v]

    def median_overrun(self, a: int) -> float:
        pool = self._overruns(a)
        return float(np.median(pool)) if len(pool) >= 3 else float(DEFAULT_OVERRUN)

    def _remaining(self, a, elapsed, now, evidence=None):
        # Only completed, unassisted runs teach natural duration. Wait out
        # late acknowledgements. Pool sparse histories across the site.
        own = list(self.baseline_overruns[a])
        pool = [d for v in self.baseline_overruns.values() for d in v]
        for ep in reversed(self.episodes):
            if ep["end"] < now - 28 * DAY or ep["end"] <= self.baseline_end:
                break
            if (ep["kind"] != "after_shift" or ep["ended_by"] != "switch_off" or
                    ep["end"] + ACK_WINDOW >= now):
                continue
            aid = ep["alert_id"]
            if aid and self.alerts[aid - 1]["ack_t"] is not None:
                continue
            pool.append(ep["minutes"])
            if ep["asset"] == a:
                own.append(ep["minutes"])
        return uncertainty.overrun(own if len(own) >= 20 else pool, elapsed, DEFAULT_OVERRUN,
                                   typical=getattr(self.site, "typical_overrun_min", None),
                                   profile=getattr(self.site, "overrun_profile", None), evidence=evidence)

    def overrun_remaining(self, a: int, elapsed: float) -> float:
        point, allowance, _ = self._remaining(a, elapsed, self.t + 1)
        return max(0., point - allowance)

    def _ep_alert(self, a: int, t: int) -> None:
        self.ep_alerted[a] = True
        if t < self.baseline_end:
            return                                 # baseline: measure, change nothing
        kind = self.ep_kind[a]
        start = int(self.ep_start[a])
        kw_mean = float(self.ep_kwsum[a] / max(self.ep_n[a], 1))
        if kind == "after_shift":
            med = self.median_overrun(a)
            expected = int(round(t + self.overrun_remaining(a, t - start)))
        else:
            med = None
            # to the end of the break, or to the next morning. A motor left on before a
            # holiday is credited only to the next morning: conservative, and it does not
            # assume the plant would have let it run all weekend.
            expected = min(self.site.next_production(t), self.site.next_morning(t))
        cost = self.site.cost(t, max(expected, t), kw_mean)
        al = self._alert(kind, a, t, "warn", {
            "kw": round(kw_mean, 1), "since": start, "until": expected, "cost": round(cost),
            "median": None if med is None else round(med), "is_compressor": self.site.assets[a].role == "compressor"})
        al["expected_end"] = expected
        self.ep_alert[a] = al["id"]

    def _ep_end(self, a: int, t: int, still_on: bool, interrupted: bool = False) -> None:
        self.ep_active[a] = False
        kind = self.ep_kind[a]
        start = int(self.ep_start[a])
        n = max(float(self.ep_n[a]), 1.0)
        kw_mean = float(self.ep_kwsum[a] / n)
        kwh = float(self.ep_kwsum[a] / 60.0)
        ep = {"asset": a, "kind": kind, "start": start, "end": t, "minutes": t - start, "kw": kw_mean, "kwh": kwh,
              "rupees": self.site.cost(start, t, kw_mean), "ended_by": "meter_gap" if interrupted else "window_end" if still_on else "switch_off",
              "alert_id": self.ep_alert[a]}
        self.episodes.append(ep)
        if t <= self.baseline_end and kind == "after_shift" and not still_on:
            self.baseline_overruns[a].append(t - start)
        aid = self.ep_alert[a]
        if aid is None:
            return
        al = self.alerts[aid - 1]
        al["wasted_kwh"] = round(kwh, 2)
        if still_on:
            self._set_status(al, "missed")
            return
        expected = al["expected_end"]
        extra = {}
        if kind == "after_shift":
            point, allowance, count = self._remaining(a, t - start, t, extra)
            expected = min(t + round(max(0., point - allowance)), self.site.next_production(t))
            extra.update(remaining_point_min=point, allowance_min=allowance, samples=count)
        elif kind == "overnight" and a == self.lead and len(self.comp) == 2 and 0 < t - start < RING:
            trim = self.comp[1]
            extra["lead_only"] = bool(np.all(self.ring[np.arange(start, t) % RING, trim] <= self.on_thr[trim]))
        self.pending[aid] = {"t_off": t, "kw": kw_mean, "expected": expected, "kind": kind, "asset": a, **extra}

    def _overnight_reference(self, info):
        """Pre-intervention reference for a confirmed overnight lead stop.

        The leak estimate only covers *running* minutes. If today's meters
        corroborated a repair, the observed pre-stop power is already lower.
        Use one combined reference bounded by observed pre-repair break draw.
        """
        if info["kind"] != "overnight" or info["asset"] != self.lead or not info.get("lead_only"):
            return 0., None
        day = info["t_off"] // DAY
        for m in reversed(self.measures):
            if m.get("staging") and m["asset"] == self.lead and m["t"] < info["t_off"]:
                if m.get("verified_day") != day or m["delta"] <= 0:
                    return 0., None
                limit = m["staging"]["before"] * m["lead_full_kw"]
                return max(0., min(m["delta"], limit - info["kw"])), m["id"]
        return 0., None

    def _settle_idle(self, al: dict, info: dict, now: int) -> None:
        """Keep the stop provisional until both keys and a closed interval exist.

        Stop and acknowledgement can arrive in either order. Freeze the first
        observed end even if the acknowledgement arrives after a restart.
        """
        aid, t_off = al["id"], info["t_off"]
        ack = al["ack_t"]
        if ack is None and now <= t_off + ACK_WINDOW:
            return
        if not al["ack_by"] or ack is None or abs(ack - t_off) > ACK_WINDOW:
            self.pending.pop(aid)
            self._set_status(al, "unconfirmed")
            return
        if "end" not in info:
            if al["status"] != "verifying":
                self._set_status(al, "verifying")
            return
        exp = info["end"]
        minutes = max(0, exp - t_off)
        restored, measure = self._overnight_reference(info)
        reference = info["kw"] + restored
        kwh = reference * minutes / 60.0
        rupees = self.site.cost(t_off, exp, reference)
        details = {k: info[k] for k in ("remaining_point_min", "allowance_min", "samples") if k in info}
        if "adjusted_min" in info:
            for key in ("typical_total_min", "median_total_min", "sample_se_min",
                        "unadjusted_min", "reference_remaining_min", "adjusted_min"):
                details[key] = info[key]
        if "duration_ceiling_min" in info:
            for key in ("duration_ceiling_min", "local_p90_min", "profile_source",
                        "profile_survivors", "before_ceiling_min"):
                details[key] = info[key]
        if "restored_min" in info:
            for key in ("profile_mean_min", "combined_se_min", "profile_source", "profile_survivors",
                        "local_p90_min", "before_restore_min", "restored_min"):
                details[key] = info[key]
        if restored:
            details.update(reference_kw=reference, restored_kwh=restored * minutes / 60, repair_id=measure)
        if minutes > 0:
            how = {"break_idle": "to the end of the break (shift calendar)",
                   "overnight": "to the next morning (shift calendar)",
                   "after_shift": ("by site history and a supported commissioning reference"
                                   if "adjusted_min" in info else
                                   "by historical remaining time with sampling and outlier limits, or the commissioning default")}[info["kind"]]
            self.ledger.append(
                asset_id=self.ids[info["asset"]], cause=info["kind"], alert_id=al["id"], t_start=t_off, t_end=exp,
                kw_metered=info["kw"], minutes=minutes, kwh_saved=kwh, rupees_saved=rupees,
                method=("combined pre-repair reference" if restored else "metered draw") + f" x observed off minutes, capped {how}",
                evidence={"alert_raised": al["t_raised"], "ack_by": al.get("ack_by"), "ack_t": al.get("ack_t"),
                          "meter_saw_stop": t_off, "expected_end": info["expected"],
                          "ended_by": info["ended_by"], **details})
        self.pending.pop(aid)
        al["saved_kwh"] = round(kwh, 9)
        al["saved_rupees"] = round(rupees)
        self._set_status(al, "acted")

    # ------------------------------------------------------------------ alerts
    def _alert(self, kind: str, a: int, t: int, severity: str, params: dict) -> dict:
        al = {"id": len(self.alerts) + 1, "kind": kind, "asset": a, "asset_id": self.ids[a], "t_raised": int(t),
              "status": "open", "severity": severity, "params": params, "ack_by": None, "ack_t": None,
              "saved_kwh": 0.0, "saved_rupees": 0.0, "wasted_kwh": 0.0, "expected_end": None}
        self.alerts.append(al)
        self._new_alerts.append(al)
        if self.db is not None:
            self.db.upsert_alert(al)
        return al

    def _set_status(self, al: dict, status: str) -> None:
        al["status"] = status
        if self.db is not None:
            self.db.upsert_alert(al)

    def _open(self, a: int, kinds) -> dict | None:
        for al in reversed(self.alerts):
            if al["asset"] == a and al["kind"] in kinds and al["status"] == "open":
                return al
        return None

    def pop_new_alerts(self) -> list[dict]:
        with self.lock:
            out, self._new_alerts = self._new_alerts, []
            return out

    def ack_alert(self, alert_id: int, by: str | None = None) -> dict:
        """A person says: done. Idle alerts then wait for the meter; fixes start a measured credit."""
        by = operator_name(by)
        with self.lock:
            if not 1 <= alert_id <= len(self.alerts):
                raise KeyError(f"no alert {alert_id}")
            al = self.alerts[alert_id - 1]
            if al["ack_t"] is not None or al["status"] != "open":
                return al
            al["ack_by"], al["ack_t"] = by, self.t
            kind = al["kind"]
            if kind in IDLE_KINDS:
                p = self.pending.get(alert_id)
                if p is not None:
                    self._settle_idle(al, p, self.t)
                elif self.db is not None:
                    self.db.upsert_alert(al)
                return al
            if kind in MEASURE_OF and al["status"] == "open":
                self._create_measure(kind, al["asset"], al["id"], by)
            if al["status"] == "open":
                self._set_status(al, "done")
            h = self.health.get(al["asset"])
            if h is not None:
                grp = "zone" if kind in ZONE_KINDS else {"bearing": "bearing", "temperature": "temp", "anomaly": "anom"}.get(kind)
                if grp:
                    h.cooldown[grp] = self.t + DAY
                    h.hits[grp] = 0
                if grp in ("zone", "bearing"):
                    # the machine has been worked on: its old "normal" no longer applies, so learn it again
                    h.base, h.anomaly = None, 0.0
                    h.learn_from, h.learn_to = self.t, max(self.t + 5 * DAY, self.baseline_end)
                    h.hits["anom"] = 0
                    stale = self._open(al["asset"], ("anomaly",))
                    if stale is not None:
                        self._set_status(stale, "resolved")
            return al

    # ---------------------------------------------------------------- measures
    def _recent(self, day: int, fn, n: int = 5) -> list[float]:
        out = []
        d = day - 1
        while d >= 0 and len(out) < n and d > day - 21:
            v = fn(self.days[d]) if d in self.days else None
            if v is not None:
                out.append(v)
            d -= 1
        return out

    def _day_loaded_kw(self, a: int):
        return lambda g: float(g.prod_kw[a] / g.prod_min[a]) if a not in g.incomplete and g.prod_min[a] >= 120 else None

    def _create_measure(self, alert_kind: str, a: int, alert_id: int | None, by: str) -> dict | None:
        method, cause = MEASURE_OF[alert_kind]
        day = self.t // DAY
        if method == "leak_repair":
            vals = self._recent(day, lambda g: g.leak_kw, n=10)
        elif method == "kw_drop":
            # a long-standing fault gets a long "before" window; a new one a short window
            vals = self._recent(day, self._day_loaded_kw(a), n=3 if cause == "repair" else 20)
        else:
            vals = self._recent(day, lambda g: float(g.peak_kwh[a]) if a not in g.incomplete and g.kwh[a] > 0.5 else None)
        if not vals or (cause == "alignment_fix" and len(vals) < 5):
            return None
        m = {"id": len(self.measures) + 1, "method": method, "cause": cause, "asset": a, "alert_id": alert_id,
             "by": by, "t": self.t, "day0": day, "pre": float(np.median(vals)), "pre_n": len(vals), "post": [],
             "kwh": 0.0, "rupees": 0.0, "delta": 0.0}
        if method == "kw_drop":
            ref = getattr(self.site.assets[a], "alignment_reference", None)
            if cause == "alignment_fix":
                m["pending_alignment"] = []
                # Use the same days and ordering as the frozen loaded kW sample.
                points = [repair_matching.point(self.days[d],a)
                          for d in range(day-1,max(-1,day-21),-1)
                          if d in self.days and self._day_loaded_kw(a)(self.days[d]) is not None]
                repair_matching.prepare(m, points)
                drift = getattr(self.site.assets[a], "alignment_drift_kw", None)
                if "load_fit" in m:
                    m["continuous_pre"] = all(p is not None for p in points) and len(points)==min(20,day)
                    m["drift_kw"] = drift or 0.
                    repair_history.freeze(m, self.days, day, a, repair_matching.point)
                elif drift:
                    # A configured change in meter bias cannot be ignored on
                    # the fallback path, which has no drift budget.
                    m.update(unsupported_drift=True, unverified_alignment=True)

                if ref:
                    m["alignment_reference"] = dict(ref)
            m["before_days"] = vals
            m["shortfall_kwh"] = 0.0
            m["pre"] = float(np.mean(vals))
        if method == "peak_shift":
            m["typical_kwh"] = float(np.median(self._recent(day, lambda g: float(g.kwh[a]) if a not in g.incomplete and g.kwh[a] > 0.5 else None) or [0]))
        if method == "leak_repair":
            # How much power the whole compressed-air system drew for a given output, before the repair.
            # Comparing against this at the same output also sees a trim compressor that now runs less,
            # which the leak-down measurement in breaks cannot.
            pts = [(r, k) for (h, r, k, n) in self.comp_hours if h >= self.t - 28 * DAY and n >= 30]
            m["model"], m["model_n"], m["prod_kwh"], m["prod_min"], m["carry"] = None, len(pts), 0.0, 0, 0.0
            m["cum_model"], m["cum_floor"], m["cum_paid"] = 0.0, 0.0, 0.0
            if len(self.comp) == 2:
                profiles = [getattr(self.days.get(d), "compressor_profile", None)
                            for d in range(max(0, day - 14), day)]
                m["staging"] = compressor.calibrate(profiles, float(self.rated_in[self.comp[1]]), UNLOAD_FRAC)
            if not m.get("staging") and len(pts) >= 40:
                x, y = np.array([q[0] for q in pts]), np.array([q[1] for q in pts])
                beta, alpha = np.polyfit(x, y, 1) if np.ptp(x) > 1e-6 else (0.0, float(np.mean(y)))
                m["model"] = (float(alpha), float(beta))
        self.measures.append(m)
        return m

    def mark_measure(self, alert_kind: str, asset_id: str, by: str | None = None) -> dict | None:
        """Record a fix that was not prompted by an alert (same crediting rules)."""
        with self.lock:
            return self._create_measure(alert_kind, self.idx[asset_id], None, operator_name(by))

    def _settle_measures(self, day: int, g: DayAgg) -> None:
        # Two maintenance alerts can describe the same reduction in loaded kW.
        # Keep both actions, but never add two overlapping estimates on one meter.
        attributed = {}
        for m in self.measures:
            if m.get("unverified_alignment") or m.get("history_closed"):
                continue
            a = m["asset"]
            if "history_before" in m and day>m["day0"] and (
                    a in g.incomplete or day>m["day0"]+180 or
                    (not g.prod_minutes and g.units) or
                    (g.prod_minutes and g.prod_min[a]!=g.prod_minutes)):
                m.pop("history_before")
                if m.pop("history_pending",False):
                    m["unverified_alignment"] = True
                    continue
            # A gap can masquerade as a drop in demand or time shifted off peak.
            if a in g.incomplete or (m["method"] == "leak_repair" and not g.incomplete.isdisjoint(self.comp)):
                if m.get("model"):
                    m["prod_kwh"], m["prod_min"] = 0.0, 0
                continue
            rate = float(g.cost[a] / g.kwh[a]) if g.kwh[a] > 0 else self.site.tariff.base
            if m.get("staging") and day >= m["day0"]:
                self._settle_staged(day, m)
                continue
            if m["method"] == "leak_repair" and m.get("model") and day >= m["day0"]:
                self._settle_leak(m, day, g, rate)
                continue
            if day <= m["day0"]:
                continue                          # credit starts on the first full day after the fix
            if m["method"] == "peak_shift":
                if g.kwh[a] < 0.5 * m.get("typical_kwh", 0):
                    continue
                shifted = max(0.0, m["pre"] - float(g.peak_kwh[a]))
                rupees = shifted * self.site.tariff.peak_adder
                if rupees <= 0:
                    continue
                m["rupees"] += rupees
                self.ledger.append(asset_id=self.ids[a], cause="peak_shift", alert_id=m["alert_id"],
                                   t_start=day * DAY, t_end=(day + 1) * DAY, kw_metered=0.0, minutes=0.0,
                                   kwh_saved=0.0, rupees_saved=rupees,
                                   method="kWh moved out of the peak window x peak surcharge (no kWh saved)",
                                   evidence={"peak_kwh_before": round(m["pre"], 2), "peak_kwh_today": round(float(g.peak_kwh[a]), 2),
                                             "ack_by": m["by"], "ack_t": m["t"]})
                continue
            v = g.leak_kw if m["method"] == "leak_repair" else self._day_loaded_kw(a)(g)
            if v is None and m.get("before_days"):
                continue
            if "load_fit" in m and day <= m.get("last_load_day", m["day0"]):
                continue
            if v is not None:
                m["post"].append(float(v))
            if not m["post"]:
                continue
            if "load_fit" in m:
                if any(other is not m and other["asset"] == a and other["method"] == "kw_drop"
                       for other in self.measures):
                    m["load_overlap"] = True
                entries = repair_matching.settle(m, g, day, self.ids[a], rate)
                self._post_repair(m, entries)
                continue
            post = float(np.median(m["post"][-7:]))
            delta = max(0.0, m["pre"] - post)
            allowance = 0.
            if m.get("before_days"):
                if len(m["before_days"]) < 2:
                    continue
                # Today's metered load contributes once. A running mean
                # here repeatedly credits the earliest low-load days.
                post = float(v)
                point, allowance = uncertainty.repair(m["before_days"], [post])
                delta = point - allowance
            hours = float(g.on_min[a]) / 60.0
            debit = 0.
            alignment = {}
            if m.get("before_days") and post > 0:
                hours = min(hours, float(g.kwh[a]) / post)
                if hours > 0:
                    # Carry negative deviations into subsequent eligible
                    # days so that zero-flooring cannot erase adverse data.
                    debit = m.get("shortfall_kwh", 0.)
                    balance = delta * hours - debit
                    if m.get("alignment_reference"):
                        balance += uncertainty.alignment_balance(m, hours, alignment)
                    m["shortfall_kwh"] = max(0., -balance)
                    delta = max(0., balance / hours)
            prior = 0.0
            if m["method"] == "kw_drop":
                prior = attributed.get(a, 0.0)
                attributed[a] = max(prior, delta)
                delta = max(0.0, delta - prior)
            kwh = delta * hours
            m["delta"] = delta
            what = ("compressor power in breaks (no air demand)" if m["method"] == "leak_repair"
                    else "loaded power for the same duty")
            entry = dict(asset_id=self.ids[a], cause=m["cause"], alert_id=m["alert_id"],
                               t_start=day * DAY, t_end=(day + 1) * DAY, kw_metered=delta, minutes=hours * 60.0,
                               kwh_saved=kwh, rupees_saved=kwh * rate,
                               method=f"metered drop in {what}" + (" less one baseline standard error x equivalent hours, net of earlier shortfalls" if m.get("before_days") else " x hours run")
                                      + (" with cumulative alignment adjustment" if alignment else ""),
                               evidence={"kw_before": round(m["pre"], 3), "kw_after": round(post, 3),
                                         "days_before": m["pre_n"], "days_after": 1 if m.get("before_days") else min(len(m["post"]), 7),
                                         **alignment, "debit_applied_kwh": debit,
                                         "allowance_kw": allowance, "already_attributed_kw": round(prior, 6),
                                         "ack_by": m["by"], "ack_t": m["t"]})

            # A work order can be genuine but ineffective. Reserve the
            # daily amount for overlap accounting, then wait for sustained
            # evidence before posting any of its rows. Preserve the original
            # meter intervals, tariffs and confirmation across a restart.
            confirmation = {}
            pending = m.get("pending_alignment")
            if pending is not None:
                if kwh > 0:
                    pending.append(entry)
                strong = uncertainty.alignment_confirmed(m["before_days"], m["post"], confirmation)
                if not strong:
                    review = uncertainty.sustained_small_drop(m["before_days"], m["post"])
                    if review:
                        confirmation = {}
                        m["limited_alignment"] = review
                        m["limited_hours"] = sum(x["minutes"]/60 for x in pending)
                if not strong and "limited_alignment" not in m:
                    m["delta"] = 0.
                    if len(m["post"]) >= 20:
                        pending.clear()
                        m["unverified_alignment"] = True
                    continue
                del m["pending_alignment"]
                entries = pending
                for item in entries:
                    item["evidence"].update(confirmed_day=day, confirmation_days=len(m["post"]), **confirmation)
            else:
                entries = [entry] if kwh > 0 else []
            limited = m.get("limited_alignment")
            if limited:
                if uncertainty.alignment_confirmed(m["before_days"], m["post"], confirmation):
                    del m["limited_alignment"]
                    held = m.pop("alignment_holdback", [])
                    for item in held:
                        item["evidence"].update(strong_confirmation_day=day, **confirmation)
                    entries = held + entries
                else:
                    # Preserve only the outstanding difference. A partial
                    # reconciliation and a later confirmation cannot
                    # release the same metered kWh twice.
                    if pending is None and "limited_hours" in m:
                        m["limited_hours"] += sum(x["minutes"]/60 for x in entries)
                    m["delta"] = min(m["delta"], limited["limit_kw"])
                    for item in entries:
                        factor = min(1., limited["limit_kw"] / item["kw_metered"])
                        item["evidence"]["limited_review"] = limited.copy()
                        if factor < 1 and len(m["post"]) < 20:
                            remainder = dict(item, evidence=dict(item["evidence"],
                                              partial_kw=item["kw_metered"]*factor))
                            remainder["method"] += " (withheld difference only)"
                            for unit in ("kw_metered", "kwh_saved", "rupees_saved"):
                                remainder[unit] *= 1-factor
                            m.setdefault("alignment_holdback", []).append(remainder)
                        for unit in ("kw_metered", "kwh_saved", "rupees_saved"):
                            item[unit] *= factor
                        item["method"] += " capped by two-block review"
                    if len(m["post"]) == 18 and "limited_hours" in m:
                        # Current capped entries have not been posted yet.
                        pending_kwh = sum(x["kwh_saved"] for x in entries)
                        entries.extend(uncertainty.reconcile_limited(m, day, pending_kwh))
                    if len(m["post"]) >= 20:
                        m.pop("alignment_holdback", None)
            self._post_repair(m,entries)

    def _post_repair(self, m, entries):
        for item in entries:
            self.ledger.append(**item)
            m["kwh"] += item["kwh_saved"]
            m["rupees"] += item["rupees_saved"]

    def _settle_staged(self, day: int, m: dict) -> None:
        # The confirmation minute has already been sampled. Never claim it.
        times, mode, kw = compressor.readings(self, day, m["t"] + 1)
        g = self.days.get(day)
        rate = g.units / g.prod_minutes if g and g.prod_minutes else None
        estimate = compressor.estimate(m["staging"], mode, kw, self.rated_in[self.comp], self.on_thr[self.comp], rate)
        if estimate is None:
            # Only a continuous run from a verified day into a scheduled
            # rest day qualifies. Do not carry forward a second time.
            power = None
            if m.get("verified_day") == day - 1 and m.get("running_at_close"):
                power = compressor.continuation(mode, kw, self.on_thr[self.comp], m["delta"],
                                                self.site.next_morning(day * DAY) - day * DAY,
                                                m["staging"]["before"] * m["lead_full_kw"])
            if power is None:
                m["delta"] = 0.
                return
            times = times[:len(power)]
            evidence = {"continuation_from_day": day - 1, "running_min": len(power),
                        "break_drop_kw": m["delta"], "variable_kwh": float(power.sum()) / 60,
                        "trim_fixed_kwh": 0., "avoided_trim_min": 0}
        else:
            power, evidence = estimate
            m.update(verified_day=day, lead_full_kw=evidence["lead_full_kw"],
                     running_at_close=bool(kw[-1, 0] > self.on_thr[self.comp[0]] and
                                           kw[-1, 1] <= self.on_thr[self.comp[1]]))
        kwh = float(power.sum()) / 60
        if kwh <= 0:
            return
        cost = float(power @ self.site.week_rate[times % WEEK]) / 60
        minutes = evidence["running_min"]
        m["delta"] = evidence["break_drop_kw"]
        m["kwh"] += kwh
        m["rupees"] += cost
        self.ledger.append(asset_id=self.ids[m["asset"]], cause=m["cause"], alert_id=m["alert_id"],
                           t_start=int(times[0]), t_end=int(times[-1]) + 1, kw_metered=kwh * 60 / minutes,
                           minutes=minutes, kwh_saved=kwh, rupees_saved=cost,
                           method="lead/trim estimate: break draw reduction plus avoided trim fixed load",
                           evidence={**evidence, "ack_by": m["by"], "ack_t": m["t"],
                                     "meters": [self.ids[i] for i in self.comp]})

    def _settle_leak(self, m: dict, day: int, g: DayAgg, rate: float) -> None:
        """One day of leak-repair credit.

        Two measurements of the same repair:
          leak-down   the drop in compressor power in breaks, when nobody uses air. Precise, but it
                      cannot see a trim compressor that now runs less, so on its own it reads low.
          model       compressed-air power expected at each production hour's output (fitted before
                      the repair) minus the metered power. Sees the whole system, but is noisier.
        Breaks and nights are credited from leak-down. Production hours are credited from the
        model, held between the leak-down figure (air not leaked during production costs at
        least as much to compress as in a break) and LEAK_MODEL_CAP times it. The bounds are
        applied to the running totals, so day-to-day noise averages out instead of being clipped.
        """
        a = m["asset"]
        prod_kwh, prod_min = m["prod_kwh"], m["prod_min"]
        m["prod_kwh"], m["prod_min"] = 0.0, 0
        delta, rest_hours = m["delta"], 0.0
        if day > m["day0"]:
            if g.leak_kw is not None:
                m["post"].append(float(g.leak_kw))
            if m["post"]:
                delta = max(0.0, m["pre"] - float(np.median(m["post"][-7:])))
                m["delta"] = delta
                rest_hours = max(0.0, float(g.on_min[a] - g.prod_min[a])) / 60.0
        m["cum_model"] += prod_kwh
        m["cum_floor"] += delta * prod_min / 60.0
        due = min(max(m["cum_model"], m["cum_floor"]), LEAK_MODEL_CAP * m["cum_floor"])
        prod_credit = due - m["cum_paid"]
        kwh = prod_credit + delta * rest_hours + m["carry"]
        if kwh <= 0:
            m["carry"] = kwh
            m["cum_paid"] = due
            return
        m["carry"] = 0.0
        m["cum_paid"] = due
        hours = prod_min / 60.0 + rest_hours
        m["kwh"] += kwh
        m["rupees"] += kwh * rate
        alpha, beta = m["model"]
        self.ledger.append(asset_id=self.ids[a], cause=m["cause"], alert_id=m["alert_id"],
                           t_start=day * DAY, t_end=(day + 1) * DAY, kw_metered=kwh / hours if hours > 0 else 0.0,
                           minutes=hours * 60.0, kwh_saved=kwh, rupees_saved=kwh * rate,
                           method="breaks and nights: drop in no-demand compressor power x hours; production hours: "
                                  "compressed-air power expected at the same output before the repair minus metered power, "
                                  "held between 1.0x and 1.5x the no-demand figure",
                           evidence={"model_kw": [round(alpha, 3), round(beta, 3)], "model_hours": m["model_n"],
                                     "production_kwh_model": round(prod_kwh, 2), "production_kwh_credited": round(prod_credit, 2),
                                     "production_minutes": int(prod_min),
                                     "leakdown_kw_before": round(m["pre"], 3), "leakdown_kw_drop": round(delta, 3),
                                     "other_hours": round(rest_hours, 2), "ack_by": m["by"], "ack_t": m["t"]})

    # ------------------------------------------------------------- daily rules
    def _rollover(self, day: int, t: int) -> None:
        if self.cur_day is not None:
            self._day_end(self.cur_day, t)
        self.cur_day = day
        self.cur = self.days.setdefault(day, DayAgg(self.A))
        if self.baseline is None and t >= self.baseline_end:
            self._finish_baseline()

    def _day_end(self, day: int, t: int) -> None:
        g = self.days[day]
        if not g.incomplete.isdisjoint(self.comp):
            self.leak_hits = 0
        elif self.lead is not None and g.comp_break_n >= 20:
            if len(self.comp) == 2:
                _, mode, kw = compressor.readings(self, day)
                g.compressor_profile = compressor.profile(mode, kw, self.rated_in[self.comp], self.on_thr[self.comp])
                if g.compressor_profile and g.prod_minutes:
                    g.compressor_profile["rate"] = g.units / g.prod_minutes
            v = g.comp_break_kw / g.comp_break_n
            p_full = self.rated_in[self.lead]
            p_unl = UNLOAD_FRAC * p_full
            g.leak_kw = max(0.0, v - p_unl)
            g.leak_duty = float(np.clip((v - p_unl) / (p_full - p_unl), 0, 1))
            self.leak_hits = self.leak_hits + 1 if g.leak_duty >= LEAK_DUTY_ALERT else 0
        self._settle_measures(day, g)
        if t < self.baseline_end:
            return
        if (self.lead is not None and self.leak_hits >= HITS and g.leak_kw is not None
                and not any(al["kind"] == "leak" and al["status"] in ("open", "done") for al in self.alerts)):
            hours = np.mean([self.days[d].on_min[self.lead] for d in range(max(0, day - 6), day + 1) if d in self.days]) / 60.0 * 7
            self._alert("leak", self.lead, t, "warn", {
                "leak_kw": round(g.leak_kw, 1), "pct": round(100 * g.leak_duty),
                "cost_week": round(g.leak_kw * hours * self.site.tariff.base), "kwh_week": round(g.leak_kw * hours)})
        for a in self.flex:
            if a in g.incomplete:
                self.peak_hits[a] = 0
                continue
            if g.kwh[a] > 0.5:
                self.peak_hits[a] = self.peak_hits[a] + 1 if g.peak_kwh[a] >= 0.5 * g.kwh[a] else 0
            if self.peak_hits[a] >= HITS and not any(al["kind"] == "peak_shift" and al["asset"] == a for al in self.alerts):
                self._alert("peak_shift", a, t, "info", {
                    "kwh_day": round(float(g.peak_kwh[a]), 1), "adder": self.site.tariff.peak_adder,
                    "save_month": round(float(g.peak_kwh[a]) * self.site.tariff.peak_adder * 26)})

    def _finish_baseline(self) -> None:
        nd = self.site.baseline_days
        days = [self.days[d] for d in range(nd) if d in self.days]
        kwh = float(sum(g.kwh.sum() for g in days))
        units = float(sum(g.units for g in days))
        waste = sum((g.np_break + g.np_after for g in days), np.zeros(self.A))
        waste_rs = sum((g.np_cost for g in days), np.zeros(self.A))
        self.baseline = {"days": nd, "kwh": kwh, "units": units, "sec": kwh / units if units > 0 else None,
                         "waste_kwh": waste, "waste_rs": waste_rs, "weeks": max(nd, 1) / 7.0}
        if not days:
            return                                 # a site started without a baseline has nothing to learn from yet
        for a in range(self.A):
            pts = self.e_base[a]
            role = self.site.assets[a].role
            if len(pts) >= 30 and role in ("process", "utility"):
                x = np.array([p[0] for p in pts])
                y = np.array([p[1] for p in pts])
                beta, alpha = np.polyfit(x, y, 1) if np.ptp(x) > 1e-6 else (0.0, float(np.median(y)))
                resid = y - (alpha + beta * x)
                s = 1.4826 * float(np.median(np.abs(resid - np.median(resid)))) + 0.005 * float(np.median(y))
                self.e_model[a] = (float(alpha), float(beta), s)
        # upgrade leads for a Schneider partner: not credited, they need capital
        for a, asset in enumerate(self.site.assets):
            ann = float(sum(g.kwh[a] for g in days)) / nd * 365.0
            hrs = float(sum(g.on_min[a] for g in days)) / 60.0 / nd * 7.0
            loaded = [g.prod_kw[a] / g.prod_min[a] for g in days if g.prod_min[a] >= 120]
            lf = float(np.median(loaded)) / self.rated_in[a] if loaded else None
            if asset.kind in ("pump", "fan", "blower") and asset.rated_kw >= 5.5 and asset.throttled and hrs >= 60:
                self.leads.append({"asset_id": asset.id, "name": asset.name, "product": "Variable speed drive (Altivar)",
                                   "why": f"flow is throttled and it runs {hrs:.0f} h a week at steady load",
                                   "kwh_year": round(0.30 * ann), "rupees_year": round(0.30 * ann * self.site.tariff.base),
                                   "basis": "assumes 30 % saving on a throttled centrifugal load; confirm with a flow survey"})
            elif lf is not None and lf < 0.5 and asset.rated_kw >= 3.7 and asset.role in ("process", "utility") and hrs >= 40:
                self.leads.append({"asset_id": asset.id, "name": asset.name, "product": "Right-sized IE3 motor (TeSys starter)",
                                   "why": f"runs at only {100 * lf:.0f} % of rated load", "kwh_year": round(0.04 * ann),
                                   "rupees_year": round(0.04 * ann * self.site.tariff.base),
                                   "basis": "assumes 4 % from efficiency class and better loading"})

    # -------------------------------------------------------------- production
    def ingest_production(self, hour_start: int, units: float, line: str = "L1") -> None:
        """Units made in the hour starting at hour_start (from the ERP or a counter)."""
        with self.lock:
            day = hour_start // DAY
            self.days.setdefault(day, DayAgg(self.A)).units += units
            if self.db is not None:
                self.db.insert_production(hour_start, line, units)
            st = self.hours.pop(hour_start, None)
            repair_matching.count(self.days[day], hour_start,units,line,st)
            if st is None or st[2] < 30:
                return
            kw_sum, on_min, prod_minutes = st
            rate = units / prod_minutes
            incomplete = self.days[day].incomplete
            if self.comp.size and incomplete.isdisjoint(self.comp):
                sys_kw = float(kw_sum[self.comp].sum()) / prod_minutes
                self.comp_hours.append((hour_start, rate, sys_kw, prod_minutes))
                for m in self.measures:
                    if m["method"] == "leak_repair" and m.get("model") and hour_start > m["t"]:
                        alpha, beta = m["model"]
                        m["prod_kwh"] += (alpha + beta * rate - sys_kw) * prod_minutes / 60.0
                        m["prod_min"] += prod_minutes
            for a in range(self.A):
                if a in incomplete or on_min[a] < 30:
                    continue
                x = float(kw_sum[a] / on_min[a])
                if hour_start < self.baseline_end:
                    self.e_base[a].append((rate, x))
                elif a in self.e_model:
                    alpha, beta, s = self.e_model[a]
                    pred = alpha + beta * rate
                    z = (x - pred) / s
                    self.e_score[a] = 100.0 * float(np.clip((z - 3.0) / 7.0, 0, 1))
                    self.e_hits[a] = self.e_hits[a] + 1 if z >= 5.0 else 0
                    if self.e_hits[a] >= HITS and not any(
                            al["kind"] == "drawing_more" and al["asset"] == a and
                            (al["status"] == "open" or hour_start - al["t_raised"] < 7 * DAY) for al in self.alerts):
                        g = [self.days[d].on_min[a] for d in range(max(0, day - 6), day + 1) if d in self.days]
                        hrs = float(np.mean(g)) / 60.0 * 7 if g else 0.0
                        self._alert("drawing_more", a, hour_start + 60, "warn", {
                            "pct": round(100 * (x - pred) / pred, 1), "extra_kw": round(x - pred, 2),
                            "cost_week": round((x - pred) * hrs * self.site.tariff.base)})

    # ================================================================== health
    def ingest_health_packet(self, raw: bytes, rssi: float | None = None, snr: float | None = None) -> dict | None:
        p = packet.decode(raw)
        with self.lock:
            a = self.node_map.get(p["node_id"])
            self.comm.observe_rf(p["node_id"], max(self.t, 0), rssi, snr)
            if a is None:
                return None
            asset = self.site.assets[a]
            h = self.health[a]
            if p["t_min"] == 0xFFFFFFFF:           # the node has no clock: stamp with the gateway's time
                p["t_min"] = max(self.t, 0)
            t = int(p["t_min"])
            if h.last_seen is not None and t <= h.last_seen:
                return None  # one capture per minute, no duplicate or stale hits
            h.last_seen, h.battery_mv = t, p["battery_mv"]
            if self.t >= 0:
                on_meter = bool(self.kw[a] > 0.05 * asset.rated_kw)
                self.comm.observe_match(p["node_id"], bool(p["flags"] & packet.FLAG_RUNNING) == on_meter)
            if not p["flags"] & packet.FLAG_RUNNING:
                for k in h.hits:
                    h.hits[k] = h.clear[k] = 0
                return None
            parts = {"bpfo": p["bpfo"], "bpfi": p["bpfi"], "bsf": p["bsf"]}
            part = max(parts, key=parts.get)
            ratio = parts[part]
            p["env_max"], p["env_part"] = ratio, part
            zone = iso_zone(p["vel_rms"], asset.rated_kw, asset.foundation)

            if h.base is None and t >= h.learn_to:
                self._health_baseline(h)
            score, top, top_x = 0.0, None, 1.0
            if h.base:
                zmax = 0.0
                for f in ANOM_FEATS:
                    med, s = h.base[f]
                    z = (math.log(max(p[f], 1e-9)) - med) / s
                    if z > zmax:
                        zmax, top, top_x = z, f, math.exp(math.log(max(p[f], 1e-9)) - med)
                score = 100.0 * min(max((zmax - 3.0) / 7.0, 0.0), 1.0)
            temp_bad = p["temp_c"] >= 85.0 or (h.base is not None and p["temp_c"] > h.base["temp_abs"] + 15.0)
            cond = {"zone": zone in "CD", "bearing": ratio >= ENV_RATIO_ALERT, "temp": temp_bad, "anom": score >= 50.0}
            for k, bad in cond.items():
                h.hits[k] = h.hits[k] + 1 if bad else 0
                h.clear[k] = 0 if bad else h.clear[k] + 1

            if h.hits["zone"] >= HITS and t >= h.cooldown["zone"] and not self._open(a, ZONE_KINDS):
                if p["vel_2x"] >= 0.6 * p["vel_rms"] and p["vel_2x"] > p["vel_1x"]:
                    kind = "misalignment"
                elif p["vel_1x"] >= 0.8 * p["vel_rms"]:
                    kind = "unbalance"
                else:
                    kind = "vibration"
                lim = zone_limits(asset.rated_kw, asset.foundation)
                self._alert(kind, a, t, "critical" if zone == "D" else "warn", {
                    "vel": round(p["vel_rms"], 2), "zone": zone, "std": zone_standard(asset.rated_kw),
                    "limit": lim[1], "vel_1x": round(p["vel_1x"], 2), "vel_2x": round(p["vel_2x"], 2)})
            if h.hits["bearing"] >= HITS and t >= h.cooldown["bearing"] and not self._open(a, ("bearing",)):
                order = {"bpfo": "outer race", "bpfi": "inner race", "bsf": "rolling element"}[part]
                from ..bearing import orders_for
                freq = orders_for(asset.bearing)[part] * p["shaft_hz"]
                self._alert("bearing", a, t, "warn", {
                    "part": order, "part_key": part, "ratio": round(ratio, 1), "freq": round(freq, 1),
                    "vel": round(p["vel_rms"], 2), "zone": zone, "bearing": asset.bearing})
            if h.hits["temp"] >= HITS and t >= h.cooldown["temp"] and not self._open(a, ("temperature",)):
                self._alert("temperature", a, t, "critical" if p["temp_c"] >= 95 else "warn", {
                    "temp": round(p["temp_c"], 1), "normal": None if not h.base else round(h.base["temp_abs"], 1)})
            if (h.hits["anom"] >= HITS and t >= h.cooldown["anom"]
                    and not self._open(a, ZONE_KINDS + ("bearing", "temperature", "anomaly"))):
                self._alert("anomaly", a, t, "info", {"feature": top, "times": round(top_x, 1), "score": round(score)})
            # an open alert whose condition has gone away for 3 captures resolves itself
            for grp, kinds in (("zone", ZONE_KINDS), ("bearing", ("bearing",)), ("temp", ("temperature",)), ("anom", ("anomaly",))):
                if h.clear[grp] >= HITS:
                    al = self._open(a, kinds)
                    if al is not None:
                        self._set_status(al, "resolved")

            pen = {"A": 0.0, "B": 5.0, "C": 40.0, "D": 75.0}[zone]
            if ratio >= ENV_RATIO_ALERT:
                pen = max(pen, 25.0 + 50.0 * min((ratio - ENV_RATIO_ALERT) / (6 * ENV_RATIO_ALERT), 1.0))
            pen = max(pen, 0.4 * score, 30.0 if temp_bad else 0.0)
            h.zone, h.health, h.anomaly = zone, 100.0 - pen, score
            p["zone"], p["health"], p["anomaly"] = zone, h.health, score
            h.last = p
            h.hist.append(p)
            if self.db is not None:
                self.db.insert_health((t, asset.id, p["vel_rms"], p["temp_c"], p["vel_1x"], p["vel_2x"], p["acc_rms"],
                                       p["hf_rms"], p["kurtosis"], p["bpfo"], p["bpfi"], p["bsf"], p["battery_mv"],
                                       zone, h.health, score))
            return p

    def _health_baseline(self, h: HealthState) -> None:
        rows = [r for r in h.hist if h.learn_from <= r["t_min"] < h.learn_to]
        if len(rows) < 20:
            return
        base = {}
        for f in ANOM_FEATS:
            v = np.log(np.maximum(np.array([r[f] for r in rows], dtype=float), 1e-9))
            med = float(np.median(v))
            base[f] = (med, 1.4826 * float(np.median(np.abs(v - med))) + 0.05)
        base["temp_abs"] = float(np.quantile([r["temp_c"] for r in rows], 0.95))
        base["n"] = len(rows)
        h.base = base

    # ------------------------------------------------------------- persistence
    STATE_VERSION = 2

    def __getstate__(self) -> dict:
        d = dict(self.__dict__)
        d.pop("lock", None)
        d.pop("db", None)
        return d

    def __setstate__(self, d: dict) -> None:
        self.__dict__.update(d)
        self._order_pair()
        self.lock = threading.RLock()
        self.db = None
        for k, v in (("silent", {}), ("late_booked", 0), ("stale_minutes", 0)):
            self.__dict__.setdefault(k, v)
        if "comm" not in d:                       # state saved before commissioning existed
            from .commission import Commissioning
            self.comm = Commissioning(self.site)
        for day in self.days.values():
            if not hasattr(day, "incomplete"):
                day.incomplete = set()
        # Old checkpoints only establish the stop minute, not subsequent continuity.
        for info in self.pending.values():
            if "start" in info:
                info.pop("start")
                info.update(end=min(info["expected"], info["t_off"] + 1), ended_by="legacy_stop")

    def save_state(self, path: str) -> None:
        """Write everything the gateway has learned to one file, atomically."""
        with self.lock:
            blob = pickle.dumps({"version": self.STATE_VERSION, "site_id": self.site.id, "t": self.t, "engine": self},
                                protocol=pickle.HIGHEST_PROTOCOL)
        tmp = path + ".tmp"
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(tmp, "wb") as fh:
            fh.write(blob)
        os.replace(tmp, path)

    @classmethod
    def load_state(cls, path: str, db=None, store_raw: bool = True) -> "Engine":
        """Resume from a file written by save_state. Only ever load the gateway's own state file:
        it is a Python pickle, and unpickling a file from somewhere else can run code."""
        with open(path, "rb") as fh:
            blob = pickle.load(fh)
        if blob.get("version") != cls.STATE_VERSION:
            raise ValueError(f"state file is version {blob.get('version')}, this gateway needs {cls.STATE_VERSION}")
        eng = blob["engine"]
        eng.db = db
        eng.ledger.db = db
        eng.store_raw = store_raw and db is not None
        return eng

    # ------------------------------------------------------------------ status
    def anomaly_score(self, a: int) -> float:
        h = self.health.get(a)
        return float(max(self.e_score[a], h.anomaly if h else 0.0))

    def phase(self) -> str:
        return "baseline" if self.t < self.baseline_end else "live"
