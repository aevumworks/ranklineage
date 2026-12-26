import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).with_name("split_overlap_csv.py")


class CSVOverlapTest(unittest.TestCase):
    def run_case(self, train, test, *args):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / "train.csv").write_bytes(train.encode("utf-8"))
            (p / "test.csv").write_bytes(test.encode("utf-8"))
            proc = subprocess.run([sys.executable, "-B", str(SCRIPT),
                                   str(p / "train.csv"), str(p / "test.csv"), *args],
                                  capture_output=True, text=True, check=False)
            return proc.returncode, json.loads(proc.stdout)

    def test_literal_vs_numeric_and_label_exclusion(self):
        a = "id,x,target\n001,1.00,0\n002,9007199254740993,0\n"
        b = "target,x,id\n1,1e0,001\n1,9007199254740992,002\n"
        args = ("--column", "id", "--column", "x")
        self.assertEqual(self.run_case(a, b, *args)[0], 0)
        code, data = self.run_case(a, b, *args, "--decimal-column", "x")
        self.assertEqual(code, 1)
        self.assertEqual(data["test_overlap_indices"], [0])
        self.assertEqual(data["shared_keys"], 1)
        self.assertNotIn("9007199254740993", json.dumps(data))

    def test_preserves_identifier_and_multiline_records(self):
        a = '\ufeffid,name\r\n001,"甲\n乙"\r\n002,"甲\n乙"\r\n'
        b = 'name,id\n"甲\n乙",1\n"甲\n乙",002\n'
        code, data = self.run_case(a,b,"--column","id","--column","name")
        self.assertEqual(code, 1)
        self.assertEqual(data["train_overlap_indices"], [1])
        self.assertEqual(data["test_overlap_indices"], [1])

    def test_shipped_quickstart(self):
        proc = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), "examples/train-features.csv",
             "examples/test-features.csv", "--column", "entity", "--column", "amount",
             "--decimal-column", "amount"],
            cwd=SCRIPT.parent, capture_output=True, check=False, text=True)
        self.assertEqual(proc.returncode, 1)
        data = json.loads(proc.stdout)
        self.assertEqual((data["train_rows"], data["test_rows"], data["shared_keys"]), (3, 3, 1))
        self.assertEqual((data["train_overlap_indices"], data["test_overlap_indices"]), ([0], [0]))

    def test_bad_input_fails_closed(self):
        for a in ("x,x\n1,2\n", "y\n1\n", "x\n\n", "x\nNaN\n",
                  "x\nInfinity\n", "x\n1_0\n", "x\n1,2\n", "x\n\"unterminated",
                  "x\n", "x\n\" \"\n"):
            with self.subTest(a=a):
                code, data = self.run_case(a,"x\n1\n","--column","x","--decimal-column","x")
                self.assertEqual((code,data["status"]),(2,"unavailable"))


if __name__ == "__main__":
    unittest.main()
