"""Production-linked repair evidence must be independent of the work order."""
from pathlib import Path
import tempfile
import unittest

import numpy as np

from kaan.gateway import repair_matching as matching, views
from kaan.gateway.engine import Engine
from kaan.site import DAY, PROD, default_site
from sims.check_production_repairs import series, day_reading, replay


class ProductionRepairTests(unittest.TestCase):
    def setUp(self):
        self.data = list(series(23456, "higher", .0003, .5))
        self.e = Engine(default_site())
        self.a = self.e.idx["B1"]
        for d, (rate, kw) in enumerate(self.data[:18]):
            day_reading(self.e, self.a, d, rate, kw)
        self.e.t = 18*DAY

    def start(self):
        self.m = self.e.mark_measure("misalignment", "B1", "operator")
        return self.m

    def step(self, n, **options):
        rate, kw = self.data[18+n%20]
        day = 19+n
        self.e.t = day*DAY
        rate = options.pop("rate", rate)
        kw = options.pop("kw", kw*.99)
        g = day_reading(self.e, self.a, day, rate, kw, **options)
        g.cost[self.a] = (6+n%3)*g.kwh[self.a]
        self.e._settle_measures(day, g)
        return g

    def restore(self):
        with tempfile.TemporaryDirectory() as folder:
            path = str(Path(folder)/"state")
            self.e.save_state(path)
            self.e = Engine.load_state(path)
            self.m = self.e.measures[0]

    def test_real_minutes_and_counters(self):
        engine = Engine(default_site())
        load = np.zeros((60,engine.A))
        load[:,self.a] = 15.
        for t in range(0, DAY, 60):
            engine.ingest_energy_block(t,load)
            count = sum(engine.site.week_mode[t:t+60] == PROD)
            engine.ingest_production(t, 2*int(count))
        self.assertEqual(matching.point(engine.days[0], self.a), (2.,15.,"L1"))

    def test_posting_waits_for_complete_replication_and_preserves_money(self):
        self.start()
        for n in range(19):
            self.step(n)
        self.assertIn("19 of 20", views._alignment_status(self.m))
        self.assertEqual(self.m["kwh"],0.)
        self.restore()
        g = self.step(19)
        self.assertIn("Verified at repeated",views._alignment_status(self.m))
        self.assertEqual(len(self.e.ledger.rows),20)
        for i,r in enumerate(self.e.ledger.rows):
            proof = r["evidence"]["matched_trial"]
            self.assertEqual(proof["line"],"L1")
            self.assertEqual(proof["day"],19+i)
            self.assertEqual(r["t_start"],(19+i)*DAY)
            self.assertEqual(r["minutes"],840)
            # Ledger stores kW to six decimals and kWh to nine.
            self.assertEqual(r["kw_metered"],round(r["kwh_saved"]/14,6))
            self.assertAlmostEqual(r["kwh_saved"],14*min(proof["floor_kw"],proof["max_kw"]),delta=5.01e-10)
            self.assertAlmostEqual(r["rupees_saved"],(6+i%3)*r["kwh_saved"],delta=5.05e-7)
            self.assertLessEqual(r["kwh_saved"]/14-4e-11,min(proof["floor_kw"],proof["max_kw"]))
        self.restore()
        self.e._settle_measures(38,g)
        self.assertEqual(len(self.e.ledger.rows),20)
        self.step(20)
        self.assertEqual(len(self.e.ledger.rows),21)
        self.assertTrue(self.e.ledger.verify()["ok"])

    def test_falling_output_cannot_verify_ineffective_repair(self):
        e,m = replay(list(series(23888,"lower",.01,.5)),0.)
        self.assertEqual(m["kwh"],0.)
        self.assertTrue(m["unverified_alignment"])
        self.assertEqual(len(e.ledger.rows),0)

    def test_high_output_no_raw_drop_and_no_synthetic_reference(self):
        _,m = replay(self.data,.005)
        self.assertNotIn("alignment_reference",m)
        self.assertGreater(min(m["post"]),m["pre"])
        self.assertGreater(m["kwh"],0.)
        self.assertLessEqual(m["kwh"],.005*14*sum(kw for _,kw in self.data[18:]))

    def test_duplicate_or_incomplete_baseline_excluded(self):
        self.e.ingest_production(6*60,60)
        self.e.days[1].prod_min[self.a] -= 1
        self.e.days[2].matched_minutes -= 1
        self.e.days[3].incomplete.add(self.a)
        self.assertEqual(self.start()["load_fit"]["n"],14)

    def test_partial_sensitive_history_cannot_bypass_verification(self):
        for d in range(6):
            self.e.days[d].match_invalid = True
        self.assertTrue(self.start()["load_baseline_insufficient"])
        for n in range(20):
            self.step(n,rate=1.,kw=12.5)
        self.assertEqual(self.m["kwh"],0.)

    def test_old_checkpoint_without_matches_uses_power_only(self):
        for g in self.e.days.values():
            del g.match_invalid, g.matched_hours, g.matched_minutes
        self.assertNotIn("load_fit",self.start())
        self.assertNotIn("load_baseline_insufficient",self.m)

    def test_missing_counters_do_not_fall_back_after_fit(self):
        self.start()
        self.step(0,omit=True)
        self.assertIn("withheld",views._alignment_status(self.m))
        for n in range(1,26):
            self.step(n)
        self.assertTrue(self.m["unverified_alignment"])
        self.assertEqual(self.m["kwh"],0.)

    def test_wrong_line_blocks_verification(self):
        self.start()
        for n in range(20):
            self.step(n,line="L2" if n==12 else "L1")
        self.assertEqual(len(self.e.ledger.rows),0)
        self.assertEqual(self.m["unmatched_days"],1)

    def test_repeated_levels_must_span_both_halves(self):
        self.start()
        for n in range(20):
            r = 1. if n<10 else 1.5
            self.step(n,rate=r,kw=(10+3*r)*.99)
        self.assertTrue(self.m["unverified_alignment"])
        self.assertEqual(self.m["kwh"],0.)

    def test_overlap_blocks_extra_releases(self):
        self.start()
        other = self.e.mark_measure("misalignment","B1","second")
        for n in range(20):
            self.step(n)
        self.assertTrue(self.m["load_overlap"])
        self.assertTrue(other["load_overlap"])
        self.assertEqual(self.e.ledger.kwh,0.)

    def test_cannot_keep_crediting_on_rebound_or_uncovered_output(self):
        self.start()
        for n in range(20):
            self.step(n)
        before = self.m["kwh"]
        self.assertGreater(before,0.)
        self.step(20,rate=.5,kw=8.)
        self.step(21,rate=1.5,kw=12.)
        self.step(22,rate=3.,kw=19.5)
        self.step(23,rate=3.,kw=18.8)
        self.assertGreater(self.m["matched_debit_kwh"],0)
        self.assertEqual(self.m["kwh"],before)

    def test_output_independent_motor_uses_prior_verifier(self):
        e,m = replay([(rate,16.) for rate,kw in self.data],.05)
        self.assertNotIn("load_fit",m)
        self.assertGreater(e.ledger.kwh,0.)

    def test_out_of_range_work_never_paid(self):
        e,m = replay(list(series(23112,"out_of_range",.0003,.5)),.01)
        self.assertEqual(m["unmatched_days"],20)
        self.assertEqual(e.ledger.kwh,0.)
