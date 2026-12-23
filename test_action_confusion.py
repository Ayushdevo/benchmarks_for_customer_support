import unittest
from build_benchmark import checked_inputs
from score_predictions import score_predictions

class ActionConfusionTests(unittest.TestCase):
    def test_all_fixture_rows_are_counted_without_inventing_actions(self):
        cases = checked_inputs()[-1]
        a,b,c = cases[:3]
        predictions = [{"name":a["name"],"decision":{"action":"refund"}},
                       {"name":b["name"],"decision":{"action":["refund"]}}]
        confusion = score_predictions(cases,predictions)["action_confusion"]
        self.assertEqual(sum(sum(row.values()) for row in confusion.values()),len(cases))
        self.assertEqual(confusion[a["expected"]["action"]]["refund"],1)
        self.assertEqual(confusion[b["expected"]["action"]]["invalid"],1)
        self.assertEqual(sum(row["missing"] for row in confusion.values()),len(cases)-2)
        self.assertGreater(confusion[c["expected"]["action"]]["missing"],0)
