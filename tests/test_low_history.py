"""Regression checks for low duration histories and noisy work orders."""
import math
from random import Random
import statistics
import tempfile
import unittest
from pathlib import Path

import numpy as np

from kaan.gateway import uncertainty
from kaan.gateway.engine import Engine, DayAgg
from kaan.site import DAY, default_site


class DurationEvidence(unittest.TestCase):
    # Both the independent remaining time and commissioned median lie
    # within the observed local range. No simulated truth is required.
    history = [33,36,41,43,45,45,46,48,58,64]*5
    profile = {"allow_restoration":True,"source":"unassisted meter survey","minutes":{"10":20,"53":60,"57":60}}

    def estimate(self, profile=None, elapsed=10, history=None):
        proof = {}
        point, allowance, count = uncertainty.overrun(
            history or self.history, elapsed, 45, typical=45, profile=profile, evidence=proof)
        return point-allowance, proof

    def test_partial_restoration_bounded_by_observed_mean(self):
        original, _ = self.estimate()
        credit, proof = self.estimate(self.profile)
        self.assertGreater(credit, original)
        self.assertLessEqual(credit,statistics.mean(self.history)-10)
        self.assertLessEqual(proof["restored_min"],proof["sample_se_min"])
        self.assertAlmostEqual(original+proof["restored_min"],credit)

    def test_already_ended_runs_excluded(self):
        _, proof = self.estimate(self.profile)
        self.assertEqual(proof["profile_survivors"],120)
        self.assertEqual(proof["profile_mean_min"],45)
        self.assertAlmostEqual(proof["combined_se_min"], math.hypot(
            statistics.stdev(self.history)/math.sqrt(50),2/math.sqrt(119)))

    def test_unrepresentative_and_sparse_references_ignored(self):
        for counts in ({"240":100},{"55":29},{"8":1000},{"41":100}):
            candidate=dict(self.profile,minutes=counts)
            self.assertEqual(self.estimate(candidate),self.estimate())

    def test_no_adjustment_inside_tolerance(self):
        candidate=dict(self.profile,minutes={"47":300})
        self.assertEqual(self.estimate(candidate),self.estimate())

    def test_shorter_local_median_vetoes_restoration(self):
        history = [33,36,41,43,44,44,46,48,58,64]*5
        self.assertEqual(self.estimate(self.profile,history=history),
                         self.estimate(history=history))

    def test_prior_profiles_and_explicit_opt_out_retain_ceiling_only(self):
        from kaan.site import site_from_json, site_to_json
        profile = dict(self.profile)
        del profile["allow_restoration"]
        for ref in (profile, dict(profile,allow_restoration=False)):
            self.assertEqual(self.estimate(ref),self.estimate())
        config = site_to_json(default_site())
        self.assertIs(site_from_json(config).overrun_profile["allow_restoration"], True)
        for flag in (0,1,"true",None):
            with self.assertRaises(ValueError):
                site_from_json(dict(config,overrun_profile=dict(profile,allow_restoration=flag)))

    def test_reference_dispersion_matters(self):
        noisy=dict(self.profile,minutes={"12":50,"98":50})
        self.assertEqual(self.estimate(noisy),self.estimate())

    def test_no_double_adjustment_for_long_tails(self):
        long = [32,35,40,41,44,45,47,52,57,65,70,80,210,230,240,260]
        _, proof=self.estimate(self.profile,history=long)
        self.assertIn("duration_ceiling_min",proof)
        self.assertNotIn("restored_min",proof)

    def test_real_stop_overrides_the_estimate_after_restart(self):
        site=default_site()
        site.baseline_days=0
        site.overrun_profile=self.profile
        e=Engine(site)
        a=e.idx["M1"]
        e.baseline_overruns[a]=self.history.copy()
        kw=np.zeros((10,e.A))
        kw[:,a]=6
        e.ingest_energy_block(1320,kw)
        e.ack_alert(1,"operator")
        e.ingest_energy_block(1330,kw[:2]*0.)
        with tempfile.TemporaryDirectory() as d:
            path=str(Path(d)/"checkpoint")
            e.save_state(path)
            e=Engine.load_state(path)
        e.ingest_energy_block(1332,kw[:1])
        row,=e.ledger.rows
        self.assertEqual(row["minutes"],2)
        self.assertEqual(row["evidence"]["profile_source"],self.profile["source"])
        self.assertTrue(e.ledger.verify()["ok"])


class ShortWindow(unittest.TestCase):
    def test_quiet_followup_cannot_erase_baseline_variation(self):
        pre=[9.8,10.2]*8
        post=[9.76]*5
        self.assertGreater(statistics.mean(pre)-statistics.mean(post),
                           4*statistics.stdev(pre)/len(pre)**.5)
        self.assertFalse(uncertainty.alignment_confirmed(pre,post))

    def test_large_improvement_and_constant_readings(self):
        self.assertTrue(uncertainty.alignment_confirmed([9.8,10.2]*8,[9.]*5))
        self.assertTrue(uncertainty.alignment_confirmed([10.]*8,[9.]*5))
        self.assertFalse(uncertainty.alignment_confirmed([10.]*8,[10.]*8))

    def test_higher_followup_variance_still_matters(self):
        self.assertFalse(uncertainty.alignment_confirmed([10.]*10,[8.,11.,9.,10.,10.]))

    def test_longer_history_uses_measured_variation(self):
        pre=[9.8,10.2]*8
        self.assertFalse(uncertainty.alignment_confirmed(pre,[9.75]*9))
        self.assertTrue(uncertainty.alignment_confirmed(pre,[9.75]*10))

    def test_ineffective_work_order_stays_uncredited(self):
        rng=Random(14070)
        e=Engine(default_site())
        a=e.idx["B1"]
        def meter():
            g=DayAgg(e.A)
            kw=16*rng.gauss(1,.01)
            g.prod_min[a],g.prod_kw[a]=840,840*kw
            g.on_min[a],g.kwh[a]=840,14*kw
            return g
        for i in range(18):
            e.days[i]=meter()
        e.t=18*DAY
        m=e.mark_measure("misalignment","B1","technician")
        for day in range(19,37):
            e.t=day*DAY
            e._settle_measures(day,meter())
            self.assertFalse(e.ledger.rows)
            self.assertEqual(m["kwh"],0.)
        self.assertNotIn("limited_alignment",m)

