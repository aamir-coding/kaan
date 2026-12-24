"""Tests of the two-meter estimate and operator-facing queues."""
import os
import tempfile
import unittest

import numpy as np

from kaan.gateway import compressor, views
from kaan.gateway.engine import DayAgg, Engine
from kaan.site import BREAK, DAY, PROD, default_site


class Staging(unittest.TestCase):
    def setUp(self):
        self.rated = np.array([40., 20.])
        self.limits = np.array([2., 1.])
        self.mode = np.array([BREAK]*30 + [PROD]*100)
        self.pre = np.array([[20., 0.]]*30 + [[39., 0.]]*80 + [[40., 7.]]*20)
        self.post = self.pre.copy()
        self.post[:30, 0] = 18.
        profile = compressor.profile(self.mode, self.pre, self.rated, self.limits)
        self.model = compressor.calibrate([profile]*4, 20., .30)

    def evaluate(self):
        return compressor.estimate(self.model, self.mode, self.post, self.rated, self.limits)

    def test_meter_order_follows_lead_rather_than_site_file(self):
        site = default_site()
        site.assets[0], site.assets[1] = site.assets[1], site.assets[0]
        eng = Engine(site)
        self.assertEqual([eng.ids[i] for i in eng.comp], ["C1", "C2"])
        self.assertEqual(eng.comp[0], eng.lead)

    def test_trim_fixed_draw_only_on_staging_crossing(self):
        power, proof = self.evaluate()
        np.testing.assert_allclose(power[:30], 2.)
        np.testing.assert_allclose(power[30:110], 8.)
        np.testing.assert_allclose(power[110:], 2.)  # trim was already on
        self.assertEqual(proof["avoided_trim_min"], 80)
        self.assertAlmostEqual(power.sum()/60, proof["trim_fixed_kwh"] + proof["variable_kwh"])

    def test_capacity_off_and_no_crossing(self):
        self.post[30:34] = [[0., 0.], [34., 0.], [40., 20.], [40., 19.]]
        power, proof = self.evaluate()
        np.testing.assert_allclose(power[30:34], [0., 2., 0., 1.])
        self.assertEqual(proof["running_min"], 129)

    def test_quiet_period_required_and_reversion_stops_credit(self):
        self.assertIsNotNone(self.evaluate())
        self.post[:30, 0] = 20.
        self.assertIsNone(self.evaluate())
        self.post[:30, 0] = 0.
        self.assertIsNone(self.evaluate())

    def test_noise_alone_and_variable_lead_gain(self):
        self.post = self.pre.copy()
        self.post[:, 0] *= .98
        self.assertIsNone(self.evaluate())
        self.post[:30, 0] -= .05
        self.assertIsNone(self.evaluate())

    def test_marginal_change_needs_another_day_and_no_backfill(self):
        self.post[:30, 0] = 19.4
        self.assertIsNone(self.evaluate())
        power, evidence = self.evaluate()
        self.assertEqual(len(power), len(self.mode))
        self.assertAlmostEqual(evidence["break_drop_kw"], .6)
        self.post[:30, 0] = 20.
        self.assertIsNone(self.evaluate())
        self.post[:30, 0] = 19.4
        self.assertIsNone(self.evaluate())

    def test_sub_percent_change_cannot_earn_credit_even_after_an_upgrade(self):
        self.model["noise"] = .005
        self.post[:30, 0] = 19.70
        self.assertIsNone(self.evaluate())

    def test_baseline_noise_can_raise_minimum_change(self):
        profile = compressor.profile(self.mode, self.pre, self.rated, self.limits)
        days = [dict(profile, quiet=level) for level in (.48, .49, .5, .51, .52)]
        self.model = compressor.calibrate(days, 20., .30)
        self.assertGreater(self.model["noise"], .03)
        self.post[:30, 0] = 19.
        self.assertIsNone(self.evaluate())

    def test_not_enough_evidence_or_parallel_loading(self):
        self.assertIsNone(compressor.calibrate([], 20., .3))
        no_trim = self.pre.copy()
        no_trim[:, 1] = 0.
        p = compressor.profile(self.mode, no_trim, self.rated, self.limits)
        self.assertIsNone(compressor.calibrate([p]*5, 20., .3))
        self.post[-20:, 0] = 24.
        self.assertIsNone(self.evaluate())

    def test_first_day_uses_only_after_confirmation_and_survives_reboot(self):
        eng = Engine(default_site())
        # Repeated lead saturation and unloaded breaks calibrate the second meter.
        def day(d, drop=0, gap=False):
            kw = np.zeros((DAY, eng.A))
            mode = eng.site.week_mode[d*DAY:(d+1)*DAY]
            kw[mode == BREAK, :2] = [20-drop, 0]
            kw[mode == PROD, :2] = [39, 0]
            kw[400:450, :2] = [40, 8]
            if gap:
                kw[700, 1] = np.nan
            return kw
        for d in range(3):
            eng.ingest_energy_block(d*DAY, day(d))
        fix = 3*DAY + 600
        eng.ingest_energy_block(3*DAY, day(3)[:601])
        measure = eng.mark_measure("leak", "C1", "Asha")
        self.assertTrue(measure["staging"])
        eng.ingest_energy_block(fix+1, day(3, 2)[601:])
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "test.state")
            eng.save_state(path)
            eng = Engine.load_state(path)
        eng.ingest_energy_block(4*DAY, day(4, 2, gap=True))
        eng.ingest_energy_block(5*DAY, day(5)[:1])
        row, = eng.ledger.rows
        self.assertEqual((row["t_start"], row["t_end"]), (fix+1, 4*DAY))
        self.assertEqual(row["evidence"]["meters"], ["C1", "C2"])
        self.assertGreater(row["evidence"]["avoided_trim_min"], 0)
        self.assertAlmostEqual(row["kwh_saved"], row["evidence"]["trim_fixed_kwh"] +
                               row["evidence"]["variable_kwh"])
        self.assertTrue(eng.ledger.verify()["ok"])


class OverlappingRepairs(unittest.TestCase):
    def settle(self, baselines):
        eng = Engine(default_site())
        day = DayAgg(eng.A)
        a = eng.idx["B1"]
        day.prod_kw[a] = 1200.
        day.prod_min[a] = day.on_min[a] = 120  # 10 kW for two hours
        for i, pre in enumerate(baselines):
            eng.measures.append(dict(method="kw_drop", cause=("alignment_fix", "repair")[i],
                                     day0=0, t=600+i, asset=a, alert_id=i+1, by="Asha",
                                     pre=pre, pre_n=5, post=[], kwh=0., rupees=0., delta=0.))
        eng._settle_measures(1, day)
        return eng, day

    def test_same_drop_cannot_be_paid_again(self):
        eng, day = self.settle([12., 12.])
        self.assertEqual(len(eng.measures), 2)
        self.assertEqual(len(eng.ledger.rows), 1)
        self.assertEqual(eng.ledger.kwh, 4.)
        eng._settle_measures(2, day)
        self.assertEqual(eng.ledger.kwh, 8.)
        self.assertTrue(eng.ledger.verify()["ok"])

    def test_largest_observed_drop_bounds_both_orders(self):
        for pair in ([12., 13.], [13., 12.]):
            eng, _ = self.settle(pair)
            self.assertEqual(eng.ledger.kwh, 6.)
            self.assertEqual(sum(m["kwh"] for m in eng.measures), 6.)
            if pair[0] < pair[1]:
                self.assertEqual(eng.ledger.rows[-1]["evidence"]["already_attributed_kw"], 2.)


class OperatorCards(unittest.TestCase):
    def setUp(self):
        site = default_site()
        site.baseline_days = 0
        self.eng = Engine(site)
        self.data = np.zeros((16, self.eng.A))
        for aid, kw in (("M1", 6), ("B1", 12), ("K1", 3)):
            self.data[:, self.eng.idx[aid]] = kw
        self.eng.ingest_energy_block(480, self.data[:3])

    def test_bell_dashboard_and_floor_match(self):
        for lang in ("en", "ta", "hi"):
            queue = views.alerts(self.eng, lang)
            card, = queue["cards"]
            self.assertEqual(len(queue["open"]), 3)
            self.assertEqual(set(card["ids"]), {a["id"] for a in queue["open"]})
            self.assertEqual(card["ids"][0], next(a["id"] for a in queue["open"] if a["asset_id"] == "B1"))
            self.assertEqual(card["cost"], sum(a["cost"] for a in queue["open"]))
            floor = views.floor(self.eng, lang)
            self.assertEqual(len(floor["alerts"]), 1)
            ov = views.overview(self.eng, lang)
            self.assertEqual(floor["alerts"][0]["title"], ov["latest_alert"]["title"])
            self.assertEqual(ov["kpi"]["open_cards"], 1)
            self.assertEqual(ov["kpi"]["open_alerts"], 3)

    def test_only_the_selected_motor_can_earn_credit(self):
        aid = next(a["id"] for a in self.eng.alerts if a["asset_id"] == "M1")
        self.eng.ack_alert(aid, "Asha")
        self.data[3:, self.eng.idx["M1"]] = 0
        self.eng.ingest_energy_block(483, self.data[3:])
        row, = self.eng.ledger.rows
        self.assertEqual(row["asset_id"], "M1")
        self.assertEqual(row["minutes"], 12)
        self.assertEqual(views.alerts(self.eng)["counts"]["missed"], 2)
        self.assertEqual(len(self.eng.alerts), 3)

    def test_staggered_alert_is_separate_and_critical_first(self):
        self.data[3:, self.eng.idx["K2"]] = 3
        self.eng.ingest_energy_block(483, self.data[3:6])
        for aid in ("W1", "B1"):
            self.eng._alert("temperature", self.eng.idx[aid], 485, "critical", {"temp": 97., "normal": 60.})
        cards = views.alerts(self.eng)["cards"]
        self.assertEqual([c["severity"] for c in cards], ["critical", "critical", "warn", "warn"])
        self.assertEqual(sorted(len(c["ids"]) for c in cards), [1, 1, 1, 3])
        self.assertEqual(views.floor(self.eng)["alerts"][0]["severity"], "critical")
        self.assertEqual(views.overview(self.eng)["latest_alert"]["severity"], "critical")

    def test_different_idle_rules_do_not_merge(self):
        self.eng.ingest_energy_block(483, self.data[3:])
        self.data[:, self.eng.idx["W1"]] = 10
        self.eng.ingest_energy_block(1320, self.data[:3])
        d = views.alerts(self.eng)
        self.assertEqual({c["kind"] for c in d["cards"]}, {"after_shift", "overnight"})
        self.assertEqual({i for c in d["cards"] for i in c["ids"]}, {a["id"] for a in d["open"]})
