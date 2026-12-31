import hashlib,json,unittest
from pathlib import Path
from try_sparse_threshold_sweep import run
ROOT=Path(__file__).resolve().parent
class NativeThresholdTrialTests(unittest.TestCase):
    def test_real_capture_cli(self):
        raw=(ROOT/"sparse-threshold-trial-observed.json").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),"a8555a51818ac81a04696b922d58cd9062febdd3e59c62dcc21327f70794af55")
        result=run()
        self.assertEqual(result,json.loads(raw))
        self.assertEqual(len(result["cases"]),22)
        for version in ("1.8.0","1.9.1"):
            rows=[r for r in result["cases"] if r["version"]==version]
            self.assertEqual([x["exit"] for x in rows],[0,1,0,1,0,1,0,1,1,1,2])
            self.assertEqual([x["changed_source_steps"] for x in rows],[0,3,0,3,0,3,0,3,1,0,None])
            self.assertEqual([x["wrong_prediction_steps"] for x in rows],[0,2,0,2,0,2,0,2,0,0,None])
