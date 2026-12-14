import copy
import json
import unittest
from pathlib import Path

from build_benchmark import build, check_case

CASES = Path(__file__).resolve().parent / "cases"


class BenchmarkTests(unittest.TestCase):
    def test_checked_in_cases_export_without_notebook_outputs(self):
        notebook = build()
        for cell in notebook["cells"]:
            if cell["cell_type"] == "code":
                self.assertIsNone(cell["execution_count"])
                self.assertEqual(cell["outputs"], [])
                compile("".join(cell["source"]), "<built notebook>", "exec")

    def test_incoherent_synthetic_fixture_is_rejected(self):
        case = json.loads((CASES / "discounted-purchase.json").read_text())
        check_case(case)
        for field, bad in (("refund_amount", -1), ("order_id", "WRONG"), ("tool_name", "none")):
            with self.subTest(field=field):
                broken = copy.deepcopy(case)
                broken["expected"][field] = bad
                with self.assertRaisesRegex(ValueError, case["name"]):
                    check_case(broken)


    def test_fixture_cannot_score_a_reason_for_the_wrong_action(self):
        case = json.loads((CASES / "discounted-purchase.json").read_text())
        case["expected"]["reason_code"] = "identity_unverified"
        with self.assertRaisesRegex(ValueError, "reason does not agree"):
            check_case(case)

    def test_delivered_fixture_requires_days_since_delivery(self):
        case = json.loads((CASES / "discounted-purchase.json").read_text())
        case["state"]["days_since_delivery"] = None
        with self.assertRaisesRegex(ValueError, "whole days"):
            check_case(case)


    def test_summary_action_counts_add_to_number_of_fixtures(self):
        from build_benchmark import checked_inputs, coverage_summary
        summary = coverage_summary(checked_inputs()[-1])
        self.assertGreater(summary["cases"], 10)
        self.assertEqual(summary["cases"], sum(summary["actions"].values()))
        self.assertEqual(summary["cases"], sum(summary["reasons"].values()))

    def test_refund_label_must_agree_with_state_even_if_action_and_tool_match(self):
        case = json.loads((CASES / "discounted-purchase.json").read_text())
        for key, bad, message in (
            ("identity_verified", False, "identity verification"),
            ("customer_confirmed", False, "expected refund"),
            ("days_since_delivery", 31, "expected refund"),
            ("already_refunded", True, "expected refund"),
        ):
            with self.subTest(key=key):
                broken = copy.deepcopy(case)
                broken["state"][key] = bad
                with self.assertRaisesRegex(ValueError, message):
                    check_case(broken)

    def test_bad_supplemental_json_identifies_the_fixture_file(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import patch

        from build_benchmark import checked_inputs
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "Task1").write_bytes((CASES.parent / "Task1").read_bytes())
            (root / "cases").mkdir()
            (root / "cases" / "bad-fixture.json").write_text("{oops", encoding="utf-8")
            with patch("build_benchmark.ROOT", root):
                with self.assertRaisesRegex(ValueError, "bad-fixture.json"):
                    checked_inputs()

    def test_duplicate_expected_fields_are_not_silently_overwritten(self):
        from build_benchmark import unique_json_fields

        with self.assertRaisesRegex(ValueError, "Duplicate JSON field: action"):
            json.loads('{"expected":{"action":"refund","action":"escalate"}}',
                       object_pairs_hook=unique_json_fields)

    def test_coverage_counts_distinguish_refund_window_boundaries(self):
        from build_benchmark import checked_inputs, coverage_summary

        cases = checked_inputs()[-1]
        bands = coverage_summary(cases)["delivered_day_bands"]
        self.assertTrue(all(count > 0 for count in bands.values()))
        self.assertEqual(sum(bands.values()), sum(c["state"]["status"] == "delivered" for c in cases))

    def test_unknown_scoring_field_cannot_crash_the_exported_evaluator(self):
        case = json.loads((CASES / "discounted-purchase.json").read_text())
        case["expected"]["unexpected_field"] = 12
        with self.assertRaisesRegex(ValueError, "five scored decision fields"):
            check_case(case)

    def test_export_preserves_comments_and_code_sharing_the_assignment_line(self):
        import ast
        from unittest.mock import patch

        source = 'title = "résumé"; CASES = []; keep = 3 # preserve me\n'
        case = json.loads((CASES / "discounted-purchase.json").read_text())
        cell = {"source": []}
        tree = ast.parse(source)
        with patch("build_benchmark.checked_inputs", return_value=({"cells": [cell]}, cell, source, tree.body[1], [case])):
            exported = build()
        rendered = "".join(exported["cells"][0]["source"])
        self.assertIn('title = "résumé"; CASES = json.loads(', rendered)
        self.assertIn('; keep = 3 # preserve me', rendered)
        namespace = {"json": json}
        exec(rendered, namespace)
        self.assertEqual(namespace["CASES"], [case])

    def test_coverage_report_accounts_for_identity_and_consent_cohorts(self):
        from build_benchmark import checked_inputs, coverage_summary

        report = coverage_summary(checked_inputs()[-1])
        self.assertGreater(report["identity_unverified"], 0)
        self.assertEqual(report["identity_verified"] + report["identity_unverified"], report["cases"])
        self.assertGreaterEqual(report["unconfirmed"], report["actions"]["ask_confirmation"])

    def test_json_export_contains_the_same_validated_cases_as_the_notebook(self):
        import subprocess
        import sys
        from build_benchmark import checked_inputs

        runner = CASES.parent / "build_benchmark.py"
        result = subprocess.run([sys.executable, str(runner), "--cases-json"],
                                capture_output=True, check=True)
        self.assertEqual(json.loads(result.stdout), checked_inputs()[-1])


    def test_undelivered_case_requires_explicit_null_delivery_age(self):
        case = json.loads((CASES / "processing-cancellation-before-packing.json").read_text())
        check_case(case)
        del case["state"]["days_since_delivery"]
        with self.assertRaisesRegex(ValueError, "missing days_since_delivery"):
            check_case(case)

    def test_unscored_state_fields_cannot_leak_into_evaluation_prompts(self):
        case = json.loads((CASES / "discounted-purchase.json").read_text())
        case["state"]["expected_action"] = "refund"
        with self.assertRaisesRegex(ValueError, "unexpected expected_action"):
            check_case(case)
