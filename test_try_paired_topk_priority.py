import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT=Path(__file__).resolve().parent


class TopKTrialTests(unittest.TestCase):
    def test_actual_install_free_replay(self):
        p=subprocess.run([sys.executable,"-S","-B",str(ROOT/"try_paired_topk_priority.py")],
                         cwd=ROOT,capture_output=True,timeout=60)
        self.assertEqual(p.returncode,0,p.stderr)
        r=json.loads(p.stdout)
        self.assertEqual((r["comparisons"],r["strict_reversals"],r["false_reversals_separate_bounds"]),(30,18,5))
        self.assertTrue(r["all_match_recorded_native_results"])
        self.assertEqual(r["native_metric_calls_this_run"],0)
        self.assertEqual(r["model_fits_this_run"],0)

    @unittest.skipUnless(importlib.util.find_spec("sklearn"),"native sklearn optional")
    def test_native_vote_export_exact(self):
        from export_digits_topk_votes import fixture
        self.assertEqual(fixture(),json.loads((ROOT/"digits-topk-votes.json").read_text()))
