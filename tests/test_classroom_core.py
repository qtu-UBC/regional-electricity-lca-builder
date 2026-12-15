"""Synthetic teaching model and aggregate class report: no licensed data required."""
import json
import unittest

from classroom_core import (
    ACTIVITIES, ELIGIBLE_UPSTREAM, REPORT_FORMAT,
    instructor_template, make_instructor_report, parse_instructor_report,
    percent_change, to_json, toy_comparison,
)


class ClassroomCoreTests(unittest.TestCase):
    def test_default_foreground_only_does_not_relink_background(self):
        result = toy_comparison()
        self.assertAlmostEqual(result.totals["baseline"], 60.0)
        self.assertAlmostEqual(result.totals["foreground_only"], 49.0)
        self.assertAlmostEqual(result.totals["selective_background"], 49.0)
        self.assertEqual(result.rows[1]["Selected-upstream provider"], "Original")
        self.assertEqual(result.rows[-1]["Selected-upstream provider"], "Original")

    def test_explicit_selection_changes_only_eligible_processes(self):
        result = toy_comparison(selected_upstream=["hydrogen"])
        self.assertAlmostEqual(result.totals["selective_background"], 42.4)
        self.assertEqual(result.rows[1]["Selected-upstream provider"], "Custom")
        self.assertEqual(result.rows[2]["Selected-upstream provider"], "Original")
        self.assertEqual(result.rows[3]["Selected-upstream provider"], "Original")
        self.assertIn("outside", result.rows[3]["Decision"])

    def test_all_eligible_upstream_selected(self):
        result = toy_comparison(selected_upstream=list(ELIGIBLE_UPSTREAM))
        self.assertAlmostEqual(result.totals["selective_background"], 40.2)
        self.assertEqual(sum(a["electricity_kwh"] for a in ACTIVITIES), 200.0)

    def test_no_changes_when_intensities_are_equal(self):
        result = toy_comparison(0.10, 0.10, list(ELIGIBLE_UPSTREAM))
        self.assertEqual(len(set(result.totals.values())), 1)

    def test_toy_rejects_ineligible_or_invalid_values(self):
        for selected in (["chemicals"], ["hydrogen", "hydrogen"], ["unknown"]):
            with self.subTest(selected=selected), self.assertRaises(ValueError):
                toy_comparison(selected_upstream=selected)
        for ci in (-1.0, float("nan"), float("inf"), "0.1", True):
            with self.subTest(ci=ci), self.assertRaises(ValueError):
                toy_comparison(baseline_ci=ci)

    def test_percent_change(self):
        self.assertAlmostEqual(percent_change(10, 9), -10.0)
        self.assertIsNone(percent_change(0, 10))

    def valid_report(self):
        return {
            "title": "Synthetic test data (not LCIA)",
            "functional_unit": "1 hypothetical SAF unit",
            "impact_category": "Climate change",
            "impact_unit": "kg CO2-eq",
            "lcia_method": "Synthetic test method",
            "database": "Synthetic data only",
            "prepared_by": "Automated test",
            "calculation_date": "2026-12-14",
            "model_boundary": "Synthetic graph",
            "limitations": "Nothing is verified by openLCA.",
            "results": {"baseline": 60.0, "foreground_only": 49.0, "selective_background": 42.4},
            "changed_processes": ["Synthetic local hydrogen electricity input"],
        }

    def test_report_round_trip(self):
        report = make_instructor_report(**self.valid_report())
        restored = parse_instructor_report(to_json(report).encode("utf-8"))
        self.assertEqual(restored["results"], report["results"])
        self.assertEqual(restored["format"], REPORT_FORMAT)
        self.assertIn("not independently", restored["evidence_notice"])

    def test_report_rejects_missing_comparisons_and_nonnumeric_values(self):
        d = self.valid_report()
        del d["results"]["foreground_only"]
        with self.assertRaises(ValueError):
            make_instructor_report(**d)
        d = self.valid_report()
        d["results"]["baseline"] = float("inf")
        with self.assertRaises(ValueError):
            make_instructor_report(**d)

    def test_report_rejects_large_and_invalid_file(self):
        with self.assertRaises(ValueError):
            parse_instructor_report(b"x" * 65537)
        with self.assertRaises(ValueError):
            parse_instructor_report(b"{invalid}")
        template = instructor_template()
        self.assertIsNone(template["results"]["baseline"])
        with self.assertRaises(ValueError):
            parse_instructor_report(json.dumps(template).encode())


if __name__ == "__main__":
    unittest.main()
