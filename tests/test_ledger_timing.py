"""Regression cases for the Phase 2 savings audit. Times are site minutes."""
import json
import os
import tempfile
import unittest
import urllib.error
import urllib.request

import numpy as np

from kaan.gateway.api import GatewayServer
from kaan.gateway.engine import Engine
from kaan.site import default_site
from kaan.twin.plant import PlantTwin
from kaan.twin.runner import DirectLink, LiveSim, Runner


class SavingsTiming(unittest.TestCase):
    def setUp(self):
        site = default_site()
        site.baseline_days = 0
        self.eng = Engine(site)
        self.asset = "M1"

    def feed(self, start, end, kw):
        batch = np.zeros((end - start, self.eng.A))
        batch[:, self.eng.idx[self.asset]] = kw
        self.eng.ingest_energy_block(start, batch)

    def stop(self, by="Operator"):
        self.feed(480, 486, 6)
        if by:
            self.eng.ack_alert(1, by)
        self.feed(486, 487, 0)

    def test_restart_caps_credit_and_second_stop_is_separate(self):
        self.stop()
        self.assertFalse(self.eng.ledger.rows)
        self.feed(487, 491, 6)
        self.assertEqual(self.eng.ledger.rows[0]["kwh_saved"], 0.1)
        self.eng.ack_alert(2, "second")
        self.feed(491, 496, 0)
        self.assertEqual([(r["t_start"], r["t_end"]) for r in self.eng.ledger.rows],
                         [(486, 487), (491, 495)])
        self.assertAlmostEqual(self.eng.ledger.totals()["kwh"], 0.5)
        self.assertTrue(self.eng.ledger.verify()["ok"])

    def test_restart_before_ack_and_duplicate(self):
        self.stop(None)
        self.feed(487, 489, 6)
        self.eng.ack_alert(1, "  Maya  ")
        self.eng.ack_alert(1, "Other")
        row, = self.eng.ledger.rows
        self.assertEqual(row["minutes"], 1)
        self.assertEqual(row["evidence"]["ack_by"], "Maya")

    def test_gap_or_silent_meter_ends_credit(self):
        for skip in [False, True]:
            with self.subTest(skip=skip):
                self.setUp()
                self.stop()
                if not skip:
                    self.feed(487, 488, np.nan)
                self.feed(488, 496, 0)
                row, = self.eng.ledger.rows
                self.assertEqual(row["minutes"], 1)
                self.assertEqual(row["evidence"]["ended_by"], "meter_gap")

    def test_waiting_for_stop_across_missing_data_never_confirms_it(self):
        self.feed(480, 486, 6)
        self.eng.ack_alert(1, "Maya")
        self.feed(486, 488, np.nan)
        self.feed(488, 496, 0)
        self.assertFalse(self.eng.ledger.rows)

    def test_silent_meter_cannot_earn_daily_shift_or_repair_credit(self):
        # Simulate one full day after a repair. The missing hour is the peak window.
        self.asset = "T1"
        self.feed(0, 1440, 0)
        a = self.eng.idx["T1"]
        self.eng.measures = [dict(method=method, cause=method, asset=a, day0=0, t=0,
                                  alert_id=None, pre=10, typical_kwh=6, pre_n=5, by="Ravi",
                                  rupees=0, kwh=0, post=[]) for method in ("peak_shift", "kw_drop")]
        self.feed(1440, 1440 + 1080, 3)
        self.feed(1440 + 1080, 1440 + 1140, np.nan)
        self.feed(1440 + 1140, 2881, 3)
        self.assertEqual(self.eng.days[1].on_min[a], 1380)
        self.assertFalse(self.eng.ledger.rows)

    def test_missing_trim_compressor_invalidates_system_comparison_only(self):
        self.feed(0, 1440, 0)
        model = dict(method="leak_repair", cause="leak_repair", asset=self.eng.idx["C1"],
                     day0=0, t=0, alert_id=None, pre=10, pre_n=5, by="Ravi", rupees=0, kwh=0,
                     post=[], model=(10, 0), model_n=80, prod_kwh=12, prod_min=60, delta=10,
                     cum_model=0, cum_paid=0, cum_floor=0, carry=0)
        self.asset = "C2"
        self.feed(1440, 1441, np.nan)
        # Inject the current day's accumulated model values after the previous
        # day has closed. Only the independent break alert should earn credit.
        self.eng.measures.append(model)
        self.asset = "M1"
        self.feed(1441, 1910, 0)
        self.feed(1910, 1925, 6)
        alert, = self.eng.alerts
        self.assertEqual(alert["kind"], "break_idle")
        self.eng.ack_alert(alert["id"], "Maya")
        self.feed(1925, 2881, 0)
        self.assertEqual([r["cause"] for r in self.eng.ledger.rows], ["break_idle"])
        self.assertEqual((model["prod_kwh"], model["prod_min"]), (0, 0))
        self.assertIsNone(self.eng.days[1].leak_kw)

    def test_silence_cannot_make_three_hits(self):
        self.feed(480, 481, 6)
        self.feed(481, 484, np.nan)
        self.feed(484, 486, 6)
        self.assertFalse(self.eng.alerts)
        self.feed(486, 487, 6)
        self.assertEqual(self.eng.alerts[0]["t_raised"], 486)

    def test_restart_gateway_during_overnight_and_overrun(self):
        for asset in ["W1", "M1"]:
            with self.subTest(asset=asset), tempfile.TemporaryDirectory() as tmp:
                self.setUp()
                self.asset = asset
                self.feed(1320, 1325, 6)
                self.eng.ack_alert(1, "Maya")
                self.feed(1325, 1327, 0)
                path = os.path.join(tmp, "site.state")
                self.eng.save_state(path)
                self.eng = Engine.load_state(path)
                self.feed(1327, 1329, 6)
                row, = self.eng.ledger.rows
                self.assertEqual(row["minutes"], 2)
                self.assertEqual(row["evidence"]["ended_by"], "restart")

    def test_ack_window_after_stop(self):
        for delay in [15, 16]:
            with self.subTest(delay=delay):
                self.setUp()
                self.stop(None)
                self.feed(487, 487 + delay, 0)
                self.eng.ack_alert(1, "Maya")
                self.assertEqual(len(self.eng.ledger.rows), int(delay == 15))

    def test_stale_ack_before_stop(self):
        self.feed(630, 633, 6)
        self.eng.ack_alert(1, "Maya")
        self.feed(633, 649, 6)
        self.feed(649, 670, 0)
        self.assertFalse(self.eng.ledger.rows)

    def test_invalid_operator_never_changes_state(self):
        self.feed(480, 484, 6)
        for name in [None, "", "  ", "\t", False, 25, [], "a"*61]:
            with self.assertRaises(ValueError):
                self.eng.ack_alert(1, name)
            with self.assertRaises(ValueError):
                self.eng.mark_measure("misalignment", "M1", name)
        self.assertIsNone(self.eng.alerts[0]["ack_t"])

    def test_http_and_demo_validate_name_before_mutation(self):
        self.feed(480, 484, 6)
        twin = PlantTwin(self.eng.site, seed=1, health=False)
        live = LiveSim(Runner(twin, DirectLink(self.eng)), lock=self.eng.lock)
        srv = GatewayServer(self.eng, host="127.0.0.1", port=0, live=live)
        srv.start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        for route in ("/api/ack", "/sim/act"):
            for extra in ({}, {"by": None}, {"by": "   "}, {"by": 4}):
                req = urllib.request.Request(f"http://127.0.0.1:{srv.server_port}{route}",
                    data=json.dumps({"id": 1, "alert_id": 1, **extra}).encode(),
                    headers={"Content-Type": "application/json"})
                with self.assertRaises(urllib.error.HTTPError) as cm:
                    urllib.request.urlopen(req, timeout=3)
                self.assertEqual(cm.exception.code, 400)
        self.assertIsNone(self.eng.alerts[0]["ack_t"])
        self.assertFalse(live.runner.staff.log)
