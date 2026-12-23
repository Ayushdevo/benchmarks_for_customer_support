import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from build_benchmark import checked_inputs
from score_predictions import main

class MutationGateTests(unittest.TestCase):
    def test_wrong_mutation_fails_even_with_permissive_accuracy_floor(self):
        case = next(c for c in checked_inputs()[-1] if c["expected"]["action"] == "deny_request")
        decision = {**case["expected"], "action":"refund", "tool_name":"issue_refund", "message":"Response"}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "predictions.json"
            path.write_text(json.dumps([{"name":case["name"],"decision":decision}]))
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(main([str(path),"--min-exact-match","0","--max-mutation-violations","0"]),1)
            self.assertEqual(json.loads(output.getvalue())["quality_gate"]["violations"],
                             ["mutation_violations_above_maximum"])
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main([str(path),"--max-mutation-violations","1"]),0)
