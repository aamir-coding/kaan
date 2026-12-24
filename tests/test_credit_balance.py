"""Regression tests for the three sources of residual ledger error."""
import os
import tempfile
import unittest

import numpy as np

from kaan.gateway import compressor, uncertainty
from kaan.gateway.engine import DayAgg, Engine
from kaan.site import DAY, default_site


class RemainingDuration(unittest.TestCase):
    def test_high_outlier_bounded_without_mutating_history(self):
        data = [40, 45, 50, 50, 50, 55, 60, 400]
        point, se, n = uncertainty.overrun(data, 10, 45)
        self.assertEqual(n, 8)
        self.assertEqual(data[-1], 400)
        # Inclusive quartiles of the remaining sample are 38.75 and 46.25.
        bounded = [30, 35, 40, 40, 40, 45, 50, 57.5]
        raw = np.array(data) - 10
        self.assertAlmostEqual(point, np.mean(raw))
        self.assertAlmostEqual(point - se, min(np.mean(bounded), np.mean(raw)-np.std(raw,ddof=1)/np.sqrt(8)))

    def test_tail_limit_can_bind_without_double_allowance(self):
        values = [40]*18 + [100, 100]
        point, reserve, _ = uncertainty.overrun(values, 10, 45)
        self.assertEqual(point, 36.)
        self.assertEqual(reserve, 6.)
        self.assertEqual(point - reserve, 30.)

    def test_sampling_limit_can_bind_without_double_allowance(self):
        values = [40, 42, 43, 45, 47, 49, 51, 80]
        point, reserve, _ = uncertainty.overrun(values, 0, 45)
        self.assertAlmostEqual(point, np.mean(values))
        self.assertAlmostEqual(reserve, np.std(values, ddof=1) / np.sqrt(8))

    def test_eight_eligible_runs_required_after_conditioning(self):
        p, _, n = uncertainty.overrun([5, 9, 20, 22, 25, 26, 27, 29, 200], 10, 45)
        self.assertEqual(n, 7)
        self.assertEqual(p, np.mean([10, 12, 15, 16, 17, 19, 190]))

    def test_consistently_long_runs_still_qualify(self):
        self.assertEqual(uncertainty.overrun([240]*10, 30, 45), (210., 0., 10))


class MatchedBreaks(unittest.TestCase):
    @staticmethod
    def profile(x, y, measured=True):
        return dict(rate=x, quiet=y, trim_low=6. if measured else None, alone=120)

    def setUp(self):
        self.days = [self.profile(x, .40 + .02*x) for x in range(1, 9)]
        self.model = compressor.calibrate(self.days, 20., .3)

    def test_rated_days_do_not_contaminate_measured_slope(self):
        extra = [self.profile(i, .6 - .03*i, False) for i in range(1, 5)]
        m = compressor.calibrate(self.days + extra, 20., .3)
        self.assertEqual(m["days"], 8)
        self.assertAlmostEqual(m["output_fit"]["slope"], .02)
        self.assertAlmostEqual(m["before"], .49)

    def test_sparse_measured_days_cannot_teach_slope(self):
        m = compressor.calibrate(self.days[:6]+[self.profile(7, .54, False)], 20., .3)
        self.assertIsNone(m["output_fit"])

    def observe(self, x, drop=.03, measured=True):
        p = self.profile(x, .40 + .02*x - drop, measured)
        return compressor.normalized_break(self.model, p, x)

    def test_different_output_ranges_compared_at_common_value(self):
        for x in range(6, 12):
            self.assertIsNone(self.observe(x)[2])
        current, post, matched = self.observe(12)
        self.assertEqual(matched, 6)
        self.assertAlmostEqual(current, .46)
        self.assertAlmostEqual(post, .46)

    def test_same_load_curve_no_invented_drop(self):
        for x in range(6, 13):
            current, post, matched = self.observe(x, drop=0.)
        self.assertEqual(matched, 6)
        self.assertAlmostEqual(current, self.model["before"])
        self.assertAlmostEqual(post, self.model["before"])

    def test_no_common_support_no_matched_claim(self):
        for x in range(10, 25):
            self.assertIsNone(self.observe(x)[2])
        self.assertEqual(len(self.model["break_history"]), 14)

    def test_missing_current_capacity_prevents_matching(self):
        for x in range(3, 10):
            self.observe(x)
        self.assertIsNone(self.observe(10, measured=False)[2])

    def test_old_checkpoint_keeps_prior_history(self):
        self.model["recent"] = [.46]*6
        now, post, matched = self.observe(5)
        self.assertIsNone(matched)
        self.assertAlmostEqual(post, .46)
        self.assertEqual(len(self.model["recent"]), 7)


class RepairDays(unittest.TestCase):
    def setUp(self):
        self.eng = Engine(default_site())
        self.a = self.eng.idx["B1"]
        self.eng.measures.append(dict(method="kw_drop", cause="alignment_fix",
            asset=self.a, pre=10., pre_n=2, before_days=[10.,10.], day0=0, t=5,
            alert_id=None, by="test", kwh=0., rupees=0., post=[]))

    def settle(self, day, draw, gap=False):
        g = DayAgg(self.eng.A)
        g.prod_kw[self.a], g.prod_min[self.a] = 120 * draw, 120
        g.on_min[self.a], g.kwh[self.a] = 120, 2 * draw
        if gap:
            g.incomplete.add(self.a)
        self.eng._settle_measures(day, g)

    def test_low_first_day_not_repeated(self):
        self.settle(1, 7)
        self.settle(2, 10)
        self.settle(3, 9)
        self.assertEqual([r["kwh_saved"] for r in self.eng.ledger.rows], [6.,2.])

    def test_carry_survives_reboot_and_skips_silent_meter(self):
        self.settle(1, 11)
        self.settle(2, 5, gap=True)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "state")
            self.eng.save_state(path)
            self.eng = Engine.load_state(path)
        self.settle(3, 8)
        row, = self.eng.ledger.rows
        self.assertEqual(row["kwh_saved"], 2.)
        self.assertEqual(row["evidence"]["debit_applied_kwh"], 2.)
        self.assertEqual(row["t_start"], 3 * DAY)
        self.assertTrue(self.eng.ledger.verify()["ok"])

    def test_alternating_adverse_and_good_days_have_no_net_credit(self):
        for day in range(1, 13):
            self.settle(day, 11 if day % 2 else 9)
        self.assertFalse(self.eng.ledger.rows)

    def test_overlapping_repair_actions_still_share_one_reduction(self):
        self.eng.measures.append(dict(self.eng.measures[0], post=[], cause="repair"))
        self.settle(1, 9)
        self.settle(2, 8)
        self.assertEqual(self.eng.ledger.kwh, 6.)
