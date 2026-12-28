import json
from pathlib import Path
import unittest
class ScorerMatrixTest(unittest.TestCase):
    def test_fixed_roster_and_distinct_scoring_objectives(self):
        r=json.loads(Path(__file__).with_name("squad-scorer-matrix-observed.json").read_text())
        self.assertEqual(r["rows"],648)
        v=r["variants"]
        fields=("base_pass","pr14_pass","span_exact_pass","span_f1_full","typed_pass")
        for name,counts in {
            "exact":[648,648,648,648,648],"decimal_equivalent":[648,648,0,0,648],
            "prefix_digit":[648,648,0,0,0],"suffix_digit":[648,648,0,0,0],"empty":[648,0,0,0,0]}.items():
            self.assertEqual([v[name][k] for k in fields],counts)
        self.assertEqual(sum(v[x]["pr14_pass"] for x in ("prefix_digit","suffix_digit","empty")),1296)
