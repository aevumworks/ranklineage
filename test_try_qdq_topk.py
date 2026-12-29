import unittest
from try_qdq_topk import run

class TrialTests(unittest.TestCase):
    def test_no_install_verdicts(self):
        result=run()
        self.assertEqual(result["cli_invocations"],12)
        self.assertEqual([r["conformant"] for r in result["cases"]],[True,True,True,False])
        self.assertEqual(sum(v=="pass" for r in result["cases"] for v in r["verdicts"].values()),6)
