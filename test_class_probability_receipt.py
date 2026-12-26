import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from class_probability_receipt import compare


class ClassProbabilityTests(unittest.TestCase):
    def fixtures(self):
        a={"classes":["0","01","2"],"rows":[
            {"id":"01","probabilities":["1/3","2/3","0"]},
            {"id":"02","probabilities":["0.5","0.25","0.25"]}]}
        b={"classes":["2","01","0"],"rows":[
            {"id":"02","probabilities":["1/4","1/4","1/2"]},
            {"id":"01","probabilities":["0","2/3","1/3"]}]}
        return a,b

    def test_alignment_differences_and_cli(self):
        a,b=self.fixtures()
        self.assertEqual(json.loads(Path("examples/classes-approved.json").read_text()),a)
        self.assertEqual(json.loads(Path("examples/classes-reordered.json").read_text()),b)
        cli=subprocess.run([sys.executable,"-S","-B","class_probability_receipt.py",
                            "examples/classes-approved.json","examples/classes-reordered.json"],capture_output=True)
        self.assertEqual(cli.returncode,0,cli.stderr)
        self.assertEqual(json.loads(cli.stdout),compare(a,b))
        r=compare(a,b)
        self.assertTrue(r["matches"])
        self.assertFalse(r["same_class_order"])
        self.assertFalse(r["same_row_order"])
        wrong=copy.deepcopy(b);wrong["classes"]=a["classes"]
        self.assertEqual(compare(a,wrong)["changed_shared_rows_count"],2)
        different=copy.deepcopy(b);different["classes"][0]="3"
        r=compare(a,different)
        self.assertFalse(r["matches"])
        self.assertEqual((r["missing_classes_count"],r["extra_classes_count"]),(1,1))
        different=copy.deepcopy(b);different["rows"][0]["id"]="03"
        self.assertEqual((compare(a,different)["missing_rows_count"],compare(a,different)["extra_rows_count"]),(1,1))
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);left=p/"approved.json";right=p/"received.json"
            left.write_text(json.dumps(a),encoding="utf-8")
            for table,code in ((b,0),(wrong,1)):
                right.write_text(json.dumps(table),encoding="utf-8")
                before=(left.read_bytes(),right.read_bytes())
                r=subprocess.run([sys.executable,"class_probability_receipt.py",str(left),str(right)],
                                 capture_output=True)
                self.assertEqual(r.returncode,code,r.stderr)
                self.assertEqual(json.loads(r.stdout),compare(a,table))
                self.assertEqual(before,(left.read_bytes(),right.read_bytes()))
            right.write_text('{"classes":[],"classes":[],"rows":[]}',encoding="utf-8")
            r=subprocess.run([sys.executable,"class_probability_receipt.py",str(left),str(right)],
                             capture_output=True)
            self.assertEqual(r.returncode,2)

    def test_ambiguous_or_invalid_inputs_fail_closed(self):
        a,b=self.fixtures()
        for mutate in (lambda x:x["classes"].__setitem__(0,"01"),
                       lambda x:x["rows"][0].__setitem__("id","01"),
                       lambda x:x["rows"][0].__setitem__("probabilities",["1","1","0"]),
                       lambda x:x["rows"][0].__setitem__("probabilities",["0.2","0.8"]),
                       lambda x:x["rows"][0].__setitem__("probabilities",[1,0,0])):
            c=copy.deepcopy(b);mutate(c)
            with self.assertRaises(ValueError):compare(a,c)

    @unittest.skipUnless(importlib.util.find_spec("sklearn") and importlib.util.find_spec("numpy"),
                         "optional native sklearn replay")
    def test_native_digits_probability_columns(self):
        from digits_class_probability_replay import replay
        actual=replay()
        self.assertEqual(actual["rows"],540)
        self.assertEqual([x["lower_loss"] for x in actual["cases"]],["b","b","a","b"])
        for m in actual["models"]:
            self.assertTrue(m["row_sums_preserved"])
            self.assertTrue(m["reordered_label_receipt"]["matches"])
            self.assertFalse(m["wrong_identity_receipt"]["matches"])


if __name__=="__main__":unittest.main()
