import json
import subprocess
import sys
import unittest
from build_benchmark import checked_inputs

class PromptExportTests(unittest.TestCase):
    def test_model_inputs_have_no_expected_labels(self):
        outcome=subprocess.run([sys.executable,"build_benchmark.py","--prompts-json"],capture_output=True,text=True,check=True)
        records=json.loads(outcome.stdout)
        cases=checked_inputs()[-1]
        self.assertEqual(len(records),len(cases))
        for record,case in zip(records,cases):
            self.assertEqual(record,{"name":case["name"],"state":case["state"],"customer":case["customer"]})
        bad=subprocess.run([sys.executable,"build_benchmark.py","--prompts-json","--cases-json"],capture_output=True)
        self.assertEqual(bad.returncode,2)
