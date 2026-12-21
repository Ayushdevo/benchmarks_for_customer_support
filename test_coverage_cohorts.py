import unittest
from build_benchmark import checked_inputs,coverage_summary


class CoverageCohortsTest(unittest.TestCase):
    def test_joint_coverage_totals_reconcile(self):
        report=coverage_summary(checked_inputs()[-1])
        self.assertEqual(sum(report['order_status'].values()),report['cases'])
        self.assertEqual(sum(report['identity_consent'].values()),report['cases'])
        self.assertEqual(report['identity_consent']['verified_confirmed']+report['identity_consent']['verified_unconfirmed'],report['identity_verified'])
        self.assertEqual(report['identity_consent']['verified_unconfirmed']+report['identity_consent']['unverified_unconfirmed'],report['unconfirmed'])
