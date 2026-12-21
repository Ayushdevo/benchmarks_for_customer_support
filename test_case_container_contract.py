import json
import unittest
from pathlib import Path
from build_benchmark import check_case


class CaseContainerContractTest(unittest.TestCase):
    def test_fixture_metadata_and_identity_are_unambiguous(self):
        case=json.loads(Path('cases/discounted-purchase.json').read_text())
        check_case(case)
        for bad in ({**case,'unused':'label'}, {**case,'name':' '+case['name']}):
            with self.assertRaises(ValueError):
                check_case(bad)
        case['state']['order_id']+=' '
        case['expected']['order_id']=case['state']['order_id']
        with self.assertRaisesRegex(ValueError,'surrounding whitespace'):
            check_case(case)
