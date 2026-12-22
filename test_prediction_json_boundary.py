import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from score_predictions import main

class PredictionJsonTests(unittest.TestCase):
    def test_nonfinite_numbers_and_deep_json_are_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"predictions.json"
            for data in ('[{"name":"case","decision":{"refund_amount":1e999}}]', '['*1500+'0'+']'*1500):
                p.write_text(data)
                with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as err:
                    main([str(p)])
                self.assertEqual(err.exception.code,2)
