import unittest
from build_benchmark import checked_inputs
from score_predictions import compare_predictions

class PairedComparisonTests(unittest.TestCase):
    def test_equal_aggregate_scores_can_hide_a_regression(self):
        cases = checked_inputs()[-1][:4]
        def prediction(i):
            case = cases[i]
            return {"name": case["name"], "decision": {**case["expected"], "message": "Response"}}
        result = compare_predictions(cases, [prediction(0), prediction(1)], [prediction(0), prediction(2)])
        self.assertEqual(result["baseline_exact_match"], result["candidate_exact_match"])
        self.assertEqual(result["improved"], [cases[2]["name"]])
        self.assertEqual(result["regressed"], [cases[1]["name"]])
        self.assertEqual(result["both_pass"], 1)
        self.assertEqual(result["both_fail"], 1)
