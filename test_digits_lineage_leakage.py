import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


class DigitsLineageTests(unittest.TestCase):
    @unittest.skipUnless(importlib.util.find_spec("sklearn") and importlib.util.find_spec("numpy"),
                         "optional native Digits dependencies")
    def test_native_lineage_overlap_and_fixed_test_accuracy(self):
        from digits_lineage_leakage_replay import replay
        root=Path(__file__).resolve().parent
        with TemporaryDirectory() as td:
            out=Path(td)/"lineage"
            actual=replay(out)
            expected=json.loads((root/"digits-lineage-leakage-observed.json").read_text(encoding="utf-8"))
            self.assertEqual(actual,expected)
            for subset in ("disjoint_sources","shared_sources"):
                for key in ("feature_sha256","source_id"):
                    result=subprocess.run([sys.executable,"-S","-B",str(root/"split_overlap_csv.py"),
                        str(out/(subset+".csv")),str(out/"test.csv"),"--column",key],capture_output=True)
                    count=540 if subset=="shared_sources" and key=="source_id" else 0
                    self.assertEqual(result.returncode,int(bool(count)),result.stderr)
                    self.assertEqual(json.loads(result.stdout)["shared_keys"],count)


if __name__=="__main__":unittest.main()
