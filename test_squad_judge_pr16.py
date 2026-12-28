import json
from pathlib import Path
import unittest
class JudgePR16Tests(unittest.TestCase):
    def test_native_callsite_branch_replay(self):
        r=json.loads(Path(__file__).with_name("squad-judge-pr16-observed.json").read_text())
        self.assertEqual(r["initial_rows"],648)
        self.assertEqual(r["unique_question_rows"],644)
        self.assertEqual(r["excluded_duplicate_question_rows"],4)
        for key in ("base","candidate"):
            self.assertEqual(r[key]["actual_requests"],644)
            self.assertTrue(r[key]["first_two_overlap"])
            self.assertEqual(r[key]["returned_question_answer_matches"],644)
        self.assertEqual(r["base"]["receipt"]["findings"],{"question":644})
        self.assertEqual(r["candidate"]["receipt"],{"expected_rows":644,"findings":{},"matched":True,"matching_rows":644})
