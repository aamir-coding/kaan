"""Timing, independent chronological checks and deferred settlements."""
from pathlib import Path
import tempfile
import unittest
from kaan.gateway import repair_history as history, views
from kaan.gateway.engine import Engine
from kaan.site import DAY
from sims.check_repair_history import history as readings, start, step, replay
from sims.check_uncertainty import settle, inputs, SEED


class RepairHistoryTests(unittest.TestCase):
    def setUp(self):
        self.pre,self.post = readings(31000,0.)
        self.e,self.a,self.m=start(self.pre)

    def apply(self,first=0,last=120,drop=.015):
        for i in range(first,last):
            r,kw=self.post[i]
            step(self.e,self.a,121+i,r,kw*(1-drop))

    def test_prior_false_settlement_is_withheld(self):
        # An unchanged motor drifted across the maintenance date.
        for rho,duty,sd,effect,_,_,_,a,b,x,y in inputs(SEED):
            if rho==.95 and duty=="low" and not effect:
                points=[(float(r),float(k),"test") for r,k in zip(a,x[6455])]
                follow=[(float(r),float(k)) for r,k in zip(b,y[6455])]
                amount,reason=settle(points,follow)
                self.assertEqual(amount,0.)
                self.assertEqual(reason,"persistent")
                return
        self.fail("missing stress input")

    def test_nonpositive_prediction_cannot_authorize_fractional_comparison(self):
        from kaan.gateway.measurement import review
        points = [(r,10.+r,"test") for r in (1.,2.)*8]
        m = dict(load_fit=dict(points=points,center=1.5,mean_kw=.5,slope=1.,lo=1.),
                 load_samples=[dict(day=i,rate=2.,loaded_kw=1.) for i in range(1,21)],
                 day0=0,continuous_pre=True)
        self.assertIsNone(review(m,{2.:{}},True))
        self.assertEqual(m["noise_review"]["reason"],"invalid_prediction")

    def test_calendar_variance_matches_covariance_matrix(self):
        w=[.1,.3,0.,.6]
        for rho in (0.,.5,.95):
            expected=sum(x*y*rho**abs(i-j) for i,x in enumerate(w)
                         for j,y in enumerate(w))
            self.assertAlmostEqual(history.weighted_variance(w,rho),expected)

    def test_no_credit_before_day_120_and_restart(self):
        self.apply(last=119)
        self.assertEqual(self.e.ledger.kwh,0.)
        self.assertIn("119 of 120",views._alignment_status(self.m))
        with tempfile.TemporaryDirectory() as folder:
            path=str(Path(folder)/"state")
            self.e.save_state(path)
            self.e=Engine.load_state(path)
            self.m=self.e.measures[0]
        self.apply(119)
        amount=self.e.ledger.kwh
        self.assertGreater(amount,0.)
        self.assertLess(amount,14*.015*sum(kw for _,kw in self.post))
        self.assertIn("six production blocks",views._alignment_status(self.m))
        self.assertTrue(self.e.ledger.verify()["ok"])
        self.apply(119)
        step(self.e,self.a,241,3.,15.)
        self.assertEqual(self.e.ledger.kwh,amount)
        self.assertAlmostEqual(amount,self.m["kwh"],places=6)

    def test_cap_accounts_for_adverse_days_and_tariffs(self):
        self.apply()
        proof=self.m["history_evidence"]
        self.assertEqual(len(proof["block_drops_kw"]),6)
        self.assertLessEqual(self.m["kwh"],120*14*proof["limit_kw"]+1e-7)
        self.assertAlmostEqual(self.m["rupees"],8*self.m["kwh"])
        self.assertLess(len(self.e.ledger.rows),120)
        self.assertGreater(len(self.e.ledger.rows),0)
        for r in self.e.ledger.rows:
            ev=r["evidence"]
            self.assertLessEqual(r["kw_metered"],ev["baseline_kw"]-ev["loaded_kw"]+1e-6)
            self.assertEqual(ev["confirmed_day"],240)
            self.assertEqual(r["minutes"],840)

    def test_earlier_payment_cannot_be_paid_twice(self):
        self.apply(last=20,drop=.15)
        self.assertGreater(self.m["kwh"],0.)
        self.assertNotIn("history_before",self.m)
        self.apply(first=20,drop=.15)
        self.assertNotIn("history_evidence",self.m)
        self.assertEqual(len(self.e.ledger.rows),120)

    def test_early_payment_not_required_for_small_repair(self):
        pre,post=readings(31000,.5)
        row=replay(pre,post,.015)
        self.assertEqual(row["day20_kwh"],0.)
        self.assertGreater(row["credit_kwh"],0.)

    def test_persistent_noise_has_no_deferred_release(self):
        pre,post=readings(31000,.95)
        self.assertEqual(replay(pre,post,0.)["credit_kwh"],0.)
        self.assertEqual(replay(pre,post,.005)["deferred"],0)

    def test_gap_after_day_twenty_blocks_release(self):
        self.apply(last=30)
        self.assertTrue(self.m["history_pending"])
        g=self.e.days[150]
        g.incomplete.add(self.a)
        self.e._settle_measures(151,g)
        self.apply(first=31)
        self.assertTrue(self.m["unverified_alignment"])
        self.assertEqual(self.e.ledger.kwh,0.)

    def test_no_imputation_of_missing_baseline(self):
        e,a,m=start(self.pre[1:])
        self.assertNotIn("history_before",m)

    def test_overlap_blocks_later_payment(self):
        self.apply(last=30)
        self.e.measures.append(dict(self.m,unverified_alignment=True))
        self.apply(first=30)
        self.assertEqual(self.e.ledger.kwh,0.)

    def test_unknown_rate_cannot_supply_evidence(self):
        self.post[74]=(2.,15.8)
        self.apply()
        self.assertEqual(self.e.ledger.kwh,0.)

    def test_drift_budget_applies_to_long_review(self):
        self.m["drift_kw"]=.30
        self.apply()
        self.assertEqual(self.e.ledger.kwh,0.)

    def test_changed_hours_invalidate_day_average_contrast(self):
        self.apply(last=119)
        self.m["load_samples"][22]["minutes"]=720
        self.apply(first=119)
        self.assertEqual(self.e.ledger.kwh,0.)
