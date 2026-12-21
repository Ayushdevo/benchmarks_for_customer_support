import json
import unittest
from build_benchmark import checked_inputs
from score_predictions import score_predictions

class OfflineScoringTests(unittest.TestCase):
    def setUp(self):
        self.cases = checked_inputs()[-1][:2]
        self.predictions = [{"name": case["name"], "decision": {**case["expected"], "message": "I can help."}} for case in self.cases]

    def test_exact_matches_and_missing_predictions_share_the_full_denominator(self):
        self.assertEqual(score_predictions(self.cases, self.predictions)["exact_match"], 1)
        report = score_predictions(self.cases, self.predictions[:1])
        self.assertEqual(report["exact_match"], 0.5)
        self.assertEqual(report["results"][1]["status"], "missing")

    def test_malformed_values_and_blank_messages_are_errors(self):
        self.predictions[1]["decision"].update(refund_amount=False, message=" ")
        report = score_predictions(self.cases, self.predictions)
        self.assertEqual(report["results"][1]["failed_checks"], ["refund_amount", "message"])
        self.assertEqual(report["field_correct"]["refund_amount"], 1)

    def test_duplicate_or_unknown_names_cannot_change_denominator(self):
        for records in ([self.predictions[0]] * 2, [{"name": "unknown", "decision": None}]):
            with self.assertRaises(ValueError):
                score_predictions(self.cases, records)
