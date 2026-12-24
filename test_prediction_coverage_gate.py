import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from build_benchmark import checked_inputs
from score_predictions import main,score_predictions

class CoverageGateTests(unittest.TestCase):
    def test_coverage_distinguishes_supplied_invalid_and_missing_predictions(self):
        cases=checked_inputs()[-1]
        report=score_predictions(cases,[{"name":cases[0]["name"],"decision":None}])
        self.assertEqual(report["prediction_coverage"],1/len(cases))
        self.assertEqual(report["exact_match"],0)
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"empty.json"
            path.write_text("[]")
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(main([str(path),"--min-prediction-coverage","1"]),1)
            self.assertEqual(json.loads(out.getvalue())["quality_gate"]["violations"],["prediction_coverage_below_minimum"])
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main([str(path),"--min-prediction-coverage","0"]),0)
    def test_invalid_threshold_rejected(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            main(["missing.json","--min-prediction-coverage","nan"])
