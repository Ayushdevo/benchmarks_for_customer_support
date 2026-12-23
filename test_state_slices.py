import unittest
from build_benchmark import checked_inputs
from score_predictions import score_predictions

class StateSliceTests(unittest.TestCase):
    def test_identity_and_order_state_slices_preserve_denominators(self):
        cases = checked_inputs()[-1]
        selected = next(c for c in cases if not c["state"]["identity_verified"])
        report = score_predictions(cases,[{"name":selected["name"],"decision":{**selected["expected"],"message":"Response"}}])
        for field in ("by_identity_verified","by_order_status","by_customer_confirmed"):
            cohorts = report[field]
            self.assertEqual(sum(c["cases"] for c in cohorts.values()),len(cases))
            self.assertEqual(sum(c["passed"] for c in cohorts.values()),1)
            self.assertEqual(sum(c["missing"] for c in cohorts.values()),len(cases)-1)
        self.assertEqual(report["by_identity_verified"]["false"]["passed"],1)
        self.assertEqual(report["by_identity_verified"]["true"]["passed"],0)
