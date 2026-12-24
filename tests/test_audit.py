"""Checks for the evidence used in the Phase 2 submission."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
import urllib.error
import urllib.request

from kaan import bearing, packet
from kaan.gateway import views
from kaan.gateway.api import GatewayServer
from kaan.gateway.engine import Engine
from kaan.site import default_site
from sims import impact_model, sim_a_bearing, sim_b_factories
from tools.verify_ledger import verify


class AuditScenarios(unittest.TestCase):
    def test_no_action_control_rejects_even_tariff_only_actions(self):
        row = dict(seed=1000, staff_actions=0, scheduled=0, acknowledgements=0, measures=0,
                   ledger_rows=0, ledger_rupees=0, ledger_kwh=0, acted=0, true_kwh=0)
        sim_b_factories.check_control(row)
        for key in set(row) - {"seed"}:
            with self.subTest(key=key), self.assertRaises(AssertionError):
                sim_b_factories.check_control({**row, key: 1})

    def test_health_requires_distinct_running_captures(self):
        eng = Engine(default_site())
        def send(t, flags=packet.FLAG_RUNNING):
            eng.ingest_health_packet(packet.encode(103, t, t, 3600, 30,
                {"bpfo": 4, "shaft_hz": 24.67}, flags))
        for t in (0, 10, 10, 0):
            send(t)
        send(20, 0)
        send(30)
        send(40)
        self.assertFalse(eng.alerts)
        send(50)
        self.assertEqual([a["kind"] for a in eng.alerts], ["bearing"])

    def test_gateway_replay_checks_all_features_and_excludes_partial_groups(self):
        rows = [{"features": {"bpfi": 3.2, "shaft_hz": 24.67}, "IIS3DWB": 0}] * 5
        replay = sim_a_bearing.replay_gateway(rows)
        self.assertEqual(replay["bpfo_hits_before_quantization"], 0)
        self.assertEqual(replay["packet_hits"], 5)
        self.assertEqual((replay["groups"], replay["alerts"], replay["ungrouped"]), (1, 1, 2))

    def test_15_kw_is_a_screening_rule(self):
        self.assertNotIn("20816", bearing.zone_standard(15))
        self.assertIn("20816", bearing.zone_standard(15.1))

    def test_impact_separates_assumed_maintenance_and_tariff(self):
        m = impact_model.model()
        self.assertEqual(m["revised_delivery_rs"], [77700, 135800])
        for name, net in (("conservative", 75600), ("moderate", 262800)):
            c = m["cases"][name]
            self.assertAlmostEqual(c["energy_only_net_rs"], net)
            self.assertAlmostEqual(c["energy_only_payback_months"][1], 12 * 140000 / net)
        no_gain = impact_model.model(dict(impact_model.ASSUME, avg_kw=0))
        self.assertEqual(no_gain["cases"]["moderate"]["energy_only_payback_months"], [None, None])
        self.assertIn("no payback", impact_model.report(no_gain))


class EvidenceAPI(unittest.TestCase):
    def setUp(self):
        self.eng = Engine(default_site())
        self.srv = GatewayServer(self.eng, host="127.0.0.1", port=0)
        self.srv.start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)
        self.url = f"http://127.0.0.1:{self.srv.server_port}"

    def test_power_batch_rejection_is_atomic(self):
        for raw in (False, True):
            value = "w" if raw else "kw"
            base = {"ch": 0} if raw else {"asset_id": "M1"}
            for bad in ({}, {value: None}, {value: "NaN"}, {value: False}, {value: "inf"}):
                body = {"readings": [{**base, value: 6, "t": 480}, {**base, **bad, "t": 481}]}
                if raw:
                    body["node"] = "PN-A"
                req = urllib.request.Request(self.url + "/ingest/energy", data=json.dumps(body).encode(),
                                             headers={"Content-Type": "application/json"})
                with self.assertRaises(urllib.error.HTTPError) as cm:
                    urllib.request.urlopen(req, timeout=8)
                self.assertEqual(cm.exception.code, 400)
                self.assertFalse(self.srv.assembler.buf)
                self.assertEqual(self.eng.t, -1)

    def test_pinned_export_preserves_small_savings_when_ledger_grows(self):
        ledger = self.eng.ledger
        def append(i):
            ledger.append(asset_id="M1", cause="break_idle", alert_id=i, t_start=i, t_end=i+1,
                          kw_metered=0.006, minutes=1, kwh_saved=0.0001, rupees_saved=0.0008,
                          method="test", evidence={"ack_by": "test"})
        append(1)
        self.assertEqual(views.ledger(self.eng)["kwh"], 0.0001)
        head = ledger.verify()["head"]
        append(2)
        url = self.url + "/api/ledger.csv?rows=1&head="
        with urllib.request.urlopen(url + head, timeout=8) as res:
            data = res.read()
        self.assertIn(b"0.0001", data)
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()) as out:
            path = Path(tmp) / "snapshot.csv"
            path.write_bytes(data)
            self.assertEqual(verify(path, head), 0)
            self.assertEqual(verify(path, ledger.verify()["head"]), 1)
            self.assertEqual(verify(path), 0)
            self.assertIn("internal consistency only", out.getvalue())
        with self.assertRaises(urllib.error.HTTPError) as cm:
            urllib.request.urlopen(url + "0" * 64, timeout=8)
        self.assertEqual(cm.exception.code, 409)
