"""Independent duration limits and a second check for persistent small reductions."""
from collections import defaultdict
from pathlib import Path
import tempfile
import unittest

from kaan.gateway.engine import DayAgg, Engine
from kaan.gateway import uncertainty as u
from kaan.site import DAY, default_site, site_from_json, site_to_json


class TailLimit(unittest.TestCase):
    runs = [32,35,40,41,44,45,47,52,57,65,70,80,210,230,240,260]
    profile = {"source":"independent sample", "minutes":{"10":20, "50":30, "70":30}}

    def predict(self, profile, runs=None, elapsed=10, typical=45):
        evidence = {}
        point, allowance, count = u.overrun(self.runs if runs is None else runs, elapsed,
                                             45, typical=typical, profile=profile, evidence=evidence)
        return point-allowance, evidence

    def test_conditional_reference_excludes_runs_already_finished(self):
        credit, proof = self.predict(self.profile)
        self.assertEqual(proof["profile_survivors"], 60)
        self.assertEqual(proof["duration_ceiling_min"], 50)
        self.assertEqual(credit, 50.)
        self.assertLess(credit,proof["before_ceiling_min"])

    def test_ceiling_cannot_raise_credit(self):
        high = dict(self.profile, minutes={"140":50})
        self.assertEqual(self.predict(high)[0], self.predict(None)[0])

    def test_no_profile_or_sparse_reference_keeps_existing_estimate(self):
        sparse = dict(self.profile, minutes={"5":100,"30":29})
        self.assertEqual(self.predict(sparse),self.predict(None))
        self.assertEqual(self.predict(self.profile,typical=None),self.predict(None,typical=None))

    def test_stable_short_and_late_histories_unchanged(self):
        for runs,t in [([45]*18, 7), (self.runs[:7],7), (self.runs,45),
                       ([30,35,40,50,55,60,65,70],10)]:
            self.assertEqual(self.predict(self.profile,runs,t),self.predict(None,runs,t))

    def test_config_legacy_and_invalid_profiles(self):
        d=site_to_json(default_site())
        del d["overrun_profile"]
        self.assertIsNone(site_from_json(d).overrun_profile)
        for counts in [{"0":3},{"-1":5},{"1440":1},{"5":True},{"2":0},{"03":20},
                       {"4":-8},{"1.5":30},{"9":3.1},[]]:
            with self.assertRaises(ValueError):
                site_from_json(dict(d,overrun_profile=dict(self.profile,minutes=counts)))

    def test_limit_is_meter_bounded_and_auditable(self):
        site=default_site()
        site.baseline_days=0
        site.overrun_profile=self.profile
        e=Engine(site)
        a=e.idx["M1"]
        e.baseline_overruns[a]=self.runs.copy()
        import numpy as np
        draw=np.zeros((10,e.A))
        draw[:,a]=6
        e.ingest_energy_block(1320,draw)
        e.ack_alert(1,"operator")
        e.ingest_energy_block(1330,draw[:4]*0)
        e.ingest_energy_block(1334,draw[:1])
        row,=e.ledger.rows
        self.assertEqual(row["minutes"],4)
        self.assertEqual(row["evidence"]["duration_ceiling_min"],50)
        self.assertEqual(row["evidence"]["profile_source"],"independent sample")
        self.assertTrue(e.ledger.verify()["ok"])


class SmallRepair(unittest.TestCase):
    pre=[10.1,9.9,10.1,9.9,10.1,9.9,10.]*2
    post=[p-.13 for p in pre]

    def setUp(self):
        self.e=Engine(default_site())
        self.a=self.e.idx["B1"]
        self.e.site.assets[self.a].alignment_reference=None
        for d,kw in enumerate(self.pre):
            self.e.days[d]=self.meter(kw)
        self.e.t=14*DAY
        self.m=self.e.mark_measure("misalignment","B1","Alex")

    def meter(self,kw):
        g=DayAgg(self.e.A)
        g.prod_kw[self.a],g.prod_min[self.a]=kw*240,240
        g.on_min[self.a],g.kwh[self.a]=240,kw*4
        g.cost[self.a]=kw*4*8
        return g

    def step(self,readings):
        for kw in readings:
            self.e.t+=DAY
            self.e._settle_measures(self.e.t//DAY,self.meter(kw))

    def test_review_is_a_single_planned_check(self):
        self.assertIsNone(u.sustained_small_drop(self.pre,self.post[:13]))
        self.assertIsNone(u.sustained_small_drop(self.pre,self.post+[9.7]))
        self.assertIsNone(u.sustained_small_drop(self.pre[:13],self.post))
        review=u.sustained_small_drop(self.pre,self.post)
        self.assertAlmostEqual(review["limit_kw"],review["mean_drop_kw"]-2*review["combined_se_kw"])
        self.assertFalse(u.alignment_confirmed(self.pre,self.post))

    def test_one_good_block_and_an_unchanged_block_do_not_qualify(self):
        self.assertIsNone(u.sustained_small_drop(self.pre,[9.3]*7+self.pre[:7]))
        self.assertIsNone(u.sustained_small_drop(self.pre,self.pre))
        self.assertIsNone(u.sustained_small_drop(self.pre,[10.1]*14))

    def test_review_limits_original_intervals(self):
        self.step(self.post[:13])
        self.assertFalse(self.e.ledger.rows)
        self.step(self.post[13:])
        limit=self.m["limited_alignment"]["limit_kw"]
        self.assertGreater(self.m["kwh"],0)
        self.assertIn("alignment_holdback",self.m)
        for row in self.e.ledger.rows:
            self.assertLessEqual(row["kw_metered"],limit+1e-6)
            self.assertEqual(row["evidence"]["confirmed_day"],28)
        self.assertAlmostEqual(self.m["kwh"]*8,self.m["rupees"])

    def test_strong_confirmation_after_restart_only_releases_difference(self):
        self.step(self.post)
        with tempfile.TemporaryDirectory() as tmp:
            path=str(Path(tmp)/"state")
            self.e.save_state(path)
            self.e=Engine.load_state(path)
            self.m=self.e.measures[0]
        self.step([9.8]*6)
        self.assertNotIn("limited_alignment",self.m)
        self.assertNotIn("alignment_holdback",self.m)
        self.assertTrue(any("strong_confirmation_day" in r["evidence"] for r in self.e.ledger.rows))
        totals=defaultdict(float)
        for r in self.e.ledger.rows:
            totals[r["t_start"]]+=r["kwh_saved"]
        for d,kw in enumerate(self.post+[9.8]*6,15):
            self.assertLessEqual(totals[d*DAY],4*(10-kw)+1e-7)
        self.assertAlmostEqual(self.e.ledger.kwh,self.m["kwh"],places=6)
        self.assertAlmostEqual(self.m["rupees"],8*self.m["kwh"])
        self.assertTrue(self.e.ledger.verify()["ok"])

    def test_weak_evidence_holdback_expires(self):
        self.step(self.post)
        old=self.m["kwh"]
        self.step([10.2]*6)
        self.assertNotIn("alignment_holdback",self.m)
        self.assertAlmostEqual(old,self.m["kwh"])
        self.assertFalse(any("strong_confirmation_day" in r["evidence"] for r in self.e.ledger.rows))

    def test_meter_gap_does_not_count_toward_two_blocks(self):
        self.step(self.post[:13])
        g=self.meter(1.)
        g.incomplete.add(self.a)
        self.e._settle_measures(28,g)
        self.assertEqual(len(self.m["post"]),13)
        self.assertFalse(self.e.ledger.rows)

