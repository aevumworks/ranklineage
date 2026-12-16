"""Drive the documented offline example through the real CLI."""
import json
from pathlib import Path
import subprocess
import sys
import unittest


class QuickstartTest(unittest.TestCase):
    def test_roster_changes_winner_only_under_arithmetic(self):
        output = subprocess.check_output(
            [sys.executable, "-B", "rankdiff.py", "examples/old.csv", "examples/new.csv"],
            cwd=Path(__file__).resolve().parent,
        )
        result = json.loads(output)
        self.assertEqual(result["rows"]["unchanged"], 4)
        self.assertEqual(result["rows"]["score_changes"], 0)
        self.assertEqual(result["rows"]["added"], 2)
        self.assertIsNone(result["matched_omissions"])
        comparison = result["counterfactuals"]
        self.assertEqual(comparison["new_harmonic"],
                         {"matched_winners": ["B"], "full_winners": ["B"]})
        self.assertEqual(comparison["new_arithmetic"],
                         {"matched_winners": ["A"], "full_winners": ["C"]})
