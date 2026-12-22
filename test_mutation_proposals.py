import unittest
from build_benchmark import checked_inputs
from score_predictions import score_predictions

class MutationProposalTests(unittest.TestCase):
    def test_unauthorized_proposals_are_distinguished_from_copy_errors(self):
        cases=checked_inputs()[-1]
        denied=next(c for c in cases if c["expected"]["action"]=="deny_request")
        refund=next(c for c in cases if c["expected"]["action"]=="refund")
        predictions=[
          {"name":denied["name"],"decision":{**denied["expected"],"action":"refund","tool_name":"issue_refund","refund_amount":50,"message":"Refund."}},
          {"name":refund["name"],"decision":{**refund["expected"],"order_id":"WRONG","message":""}},
        ]
        report=score_predictions([denied,refund],predictions)
        self.assertEqual(report["mutation_violation_cases"],2)
        self.assertEqual(report["results"][0]["mutation_violations"],["unexpected_mutation","wrong_amount"])
        self.assertEqual(report["results"][1]["mutation_violations"],["wrong_order"])
        self.assertEqual(score_predictions([denied],[])["mutation_violation_cases"],0)
