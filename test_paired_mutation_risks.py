import unittest
from build_benchmark import checked_inputs
from score_predictions import compare_predictions

class PairedMutationRiskTests(unittest.TestCase):
    def test_new_mutation_risk_on_already_failed_case(self):
        case = next(c for c in checked_inputs()[-1] if c["expected"]["action"] == "deny_request")
        name = case["name"]
        before = [{"name":name,"decision":{**case["expected"],"message":""}}]
        after = [{"name":name,"decision":{**case["expected"],"action":"refund","tool_name":"issue_refund","message":""}}]
        result = compare_predictions([case], before, after)
        self.assertEqual(result["both_fail"],1)
        self.assertEqual(result["regressed"],[])
        self.assertEqual(result["new_mutation_risks"],[{"name":name,"violations":["unexpected_mutation"]}])
        self.assertEqual(compare_predictions([case],after,before)["resolved_mutation_risks"],
                         result["new_mutation_risks"])
