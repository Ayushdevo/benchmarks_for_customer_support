import json
import unittest
from pathlib import Path
from build_benchmark import check_case


class RefundedStateContractTest(unittest.TestCase):
    def test_undelivered_orders_cannot_have_previous_refunds(self):
        case=json.loads(Path('cases/processing-cancellation-before-packing.json').read_text())
        case['state']['already_refunded']=True
        with self.assertRaisesRegex(ValueError,'previously refunded'):
            check_case(case)
