"""Independent arithmetic and detection checks; no network required."""
import unittest

from run import fixtures, observation, stats


class TestMetrics(unittest.TestCase):
    def test_wrong_rule_and_negative(self):
        rows = [
            dict(gold=["a", "b"], jit=dict(delivered=["a", "c"], chars=8, log_only=[], body_only=[])),
            dict(gold=[], jit=dict(delivered=["b"], chars=2, log_only=[], body_only=[])),
            dict(gold=[], jit=dict(delivered=[], chars=0, log_only=[], body_only=[])),
        ]
        v = stats(rows, "jit")
        self.assertEqual((v["tp"], v["fp"], v["fn"]), (1, 2, 1))
        self.assertEqual((v["precision"], v["recall"], v["exact_rate"]), (1 / 3, 1 / 2, 1 / 3))
        self.assertEqual((v["negative_queries_with_fp"], v["negative_queries"], v["context_chars"]), (1, 2, 10))

    def test_missing_prediction_denominators(self):
        v = stats([dict(gold=[], jit=observation("", [], []))], "jit")
        self.assertIsNone(v["precision"])
        self.assertIsNone(v["recall"])
        self.assertEqual(v["exact_rate"], 1)

    def test_neither_header_nor_partial_body_counts(self):
        rules, _ = fixtures()
        a, b = rules[:2]
        text = "=== [JIT Inject] " + a["id"] + " ===\n" + a["body"][:-1] + "\n" + b["body"]
        v = observation(text, [a["id"]], rules)
        self.assertEqual(v["delivered"], [b["id"]])
        self.assertEqual(v["log_only"], [a["id"]])
        self.assertEqual(v["body_only"], [b["id"]])


if __name__ == "__main__":
    unittest.main()
