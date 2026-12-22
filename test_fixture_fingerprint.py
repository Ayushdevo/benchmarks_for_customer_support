import copy
import unittest
from build_benchmark import checked_inputs
from score_predictions import fixture_fingerprint,score_predictions

class FixtureFingerprintTests(unittest.TestCase):
    def test_reordering_does_not_change_fixture_identity_but_prompt_edit_does(self):
        cases=checked_inputs()[-1]
        fingerprint=fixture_fingerprint(cases)
        self.assertEqual(len(fingerprint),64)
        self.assertEqual(fingerprint,fixture_fingerprint(list(reversed(cases))))
        amended=copy.deepcopy(cases)
        amended[0]["customer"]+=" Please."
        self.assertNotEqual(fingerprint,fixture_fingerprint(amended))
        self.assertEqual(score_predictions(cases,[])["fixture_sha256"],fingerprint)
