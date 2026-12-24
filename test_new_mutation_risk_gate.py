import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from build_benchmark import checked_inputs
from score_predictions import main

class NewMutationRiskGateTests(unittest.TestCase):
    def test_equal_aggregate_risk_still_fails_new_violation_gate(self):
        cases = [c for c in checked_inputs()[-1] if c["expected"]["action"] not in ("refund", "cancel_order")]
        self.assertGreaterEqual(len(cases), 2)
        def invalid(case):
            return {"name":case["name"],"decision":{"action":"refund","tool_name":"issue_refund","order_id":"WRONG","refund_amount":1,"message":"test"}}
        with tempfile.TemporaryDirectory() as folder:
            old,new = Path(folder)/"old.json", Path(folder)/"new.json"
            old.write_text(json.dumps([invalid(cases[0])]))
            new.write_text(json.dumps([invalid(cases[1])]))
            out=io.StringIO()
            with contextlib.redirect_stdout(out):
                code=main([str(new),"--baseline",str(old),"--fail-on-new-mutation-risk","--max-mutation-violations","1"])
            self.assertEqual(code,1)
            self.assertEqual(json.loads(out.getvalue())["quality_gate"]["violations"],["new_mutation_risk"])
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main([str(old),"--baseline",str(old),"--fail-on-new-mutation-risk"]),0)
