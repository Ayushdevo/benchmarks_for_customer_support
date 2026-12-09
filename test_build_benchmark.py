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
