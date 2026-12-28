import json
from pathlib import Path
import unittest
class SquadScalarTest(unittest.TestCase):
    def test_fixed_annotated_slice_and_corruption_replay(self):
        r=json.loads(Path(__file__).with_name("squad-scalar-observed.json").read_text())
        self.assertEqual(r["counts"]["all_questions"],10570)
        self.assertEqual(r["counts"]["eligible"],648)
        self.assertEqual(r["counts"]["eligible"]+r["counts"]["first_answer_not_positive_integer"]+r["counts"]["unanimity_failed"]+r["counts"]["under_two_annotators"],10570)
        g=r["groups"]
        for name in ("exact","decimal_equivalent"):
            self.assertEqual((g[name]["expected_pass"],g[name]["legacy_pass"]),(648,648))
        for name in ("prefix_digit","suffix_digit","empty"):
            self.assertEqual((g[name]["expected_pass"],g[name]["legacy_false_pass"]),(0,648))
        self.assertEqual(g["prefix_absent_from_passage"]["legacy_false_pass"],647)
        self.assertTrue(all(x["typed_mismatch"]==0 for x in g.values()))
