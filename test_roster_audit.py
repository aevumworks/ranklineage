import unittest
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from roster_audit import audit


class RosterTests(unittest.TestCase):
    def test_reorder_is_not_membership_change(self):
        r=audit(["001","2","3"],["3","001","2"])
        self.assertTrue(r["matches"])
        r=audit(["001","2","3"],["2","2","3"])
        self.assertTrue(r["equal_row_count"])
        self.assertFalse(r["matches"])
        self.assertEqual(r["missing_ids"],["001"])
        self.assertEqual(r["duplicate_counts"],{"2":2})
        self.assertEqual(audit(["A"],["B"])["unexpected_ids"],["B"])
    def test_invalid_approved_roster(self):
        for expected, observed in (([],[]),(["a","a"],["a"]),(["a"],[1]),(["\ud800"],[])):
            with self.assertRaises(ValueError):
                audit(expected,observed)

    def test_cli_same_count_mismatch_and_duplicate_json(self):
        with TemporaryDirectory() as td:
            p=Path(td)/"roster.json"
            command=[sys.executable,str(Path(__file__).with_name("roster_audit.py")),str(p)]
            for data,code in (({"expected":["a","b"],"observed":["b","a"]},0),
                              ({"expected":["a","b"],"observed":["a","a"]},1)):
                p.write_text(json.dumps(data),encoding="utf-8")
                result=subprocess.run(command,capture_output=True,text=True)
                self.assertEqual(result.returncode,code,result.stderr)
                self.assertTrue(json.loads(result.stdout)["equal_row_count"])
            p.write_text('{"expected":["a"],"expected":["b"],"observed":["b"]}',encoding="utf-8")
            result=subprocess.run(command,capture_output=True,text=True)
            self.assertEqual(result.returncode,2)
