"""Independent checks on persistence and capped, delayed repair settlement."""
from collections import defaultdict
from pathlib import Path
from random import Random
import statistics
import tempfile
import unittest

from kaan.gateway import uncertainty as u
from kaan.gateway.engine import Engine, DayAgg
from kaan.site import DAY, default_site


class Persistence(unittest.TestCase):
    def test_step_is_not_serial_noise(self):
        self.assertEqual(u.lag_one([10.]*10,[9.]*6), 0)
        self.assertTrue(u.alignment_confirmed([10.]*10,[9.]*6))

    def test_adjacent_pairs_do_not_cross_work_order(self):
        self.assertAlmostEqual(u.lag_one([1.,1.,3.,3.],[6.,6.,4.,4.]),.25)
        self.assertAlmostEqual(u.lag_one([11.,11.,13.,13.],[6.,6.,4.,4.]),.25)

    def test_alternation_cannot_lower_the_original_hurdle(self):
        pre = [10.2,9.8]*8
        post = [10.1,9.7]*8
        self.assertLess(u.lag_one(pre,post),0)
        self.assertFalse(u.alignment_confirmed(pre,post))

    def test_clustered_first_week_waits_for_replication(self):
        pre = [10.1]*9+[9.9]*9
        first = [9.4]*5
        self.assertTrue(u._strong_drop(pre,first))
        self.assertFalse(u.alignment_confirmed(pre,first))
        evidence = {}
        self.assertTrue(u.alignment_confirmed(pre,first*2,evidence))
        self.assertTrue(evidence["split_required"])
        self.assertGreater(evidence["lag_one"],0.)

    def test_work_order_with_only_one_low_week_cannot_pass_at_expiry(self):
        pre = [10.1]*9+[9.9]*9
        post = [9.4]*5+[10.1]*15
        self.assertFalse(any(u.alignment_confirmed(pre,post[:n]) for n in range(5,21)))

    def test_final_review_cannot_originate_a_new_claim(self):
        pre = [10.2,9.8]*9
        post = [10.,9.6]*10
        self.assertTrue(u._supported(pre,post,2.5))
        self.assertFalse(any(u._strong_drop(pre,post[:n]) for n in range(5,21)))
        self.assertFalse(u.alignment_confirmed(pre,post))

    def test_final_review_requires_prior_strong_hit_and_both_halves(self):
        pre = [10.1]*9+[9.9]*9
        post = [9.92]*10+[9.81]*10
        self.assertTrue(any(u._strong_drop(pre,post[:n]) for n in range(5,21)))
        evidence = {}
        self.assertTrue(u.alignment_confirmed(pre,post,evidence))
        self.assertTrue(evidence["final_review"])
        self.assertTrue(u._strong_drop(pre,post[:evidence["original_hit_day"]]))
        self.assertFalse(u.alignment_confirmed(pre,post[:10]+[10.1]*10))


    def test_serial_wait_is_visible_but_does_not_promise_credit(self):
        from kaan.gateway.views import _alignment_status
        m = dict(pending_alignment=[],before_days=[10.1]*9+[9.9]*9,post=[9.4]*5)
        self.assertIn("second check",_alignment_status(m))
        m["unverified_alignment"] = True
        self.assertIn("Unverified",_alignment_status(m))

    def test_ineffective_correlated_repair_is_held(self):
        rng = Random(18043)
        sequence = [rng.gauss(0,1)]
        for _ in range(37):
            sequence.append(.5*sequence[-1]+.75**.5*rng.gauss(0,1))
        kw = [16*(1+.01*x) for x in sequence]
        a,b = kw[17::-1],kw[18:]
        self.assertTrue(any(u._strong_drop(a,b[:day]) for day in range(5,21)))
        self.assertFalse(any(u.alignment_confirmed(a,b[:day]) for day in range(5,21)))
        self.assertIsNone(u.sustained_small_drop(a,b[:14]))


class Reconciliation(unittest.TestCase):
    def setUp(self):
        self.e = Engine(default_site())
        self.a = self.e.idx["B1"]
        rng = Random(14072)
        self.pre = [16*rng.gauss(1,.01) for _ in range(18)]
        self.after = [16*rng.gauss(1,.01)*.99 for _ in range(18)]
        for d,v in enumerate(self.pre):
            self.e.days[d] = self.meter(v)
        self.e.t = 18*DAY
        self.m = self.e.mark_measure("misalignment","B1","Maya")

    def meter(self,v):
        g = DayAgg(self.e.A)
        g.prod_kw[self.a],g.prod_min[self.a] = v*840,840
        g.on_min[self.a],g.kwh[self.a] = 840,v*14
        g.cost[self.a] = v*14*8
        return g

    def step(self,values):
        for v in values:
            self.e.t += DAY
            self.e._settle_measures(self.e.t//DAY,self.meter(v))

    def additions(self):
        return [r for r in self.e.ledger.rows if "reconciliation_day" in r["evidence"]]

    def test_day_18_caps_energy_and_preserves_prices(self):
        self.step(self.after[:17])
        self.assertFalse(self.additions())
        self.step(self.after[17:])
        self.assertTrue(self.additions())
        proof = self.additions()[0]["evidence"]
        self.assertLessEqual(self.m["kwh"],proof["reconciliation_limit_kw"]*proof["reconciliation_hours"]+1e-7)
        self.assertAlmostEqual(8*self.m["kwh"],self.m["rupees"])
        self.assertTrue(self.e.ledger.verify()["ok"])

    def test_no_repeat_release_on_restart_or_promotion(self):
        self.step(self.after)
        count = len(self.additions())
        self.assertGreater(count,0)
        with tempfile.TemporaryDirectory() as d:
            f = str(Path(d)/"state")
            self.e.save_state(f)
            self.e = Engine.load_state(f)
            self.m = self.e.measures[0]
        self.step([15.4,15.4])
        self.assertEqual(len(self.additions()),count)
        self.assertNotIn("alignment_holdback",self.m)
        self.assertTrue(any("strong_confirmation_day" in r["evidence"] for r in self.e.ledger.rows))
        totals = defaultdict(float)
        for r in self.e.ledger.rows:
            totals[r["t_start"]//DAY] += r["kwh_saved"]
        for day,v in enumerate(self.after+[15.4,15.4],19):
            self.assertLessEqual(totals[day],14*max(0.,statistics.mean(self.pre)-v)+1.e-6)
        self.assertTrue(self.e.ledger.verify()["ok"])

    def test_missing_observations_do_not_count(self):
        self.step(self.after[:17])
        bad = self.meter(1.)
        bad.incomplete.add(self.a)
        self.e.t += DAY
        self.e._settle_measures(self.e.t//DAY,bad)
        self.assertFalse(self.additions())
        self.assertEqual(len(self.m["post"]),17)
        self.step(self.after[17:])
        self.assertTrue(self.additions())

    def test_missing_baseline_block_cannot_reconcile(self):
        self.step(self.after[:17])
        self.m["before_days"] = self.m["before_days"][:14]
        self.step(self.after[17:])
        self.assertFalse(self.additions())

    def test_adverse_followup_cannot_reconcile(self):
        self.step(self.after[:14]+[16.3]*4)
        self.assertFalse(self.additions())

    def test_legacy_limited_work_has_no_implied_budget(self):
        self.step(self.after[:17])
        self.m.pop("limited_hours")
        self.step(self.after[17:])
        self.assertFalse(self.additions())
