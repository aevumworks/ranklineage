import unittest
from try_operator_receipts import replay
class OperatorDemoTests(unittest.TestCase):
    def test_native_capture_replayed_by_actual_checkers(self):
        result=replay()
        self.assertTrue(result["demo_ok"])
        self.assertEqual([r["status"] for r in result["cases"]].count("matched"),5)
        self.assertEqual([r["status"] for r in result["cases"]].count("different"),2)
        self.assertEqual([r["status"] for r in result["cases"]].count("unavailable"),1)
