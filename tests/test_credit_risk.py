"""Safety and attribution of credit estimates, independent of the plant twin."""
import math
import unittest

import numpy as np

from kaan.gateway import compressor, uncertainty
from kaan.gateway.engine import DayAgg, Engine
from kaan.site import BREAK, DAY, PROD, SHUT, default_site


class RemainingRunTests(unittest.TestCase):
    def test_stable_history_keeps_full_remaining_time(self):
        self.assertEqual(uncertainty.overrun([12, 25, 25, 25], 12, 45), (13., 0., 3))

    def test_sparse_tail_cannot_extrapolate_a_single_long_run(self):
        self.assertEqual(uncertainty.overrun([8, 10, 300], 10, 45), (0., 0., 1))

    def test_uncertain_history_reports_point_and_margin_separately(self):
        point, margin, count = uncertainty.overrun([10, 20, 30], 5, 45)
        self.assertEqual((point, count), (15., 3))
        self.assertAlmostEqual(margin, 10 / math.sqrt(3))

    def test_only_unassisted_completed_runs_outside_ack_window_teach(self):
        eng = Engine(default_site())
        a = eng.idx["B1"]
        t = eng.baseline_end + DAY
        eng.baseline_overruns[a] = [20, 20]
        eng.alerts.append(dict(ack_t=t - 40))
        ep = dict(asset=a, kind="after_shift", end=t - 45, minutes=20, ended_by="switch_off", alert_id=None)
        eng.episodes.extend([ep, dict(ep, minutes=190, alert_id=1),
                             dict(ep, minutes=200, ended_by="meter_gap"),
                             dict(ep, minutes=180, end=t - 10)])
        self.assertEqual(eng._remaining(a, 5, t), (15., 0., 3))

    def test_repair_daily_uncertainty(self):
        self.assertEqual(uncertainty.repair([10., 10.], [8., 8.]), (2., 0.))
        point, allowance = uncertainty.repair([9., 11.], [8.])
        self.assertEqual(point, 2.)
        self.assertAlmostEqual(allowance, 1.)

    def test_repair_excludes_unloaded_day_and_uses_equivalent_hours(self):
        eng = Engine(default_site())
        a = eng.idx["B1"]
        m = dict(method="kw_drop", cause="alignment_fix", asset=a, pre=10., pre_n=2,
                 before_days=[10., 10.], day0=0, t=5, alert_id=None, by="test",
                 kwh=0., rupees=0., post=[])
        eng.measures.append(m)
        g = DayAgg(eng.A)
        g.kwh[a], g.on_min[a] = 20., 180
        eng._settle_measures(1, g)
        self.assertFalse(eng.ledger.rows)
        g.prod_kw[a], g.prod_min[a] = 960., 120
        eng._settle_measures(2, g)
        row, = eng.ledger.rows
        self.assertAlmostEqual(row["kwh_saved"], 5.)  # 2 kW x 2.5 equivalent hours
        self.assertEqual(row["evidence"]["allowance_kw"], 0.)


class BreakDemandTests(unittest.TestCase):
    def setUp(self):
        self.history = [dict(rate=rate, quiet=.4 + .02 * rate, trim_low=6., alone=120)
                        for rate in range(1, 10)]

    def test_adjustment_is_clipped_and_optional(self):
        model = compressor.calibrate(self.history, 20., .3)
        fit = model["output_fit"]
        self.assertAlmostEqual(model["before"], .5)
        self.assertAlmostEqual(compressor.correction(fit, 20.), .08)
        self.assertAlmostEqual(compressor.correction(fit, .2), -.08)
        for rate in (0, None, float("nan"), -1):
            self.assertEqual(compressor.correction(fit, rate), 0.)

    def test_no_adjustment_with_sparse_flat_or_unstable_baseline(self):
        for history in (self.history[:6], [dict(p, rate=2.) for p in self.history],
                        [dict(p, quiet=.45) for p in self.history],
                        [dict(p, quiet=.5) for p in self.history[:-1]] + self.history[-1:],
                        [*self.history[:-1], dict(self.history[-1], rate=None)]):
            self.assertIsNone(compressor.output_adjustment(history))

    def test_output_drop_alone_earns_nothing_and_real_reduction_survives(self):
        model = compressor.calibrate(self.history, 20., .3)
        mode = np.full(30, BREAK)
        # Reference at the median output is 20 kW. At one unit/minute
        # the machine already draws just 16.8 kW before any repair.
        kw = np.array([[16.8, 0.]] * 30)
        for _ in range(3):
            self.assertIsNone(compressor.estimate(model, mode, kw, [40., 20.], [2., 1.], 1.))
        model = compressor.calibrate(self.history, 20., .3)
        kw[:, 0] -= 2.
        power, proof = compressor.estimate(model, mode, kw, [40., 20.], [2., 1.], 1.)
        np.testing.assert_allclose(power, 2.)
        self.assertAlmostEqual(proof["output_adjustment"], -.08)


class MeteredOverlap(unittest.TestCase):
    def run_pair(self, trim_gap):
        site = default_site()
        site.baseline_days = 0
        e = Engine(site)
        # Three complete days before Saturday. The workday before Sunday
        # has the leak fixed and an independently confirmed overnight stop.
        for d in range(2, 6):
            mode = site.week_mode[d*DAY:(d+1)*DAY]
            kw = np.zeros((DAY, e.A))
            kw[mode == BREAK, :2] = [18. if d == 5 else 20., 0.]
            kw[mode == PROD, :2] = [35., 0.]
            kw[400:450, :2] = [40., 8.]
            if d < 5:
                e.ingest_energy_block(d*DAY, kw)
                continue
            kw[1320:1330, 0] = 18.
            e.ingest_energy_block(d*DAY, kw[:1])
            m = e.mark_measure("leak", "C1", "maintenance")
            self.assertTrue(m["staging"])
            e.ingest_energy_block(d*DAY+1, kw[1:1330])
            overnight = next(a for a in e.alerts if a["kind"] == "overnight" and a["asset_id"] == "C1")
            e.ack_alert(overnight["id"], "technician")
            e.ingest_energy_block(d*DAY+1330, kw[1330:])
        sunday = np.zeros((DAY+1, e.A))
        if trim_gap:
            sunday[30, 1] = np.nan
        e.ingest_energy_block(6*DAY, sunday)
        self.assertTrue(e.ledger.verify()["ok"])
        repair, stop = e.ledger.rows
        self.assertEqual(repair["cause"], "leak_repair")
        self.assertEqual(repair["minutes"], 1330-360)
        self.assertEqual(stop["cause"], "overnight")
        self.assertEqual(stop["minutes"], 470)
        self.assertEqual(stop["kw_metered"], 18.)
        return stop

    def test_one_reference_for_off_minutes_and_never_two_credits(self):
        stop = self.run_pair(False)
        self.assertAlmostEqual(stop["kwh_saved"], 20 * 470 / 60)
        self.assertAlmostEqual(stop["evidence"]["restored_kwh"], 2 * 470 / 60)

    def test_trim_silence_after_midnight_disables_combined_reference(self):
        stop = self.run_pair(True)
        self.assertAlmostEqual(stop["kwh_saved"], 18 * 470 / 60)
        self.assertNotIn("restored_kwh", stop["evidence"])


class OvernightTests(unittest.TestCase):
    def setUp(self):
        e = self.eng = Engine(default_site())
        self.m = dict(id=1, method="leak_repair", cause="leak_repair", asset=e.lead,
                      staging={"before": .5}, day0=4, t=4*DAY, by="test", alert_id=None,
                      lead_full_kw=40., delta=2., verified_day=5, running_at_close=True,
                      kwh=0., rupees=0.)
        e.measures.append(self.m)
        self.stop = dict(kind="overnight", t_off=6*DAY-60, asset=e.lead, lead_only=True, kw=18.)

    def test_overnight_reference_requires_verified_same_day_and_lead_only(self):
        self.assertEqual(self.eng._overnight_reference(self.stop), (2., 1))
        for change in ({"lead_only": False}, {"asset": self.eng.comp[1]}, {"t_off": 6*DAY},
                       {"kind": "break_idle"}, {"t_off": 4*DAY}):
            self.assertEqual(self.eng._overnight_reference(dict(self.stop, **change)), (0., None))

    def test_combined_credit_capped_by_observed_before_power(self):
        self.assertEqual(self.eng._overnight_reference(dict(self.stop, kw=19.5))[0], .5)
        self.assertEqual(self.eng._overnight_reference(dict(self.stop, kw=22.))[0], 0.)

    def test_restart_pays_only_the_observed_off_interval(self):
        e = self.eng
        t = self.stop["t_off"]
        al = e._alert("overnight", e.lead, t-5, "warn", {})
        al.update(ack_t=t, ack_by="shift")
        info = dict(self.stop, end=t+30, expected=t+420, ended_by="restart")
        e.pending[al["id"]] = info
        e._settle_idle(al, info, t+30)
        row, = e.ledger.rows
        self.assertEqual(row["kw_metered"], 18.)
        self.assertEqual(row["kwh_saved"], 10.)
        self.assertEqual(row["evidence"]["restored_kwh"], 1.)
        self.assertTrue(e.ledger.verify()["ok"])

    def test_continuation_ends_on_stop_trim_or_reversion(self):
        for change in ([0., 0.], [18., 5.], [20., 0.], [18., np.nan]):
            kw = np.array([[18., 0.], [19., 0.], change, [18., 0.]])
            power = compressor.continuation(np.full(4, SHUT), kw, [1., 1.], 2., 4, 20.)
            np.testing.assert_allclose(power, [2., 1.])

    def test_workday_without_a_valid_break_cannot_borrow_yesterdays_drop(self):
        self.assertIsNone(compressor.continuation(np.array([SHUT, PROD]),
                          np.array([[18., 0.]]*2), [1., 1.], 2., 1, 20.))

    def test_meter_gap_or_stale_day_prevents_carry(self):
        e = self.eng
        e.ring[:, e.lead] = 18.
        g = DayAgg(e.A)
        g.incomplete.add(e.comp[1])
        e._settle_measures(6, g)
        g.incomplete.clear()
        self.m["verified_day"] = 4
        e._settle_measures(6, g)
        self.assertFalse(e.ledger.rows)

    def test_sunday_carry_is_bounded_by_morning(self):
        e = self.eng
        e.ring[:, e.lead] = 18.
        e._settle_measures(6, DayAgg(e.A))
        row, = e.ledger.rows
        self.assertEqual(row["t_end"], e.site.next_morning(6*DAY))
        self.assertEqual(row["kwh_saved"], 12.)
        self.assertEqual(row["evidence"]["continuation_from_day"], 5)

    def test_already_stopped_has_no_second_credit(self):
        e = self.eng
        self.m["running_at_close"] = False
        e.ring[:, e.lead] = 18.
        e._settle_measures(6, DayAgg(e.A))
        self.assertFalse(e.ledger.rows)
