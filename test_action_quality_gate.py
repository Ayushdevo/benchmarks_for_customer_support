import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from build_benchmark import checked_inputs
from score_predictions import main

class ActionGateTests(unittest.TestCase):
    def test_gate_does_not_let_aggregate_accuracy_hide_action_failure(self):
        cases=checked_inputs()[-1]
        target=cases[0]["expected"]["action"]
        predictions=[{"name":c["name"],"decision":{**c["expected"],"message":"Reply"}} for c in cases if c["expected"]["action"]!=target]
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"predictions.json"
            path.write_text(json.dumps(predictions))
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(main([str(path),"--min-exact-match","0","--min-action-exact-match",target+"=1"]),1)
            report=json.loads(out.getvalue())
            self.assertGreater(report["exact_match"],0)
            self.assertEqual(report["quality_gate"]["violations"],["action_exact_match_below_minimum:"+target])
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main([str(path),"--min-action-exact-match",target+"=0"]),0)
            for bad in ("unknown=1",target+"=nan",target+"=2"):
                with contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):
                    main([str(path),"--min-action-exact-match",bad])
