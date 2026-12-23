import json
import unittest
from pathlib import Path

from checker import check, sentences


class GroundingTests(unittest.TestCase):
    def test_examples(self):
        cases = json.loads(Path(__file__).with_name("examples.json").read_text(encoding="utf-8"))
        for case in cases:
            with self.subTest(case=case["name"]):
                verdicts = check(case["reference"], case["answer"])
                self.assertEqual([v.verdict for v in verdicts], case["expected"])
                self.assertTrue(all(0 <= v.coverage <= 1 for v in verdicts))
                self.assertTrue(all(v.evidence in case["reference"] for v in verdicts if v.evidence))

    def test_negation_is_not_supported(self):
        result = check("Refunds are not available for gift cards.", "Refunds are available for gift cards.")[0]
        self.assertEqual(result.verdict, "unsupported")
        self.assertIn("polarity", result.reason)

    def test_conditions_not_dropped(self):
        result = check("Returns are available only within 30 days.", "Returns are available within 30 days.")[0]
        self.assertEqual(result.verdict, "partial")

    def test_word_order_can_change_meaning(self):
        result = check("Customers pay merchants.", "Merchants pay customers.")[0]
        self.assertNotEqual(result.verdict, "supported")

    def test_preposition_can_change_meaning(self):
        result = check("Travel to Mumbai is covered.", "Travel from Mumbai is covered.")[0]
        self.assertNotEqual(result.verdict, "supported")

    def test_sentence_split_preserves_decimals(self):
        self.assertEqual(sentences("Delivery costs 12.50. It arrives tomorrow."), ["Delivery costs 12.50.", "It arrives tomorrow."])

    def test_empty_input(self):
        with self.assertRaises(ValueError):
            check("", "A claim.")
        with self.assertRaises(ValueError):
            check("A policy.", " ")


if __name__ == "__main__":
    unittest.main()
