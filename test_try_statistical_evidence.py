import json
from pathlib import Path
import subprocess
import sys
import unittest
from try_statistical_evidence import run

class StatisticalTrialTests(unittest.TestCase):
    def test_real_captured_observations_without_native_packages(self):
        r=run()
        self.assertEqual(r["cli_invocations"],5)
        self.assertEqual([x["exit"] for x in r["cases"]],[1,0,0,1,0])
        p=subprocess.run([sys.executable,"-S","-B",str(Path(__file__).with_name("try_statistical_evidence.py"))],
                         capture_output=True,timeout=20)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(json.loads(p.stdout),r)
