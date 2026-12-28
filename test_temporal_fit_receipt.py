import csv
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from temporal_fit_receipt import audit, capture, HEADER, review, tick


class TemporalFitTests(unittest.TestCase):
    def test_five_independent_boundaries_and_inclusive_cutoff(self):
        train = {"a": (9, 9, 10), "b": (10,10,10)}
        test = {"c": (10,10,15), "d": (11,11,20)}
        self.assertTrue(audit(train,test,10)["matched"])
        mutations = [
            ({"a":(11,9,11)},test,["train_prediction_after_fit","train_label_after_fit"]),
            ({"a":(9,10,10)},test,["train_feature_after_prediction"]),
            ({"a":(9,9,11)},test,["train_label_after_fit"]),
            (train,{"c":(9,9,12)},["test_prediction_before_fit"]),
            (train,{"c":(11,12,15)},["test_feature_after_prediction"]),
        ]
        for a,b,fields in mutations:
            result = audit(a,b,10)
            self.assertFalse(result["matched"])
            self.assertEqual([k for k,v in result["violations"].items() if v],fields)
        # Unavailable future test labels do not make an as-of training fold invalid.
        self.assertTrue(audit(train,{"c":(10,10,9999)},10)["matched"])
        with self.assertRaises(ValueError):
            audit(train,{"a":(10,10,15)},10)
        for bad in ("+1","1.0","NaN"," 1","9223372036854775808"):
            with self.assertRaises(ValueError):
                tick(bad)

    def test_csv_cli_snapshot_and_optimized_exit(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            train,test = root/"train.csv",root/"test.csv"
            def write(path,rows):
                with path.open("w",encoding="utf-8",newline="") as f:
                    w = csv.writer(f); w.writerow(HEADER); w.writerows(rows)
            write(train,[["known",1,1,5]])
            write(test,[["future",5,5,20]])
            def run(expected):
                proc = subprocess.run([sys.executable,"-S","-O",str(Path(__file__).with_name(
                    "temporal_fit_receipt.py")),str(train),str(test),"--fit-cutoff","5"],
                    capture_output=True,text=True)
                self.assertEqual(proc.returncode,expected,proc.stderr)
                return json.loads(proc.stdout)
            self.assertEqual(run(0),review(train,test,5))
            write(train,[["late",1,1,6]])
            self.assertEqual(run(1)["violations"]["train_label_after_fit"],1)
            write(train,[["late",1,1,0]])
            self.assertEqual(run(2)["status"],"unavailable")
            write(train,[["same",1,1,6],["same",2,2,6]])
            self.assertEqual(run(2)["status"],"unavailable")
