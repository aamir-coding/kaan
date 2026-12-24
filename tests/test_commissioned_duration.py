"""Commissioning median checks independent of simulation seeds and savings."""
import math
import os
import tempfile
import unittest

import numpy as np

from kaan.gateway import uncertainty
from kaan.gateway.engine import Engine
from kaan.site import default_site, site_from_json, site_to_json


class CommissionedDuration(unittest.TestCase):
    long = [35, 40, 45, 60, 65, 70, 75, 80, 85, 90]
    short = [15, 20, 25, 28, 30, 32, 34, 40, 45, 50]

    def estimate(self, data, elapsed=10, typical=45):
        proof = {}
        point, allowance, n = uncertainty.overrun(data, elapsed, 45, typical=typical, evidence=proof)
        return point-allowance, proof

    def test_missing_reference_preserves_history_rule(self):
        for samples in (self.long, self.short):
            point, allowance, _ = uncertainty.overrun(samples,10,45)
            self.assertEqual(self.estimate(samples,typical=None), (point-allowance,{}))

    def test_short_history_and_unsupported_center_are_ignored(self):
        for samples, ref in [(self.long[:7],45), (self.short,100), (self.long,12)]:
            self.assertEqual(self.estimate(samples,typical=ref), self.estimate(samples,typical=None))

    def test_late_stop_keeps_conditional_history(self):
        samples = [5]*4 + self.long
        self.assertEqual(self.estimate(samples), self.estimate(samples,typical=None))
        self.assertEqual(self.estimate(self.long*2,45), self.estimate(self.long*2,45,None))

    def test_site_median_is_total_not_remaining(self):
        _, proof = self.estimate(self.long)
        target = 45 * np.mean(self.long) / np.median(self.long) - 10
        self.assertAlmostEqual(proof["reference_remaining_min"],target)
        self.assertEqual(proof["median_total_min"],np.median(self.long))

    def test_high_and_low_samples_move_in_opposite_directions(self):
        for data, sign in ((self.long, -1), (self.short, 1)):
            credit, proof = self.estimate(data)
            change = credit-proof["unadjusted_min"]
            self.assertGreater(change*sign,0)
            self.assertLessEqual(abs(change),proof["sample_se_min"]+1e-8)
            self.assertLessEqual(credit,np.mean(data)-10+1e-8)
            self.assertEqual(credit,proof["adjusted_min"])

    def test_reference_inside_tolerance_does_nothing(self):
        data = [40,41,42,43,44,46,47,48,49,50]
        c, proof = self.estimate(data,typical=44.5)
        self.assertAlmostEqual(c,proof["unadjusted_min"])

    def test_no_history_and_sparse_tail_are_unchanged(self):
        self.assertEqual(self.estimate([]), (35.,{}))
        self.assertEqual(self.estimate([5]*10+[400]), (0.,{}))

    def test_equal_runs_remain_exact(self):
        self.assertEqual(self.estimate([80]*20), (70.,{}))

    def test_checkpoint_and_actual_early_restart(self):
        site=default_site()
        site.baseline_days=0
        e=Engine(site)
        a=e.idx["M1"]
        e.baseline_overruns[a]=self.long.copy()
        kw=np.zeros((10,e.A))
        kw[:,a]=6
        e.ingest_energy_block(1320,kw)
        e.ack_alert(1,"operator")
        e.ingest_energy_block(1330,kw[:2]*0.)
        with tempfile.TemporaryDirectory() as tmp:
            path=os.path.join(tmp,"state")
            e.save_state(path)
            e=Engine.load_state(path)
        e.ingest_energy_block(1332,kw[:1])
        row,=e.ledger.rows
        self.assertEqual(row["minutes"],2)
        self.assertAlmostEqual(row["kwh_saved"],.2)
        self.assertEqual(row["evidence"]["ended_by"],"restart")
        self.assertEqual(row["evidence"]["typical_total_min"],45)
        self.assertTrue(e.ledger.verify()["ok"])

    def test_missing_ack_still_pays_nothing(self):
        site=default_site()
        site.baseline_days=0
        e=Engine(site)
        a=e.idx["M1"]
        e.baseline_overruns[a]=self.short.copy()
        kw=np.zeros((100,e.A))
        kw[:10,a]=6
        e.ingest_energy_block(1320,kw)
        self.assertFalse(e.ledger.rows)


class SiteReference(unittest.TestCase):
    def test_json_roundtrip_and_legacy_omission(self):
        d=site_to_json(default_site())
        self.assertEqual(site_from_json(d).typical_overrun_min,45)
        d["typical_overrun_min"]=37.5
        self.assertEqual(site_to_json(site_from_json(d))["typical_overrun_min"],37.5)
        del d["typical_overrun_min"]
        self.assertIsNone(site_from_json(d).typical_overrun_min)

    def test_invalid_reference(self):
        d=site_to_json(default_site())
        for val in (True,0,-1,1440,"45",math.nan,math.inf):
            with self.subTest(val=val), self.assertRaisesRegex(ValueError,"typical_overrun_min"):
                site_from_json(dict(d,typical_overrun_min=val))
