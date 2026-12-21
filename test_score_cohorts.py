import unittest
from build_benchmark import checked_inputs
from score_predictions import score_predictions

class OfflineCohortTests(unittest.TestCase):
    def test_each_group_includes_missed_predictions(self):
        cases = checked_inputs()[-1]
        one = cases[0]
        report = score_predictions(cases, [{"name": one["name"], "decision": {**one["expected"], "message": "Response"}}])
        for group_name in ("by_action", "by_reason"):
            groups = report[group_name]
            self.assertEqual(sum(group["cases"] for group in groups.values()), len(cases))
            self.assertEqual(sum(group["passed"] for group in groups.values()), 1)
            self.assertEqual(sum(group["missing"] for group in groups.values()), len(cases) - 1)
            self.assertTrue(all(0 <= group["exact_match"] <= 1 for group in groups.values()))
