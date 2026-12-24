"""Repair estimates use comparable historical readings only with local evidence."""
import math
import tempfile
import unittest
from pathlib import Path

from kaan.gateway.engine import DayAgg, Engine
from kaan.gateway import uncertainty as u
from kaan.site import DAY, default_site, site_from_json, site_to_json

REFERENCE = dict(source="commissioning survey", fraction=.04, sd=.008, repairs=12)
PRE = [9.9, 10.1]*5


class AlignmentReference(unittest.TestCase):
    def test_config_round_trip_and_omission(self):
        config = site_to_json(default_site())
        blower = next(a for a in config["assets"] if a["id"] == "B1")
        blower["alignment_reference"] = REFERENCE
        self.assertEqual(site_to_json(site_from_json(config)), config)
        del blower["alignment_reference"]
        self.assertEqual(site_to_json(site_from_json(config)), config)

    def test_reject_invalid_references(self):
        config = site_to_json(default_site())
        for value in [None, True, 0, 1, math.inf, math.nan, "0.01"]:
            for field in ["fraction", "sd"]:
                config["assets"][0]["alignment_reference"] = dict(REFERENCE, **{field:value})
                with self.assertRaisesRegex(ValueError, "alignment_reference"):
                    site_from_json(config)
        for ref in [[], {}, dict(REFERENCE, repairs=4), dict(REFERENCE, source=" ")]:
            config["assets"][0]["alignment_reference"] = ref
            with self.assertRaisesRegex(ValueError, "alignment_reference"):
                site_from_json(config)

    def test_unreliable_or_incompatible_data_do_not_change_point_estimate(self):
        for pre, post in [(PRE[:4], [9.5]*9), (PRE, [9.5]*4), ([10]*8, [9.5]*7),
                          (PRE, [8]*9), (PRE, [10]*8), (PRE, [10.2]*6)]:
            self.assertEqual(u.alignment_offset(pre, post, REFERENCE, {}), 0.)

    def test_bidirectional_and_preserves_limits(self):
        for draw, sign in [(9.45, -1), (9.72, 1)]:
            proof = {}
            change = u.alignment_offset(PRE, [draw]*6, REFERENCE, proof)
            self.assertGreater(change*sign, 0)
            self.assertLessEqual(change, u.repair(PRE,[draw])[1])
            self.assertGreaterEqual(change, -proof["local_se_kw"])
            self.assertTrue(proof["reference_supported"])

    def test_between_repair_spread_is_not_divided_by_count(self):
        a = u.alignment_offset(PRE, [9.5]*6, REFERENCE, {})
        b = u.alignment_offset(PRE, [9.5]*6, dict(REFERENCE, repairs=500), {})
        self.assertEqual(a, b)

    def test_smooth_duration_step_keeps_dead_band_and_saturates(self):
        values = list(range(10, 111, 10))
        point, se, _ = u.overrun(values, 0, 45)
        for factor, expected in [(1, 0), (1.5, .25), (2, 1)]:
            for direction in [-1, 1]:
                ref = point-se + direction*factor*se
                proof = {}
                u.overrun(values, 0, 45, typical=ref, evidence=proof)
                self.assertAlmostEqual(proof["adjusted_min"]-proof["unadjusted_min"],
                                       direction*expected*se)


class AlignmentLedger(unittest.TestCase):
    def setUp(self):
        site = default_site()
        self.e = Engine(site)
        self.a = self.e.idx["B1"]
        site.assets[self.a].alignment_reference = dict(REFERENCE)
        for day, draw in enumerate(PRE):
            self.e.days[day] = self.day(draw)
        self.e.t = len(PRE)*DAY
        self.m = self.e.mark_measure("misalignment", "B1", "operator")

    def day(self, draw):
        g = DayAgg(self.e.A)
        g.prod_kw[self.a], g.prod_min[self.a] = 120*draw, 120
        g.on_min[self.a], g.kwh[self.a] = 120, 2*draw
        return g

    def advance(self, *draws):
        for draw in draws:
            self.e.t += DAY
            self.e._settle_measures(self.e.t//DAY, self.day(draw))

    def test_reference_frozen_at_ack_and_scoped(self):
        self.e.site.assets[self.a].alignment_reference["fraction"] = .1
        self.assertEqual(self.m["alignment_reference"], REFERENCE)
        self.assertNotIn("alignment_reference", self.e.mark_measure("drawing_more", "B1", "op"))
        self.e.site.assets[self.a].alignment_reference = None
        self.assertNotIn("alignment_reference", self.e.mark_measure("misalignment", "B1", "op"))

    def test_adverse_or_unchanged_use_cannot_trigger_savings(self):
        self.advance(*([10.,10.2]*8))
        self.assertFalse(self.e.ledger.rows)

    def test_gap_not_counted_as_evidence(self):
        self.advance(*([9.5]*4))
        g = self.day(9.)
        g.incomplete.add(self.a)
        self.e._settle_measures(15, g)
        self.assertEqual(self.m["alignment_hours"], 8.)
        self.assertEqual(len(self.m["post"]), 4)
        self.assertEqual(self.m["offset_kwh"], 0.)

    def test_cumulative_adjustment_applied_once(self):
        self.advance(*([9.5]*9))
        point, se = u.repair(PRE, [9.5])
        offset = u.alignment_offset(PRE, [9.5]*9, REFERENCE, {})
        self.assertAlmostEqual(self.m["kwh"], 18*(point-se+offset))
        self.assertAlmostEqual(sum(r["evidence"]["offset_change_kwh"] for r in self.e.ledger.rows),
                               offset*18)
        self.assertTrue(self.e.ledger.verify()["ok"])

    def test_catch_up_never_exceeds_raw_daily_drop(self):
        self.advance(*([9.75]*8))
        self.assertGreater(self.m["offset_kwh"], 0.)
        self.assertTrue(all(r["kwh_saved"] <= .5+1e-8 for r in self.e.ledger.rows))

    def test_recovery_cannot_pay_on_adverse_day(self):
        self.advance(*([9.45]*6))
        before = self.m["kwh"]
        self.advance(11.)
        self.assertEqual(self.m["kwh"], before)
        self.assertGreater(self.m["shortfall_kwh"], 0.)

    def test_checkpoint_retains_cumulative_state(self):
        self.advance(*([9.45]*6))
        with tempfile.TemporaryDirectory() as temp:
            f = str(Path(temp)/"state")
            self.e.save_state(f)
            restored = Engine.load_state(f)
        self.advance(9.6)
        restored._settle_measures(self.e.t//DAY, self.day(9.6))
        self.assertEqual(restored.measures[0]["kwh"], self.m["kwh"])
        self.assertEqual(restored.ledger.rows[-1]["evidence"], self.e.ledger.rows[-1]["evidence"])

    def test_pending_across_restart_then_released_once(self):
        self.advance(9.5, 9.5, 9.5, 9.5)
        self.assertFalse(self.e.ledger.rows)
        self.assertEqual(len(self.m["pending_alignment"]), 4)
        with tempfile.TemporaryDirectory() as temp:
            f = str(Path(temp)/"state")
            self.e.save_state(f)
            self.e = Engine.load_state(f)
            self.m = self.e.measures[0]
        self.advance(9.5, 9.5)
        self.assertEqual([r["t_start"]//DAY for r in self.e.ledger.rows], list(range(11,17)))
        self.assertEqual(self.e.ledger.rows[0]["evidence"]["confirmed_day"], 15)
        self.assertTrue(self.e.ledger.verify()["ok"])

    def test_ineffective_work_order_expires_without_releasing_early_lows(self):
        self.advance(*([9.9,10.1]*10))
        self.assertTrue(self.m["unverified_alignment"])
        self.assertFalse(self.m["pending_alignment"])
        self.advance(*([9.1]*10))
        self.assertFalse(self.e.ledger.rows)
        self.assertEqual(self.m["kwh"], 0.)

    def test_no_support_for_upward_adjustment_outside_reference_range(self):
        self.assertEqual(u.alignment_offset(PRE, [9.8]*8, REFERENCE, {}), 0.)
