import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT=Path(__file__).resolve().parent
class JudgeAuditTests(unittest.TestCase):
    def test_actual_cli_controls(self):
        p=subprocess.run([sys.executable,"-S","-B",str(ROOT/"try_judge_audit.py")],capture_output=True,check=True,timeout=60)
        actual=json.loads(p.stdout);expected=json.loads((ROOT/"try-judge-audit-observed.json").read_text())
        self.assertEqual(actual,expected)
        for name in ("lost_question","missing_row","duplicate_row"):
            self.assertIsNone(actual[name]["output"]["numeric"])
        self.assertEqual(actual["wrong_numeric_answer"]["output"]["numeric"]["fail"],1)
        self.assertEqual(actual["unsupported_annotation"]["output"]["numeric"]["unsupported"],1)
    def test_real_annotated_slice_combined_controls(self):
        r=json.loads((ROOT/"squad-judge-audit-observed.json").read_text())
        self.assertIsNone(r["actual_missing_question"]["numeric"])
        self.assertEqual(r["corrected_projection"]["numeric"]["pass"],648)
        self.assertEqual(r["bound_corrupted_projection"]["numeric"]["fail"],648)
        self.assertTrue(r["bound_corrupted_projection"]["request"]["matched"])
