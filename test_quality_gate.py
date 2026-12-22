import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from build_benchmark import checked_inputs
from score_predictions import main

class QualityGateTests(unittest.TestCase):
    def test_gate_exit_status_and_report(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"predictions.json"
            p.write_text("[]")
            out=io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main([str(p),"--min-exact-match","0.5"]),1)
            self.assertEqual(json.loads(out.getvalue())["quality_gate"]["violations"],["exact_match_below_minimum"])
            case=checked_inputs()[-1][0]
            baseline=Path(d)/"baseline.json"
            baseline.write_text(json.dumps([{"name":case["name"],"decision":{**case["expected"],"message":"Response"}}]))
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main([str(p),"--baseline",str(baseline),"--fail-on-regression"]),1)
                self.assertEqual(main([str(p),"--min-exact-match","0"]),0)
