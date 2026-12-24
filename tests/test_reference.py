import unittest
from copy import deepcopy
from tempfile import TemporaryDirectory
from pathlib import Path

from sims.check_reference import EXAMPLES, observations, plan_for
from tools.review_reference import load_review, review


class ReferenceTests(unittest.TestCase):
    def setUp(self):
        self.plan = plan_for(.001)
        self.rows = observations(self.plan, .005, "test")

    def test_small_repair_read_only(self):
        result = review(self.plan, self.rows[::-1])
        self.assertEqual(result["status"], "supported")
        self.assertFalse(result["ledger_write"])
        self.assertNotIn("kwh_saved", result)
        for level, truth in (("A", .065), ("B", .095)):
            self.assertTrue(0 < result["lower_margin_kw"][level] <= truth)

    def test_extreme_in_budget_drift_alone(self):
        for r in self.rows:
            point = self.plan["points"][r["point"]]
            signed = 1 if r["date"] < self.plan["work_start"] else -1
            r["kw"] = point["kw_per_fraction"] + signed*(point["meter_kw"] + point["duty_kw"])
        self.assertEqual(review(self.plan, self.rows)["status"], "inconclusive")

    def test_one_point_insufficient(self):
        for r in self.rows:
            if r["point"] == "B":
                r["kw"] = 19.
        self.assertEqual(review(self.plan, self.rows)["status"], "inconclusive")

    def test_no_silent_rejection_of_weak_repeat(self):
        self.rows[0]["kw"] = 12.96
        with self.assertRaisesRegex(ValueError, "scatter"):
            review(self.plan, self.rows)

    def test_measured_shift_rejected(self):
        data = observations(self.plan, 0., "test", .005)
        with self.assertRaisesRegex(ValueError, "shaft load"):
            review(self.plan, data)

    def test_identical_observations_when_load_change_hidden(self):
        # The limitation is deliberate. An untrustworthy shaft signal defeats attribution.
        disguised = observations(self.plan, 0., "test", .005, hidden=True)
        self.assertEqual(disguised, self.rows)

    def test_schedule_integrity(self):
        for rows in (self.rows[:-1], self.rows + [self.rows[0]], self.rows[2:]):
            with self.assertRaises(ValueError):
                review(self.plan, rows)
        for key, value in (("date", "2026-12-10"), ("date", "2026-11-01"),
                           ("session", "run-7"), ("session", "different")):
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                review(self.plan, [dict(self.rows[0], **{key: value}), *self.rows[1:]])

    def test_instrument_and_work_order_integrity(self):
        for k in ("order", "reference", "asset", "calibration", "shaft_meter", "protocol", "point"):
            with self.subTest(field=k), self.assertRaises(ValueError):
                review(self.plan, [dict(self.rows[0], **{k: "other"}), *self.rows[1:]])

    def test_invalid_plan(self):
        for k, value in (("site_meter", "ref-1"), ("controlled", "yes"), ("bound_source", ""),
                         ("work_end", "2026-12-08"), ("shaft_meter", "SITE-1")):
            with self.subTest(field=k), self.assertRaises(ValueError):
                review(dict(self.plan, **{k: value}), self.rows)
        for k, value in (("meter_kw", 0), ("duty_kw", float("nan")), ("rate", 3),
                         ("rpm_tol", -1), ("shaft_error_fraction", 1), ("residual_kw", 0)):
            plan = deepcopy(self.plan)
            plan["points"]["A"][k] = value
            with self.subTest(field=k), self.assertRaises(ValueError):
                review(plan, self.rows)

    def test_invalid_readings(self):
        for k, value in (("kw", "nan"), ("kw", "inf"), ("kw", "-1"), ("kw", None),
                         ("temperature_c", 53), ("rpm", 1483), ("rate", 1.01),
                         ("torque_nm", 62), ("torque_nm", False)):
            with self.subTest(field=k), self.assertRaises(ValueError):
                review(self.plan, [dict(self.rows[0], **{k: value}), *self.rows[1:]])

    def test_files_and_headers(self):
        plan = EXAMPLES / "example_plan.json"
        data = EXAMPLES / "example_readings.csv"
        self.assertEqual(load_review(plan, data)["status"], "supported")
        with self.assertRaises(ValueError):
            load_review(plan, EXAMPLES / "blank.csv")
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.csv"
            path.write_text(data.read_text().replace("kw", "rpm", 1))
            with self.assertRaises(ValueError):
                load_review(plan, path)
            path.write_text('{"asset":"a","asset":"b"}')
            with self.assertRaisesRegex(ValueError, "duplicate"):
                load_review(path, data)
