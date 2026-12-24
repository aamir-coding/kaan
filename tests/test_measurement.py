"""Regression tests for measurement uncertainty and repair-date evidence."""
import math
from pathlib import Path
import tempfile
import unittest

from kaan.gateway import measurement, views
from kaan.gateway.engine import Engine
from kaan.site import DAY, default_site, site_from_json, site_to_json
from sims.check_production_repairs import series, day_reading, replay
from sims.check_uncertainty import settle


class UncertaintyTests(unittest.TestCase):
    def test_variance_by_calendar_spacing(self):
        self.assertAlmostEqual(measurement.mean_variance([0,1],.5),.75)
        self.assertAlmostEqual(measurement.mean_variance([0,3],.5),.5625)
        self.assertAlmostEqual(measurement.mean_variance([0,1,3],0),1/3)
        self.assertAlmostEqual(measurement.mean_variance([0,1,3],1),1.)

    def test_effective_observations_and_se(self):
        a = [15.8]*9+[16.2]*9
        b = [15.7]*10+[16.1]*10
        d = measurement.diagnose(a,b)
        self.assertGreater(d["lag_one"],.8)
        self.assertLess(d["post_effective"],5)
        self.assertGreater(d["adjusted_se_kw"],.1)
        self.assertAlmostEqual(d["mean_drop_kw"],.1)
        self.assertIsNone(measurement.diagnose(a,b[:4]))

    def test_work_date_is_excluded_from_noise_estimate(self):
        d = measurement.diagnose([14.]*18,[13.9]*20)
        self.assertAlmostEqual(d["step_kw"],.1)
        self.assertAlmostEqual(d["adjusted_se_kw"],0)
        self.assertAlmostEqual(d["change_rms_kw"],0)
        self.assertEqual(d["lag_one"],0)
        # Engine stores the newest baseline reading first.
        d = measurement.diagnose([10.,11.,12.,13.,14.],[9.]*5)
        self.assertEqual(d["step_kw"],1.)

    def test_site_config_round_trip(self):
        cfg = site_to_json(default_site())
        a = cfg["assets"][0]
        self.assertNotIn("alignment_drift_kw",a)
        a["alignment_drift_kw"] = .04
        self.assertEqual(site_to_json(site_from_json(cfg)),cfg)
        for bad in (True,-.01,math.nan,math.inf,"0.1"):
            a["alignment_drift_kw"] = bad
            with self.assertRaises(ValueError):
                site_from_json(cfg)

    def build(self, data, drift=None):
        e = Engine(default_site())
        a = e.idx["B1"]
        e.site.assets[a].alignment_drift_kw = drift
        for i,(rate,kw) in enumerate(data[:18]):
            day_reading(e,a,i,rate,kw)
        e.t=18*DAY
        m=e.mark_measure("misalignment","B1","operator")
        return e,a,m

    @staticmethod
    def follow(e,a,data,first=19):
        for i,(rate,kw) in enumerate(data,first):
            e.t=i*DAY
            g=day_reading(e,a,i,rate,kw)
            e._settle_measures(i,g)

    def test_known_meter_shift_cannot_be_credited(self):
        records=list(series(23512,"higher",0.,.5))
        after=[(rate,kw-.10) for rate,kw in records[18:]]
        e,a,m=self.build(records,.10)
        e.site.assets[a].alignment_drift_kw = None
        self.follow(e,a,after)
        self.assertEqual(m["drift_kw"],.10)
        self.assertEqual(m["kwh"],0.)
        self.assertTrue(m["unverified_alignment"])

    def test_drift_budget_subtracted_once(self):
        records=list(series(23512,"higher",0.,.5))
        e,a,m=self.build(records,.10)
        self.follow(e,a,[(rate,kw-.15) for rate,kw in records[18:]])
        self.assertAlmostEqual(m["kwh"],.05*14*20)
        self.assertTrue(e.ledger.verify()["ok"])

    def test_larger_meter_uncertainty_cannot_switch_to_higher_credit(self):
        rates=[1.,1.5,2.5,3.]*4+[1.,3.]
        points=[(r,10+3*r,"test") for r in rates]
        after=[(r,10+3*r-(.05 if j>=18 else .11)) for j,r in enumerate([2.5,3.]*10)]
        budgets=(0.,.005,.01,.014,.02,.025,.03,.04)
        amounts=[settle(points,after,d)[0] for d in budgets]
        self.assertGreater(amounts[0],0.)
        self.assertEqual(amounts,sorted(amounts,reverse=True))
        self.assertEqual(amounts[3],0.)

    def test_configured_drift_blocks_power_only_fallback(self):
        e,a,m=self.build([(1.,15.)]*18,.02)
        self.follow(e,a,[(1.,14.)]*20)
        self.assertIn("Meter drift",views._alignment_status(m))
        self.assertEqual(e.ledger.kwh,0.)

    def test_continuing_trend_is_not_an_abrupt_repair(self):
        data=list(series(23113,"higher",0.,0.))
        data[17]=(3.,18.94)
        after=[(r,kw-(.15 if i==0 else .28)) for i,(r,kw) in enumerate(data[18:])]
        e,a,m=self.build(data)
        self.follow(e,a,after)
        self.assertEqual(m["noise_review"]["reason"],"gradual")
        self.assertEqual(m["kwh"],0.)

    def test_repeatable_change_survives_checkpoint_and_caps(self):
        data=list(series(20013,"higher",.003,.5))
        e,a,m=self.build(data)
        after=[(rate,kw*.985) for rate,kw in data[18:]]
        self.follow(e,a,after[:19])
        self.assertEqual(m["kwh"],0.)
        with tempfile.TemporaryDirectory() as folder:
            path=str(Path(folder)/"state")
            e.save_state(path)
            e = Engine.load_state(path)
        m=e.measures[0]
        self.follow(e,a,after[-1:],38)
        self.assertEqual(len(e.ledger.rows),20)
        self.assertGreater(m["kwh"],0.)
        self.assertEqual(m["noise_review"]["reason"],"supported")
        self.assertIn("distinct change",views._alignment_status(m))
        self.assertTrue(e.ledger.verify()["ok"])
        for row in e.ledger.rows:
            record=row["evidence"]["matched_trial"]
            proof=record["work_date_test"]
            self.assertGreater(proof["step_kw"],5*proof["change_rms_kw"])
            self.assertLess(record["post_effective"],record["post_count"])
            self.assertLessEqual(record["floor_kw"],min(record["gap_kw"],record["lower_drop_kw"],
                                 proof["step_margin_kw"],*record["half_drops_kw"]))
        self.follow(e,a,after[-1:],38)
        self.assertEqual(len(e.ledger.rows),20)
        self.follow(e,a,[(3.,19.1)],39)
        self.assertEqual(len(e.ledger.rows),20)

    def test_missing_work_date_support_blocks_secondary_release(self):
        data=list(series(20013,"higher",.003,.5))
        for gap in (True,False):
            e,a,m=self.build(data)
            if not gap:
                del m["continuous_pre"]  # earlier checkpoint
            self.follow(e,a,[(r,v*.985) for r,v in data[18:]],19+int(gap))
            self.assertEqual(m["noise_review"]["reason"],"gap")
            self.assertEqual(e.ledger.kwh,0.)

    def test_stress_harness_matches_gateway_order_and_amount(self):
        for seed in (20013,20014,20015):
            data=list(series(seed,"higher",.003,.5))
            _,m=replay(data,.015)
            amount,reason=settle([(r,v,"test") for r,v in data[:18]],
                                 [(r,v*.985) for r,v in data[18:]])
            self.assertAlmostEqual(amount,m["kwh"])
            self.assertEqual(reason,m["noise_review"]["reason"])

    def test_power_only_diagnostic_does_not_authorize_credit(self):
        e,a,m=self.build([(1.,15.)]*18)
        self.follow(e,a,[(1.,15.)]*20)
        result=views.ledger(e)["measures"][0]
        self.assertIn("standard error",result["measurement_note"])
        self.assertEqual(result["measurement"]["basis"],"power only")
        self.assertTrue(m["unverified_alignment"])
        self.assertEqual(e.ledger.kwh,0.)
