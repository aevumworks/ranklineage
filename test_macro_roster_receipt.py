import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from macro_roster_receipt import compare


class MacroRosterTests(unittest.TestCase):
    def test_reversal_and_paired_controls(self):
        rows=[{"id":str(i),"truth":t,"predictions":{"a":a,"b":b}}
              for i,(t,a,b) in enumerate(zip("0011","0002","0000"))]
        r=compare(rows,["0","1"])
        self.assertEqual(r["models"]["a"]["fixed_macro_f1"],"2/5")
        self.assertEqual(r["models"]["a"]["observed_macro_f1"],"4/15")
        self.assertEqual(r["models"]["b"]["fixed_macro_f1"],"1/3")
        self.assertEqual(r["models"]["b"]["observed_macro_f1"],"1/3")
        self.assertEqual(r["fixed_winners"],["a"])
        self.assertEqual(r["observed_winners"],["b"])
        self.assertEqual(r["reversals"],[["a","b"]])
        self.assertEqual(r["models"]["a"]["outside_predictions"],1)
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"paired.json";path.write_text(json.dumps(rows),encoding="utf8")
            base=[sys.executable,"macro_roster_receipt.py",str(path),"--label","0","--label","1"]
            for extra,expected in (([],0),(["--require-common-roster"],1)):
                p=subprocess.run(base+extra,capture_output=True)
                self.assertEqual(p.returncode,expected,p.stderr)
                self.assertEqual(json.loads(p.stdout),r)
        with self.assertRaises(ValueError):compare(rows+[rows[0]],["0","1"])
        with self.assertRaises(ValueError):compare([*rows[:-1],{**rows[-1],"predictions":{"a":"2"}}],["0","1"])
        self.assertEqual(compare(rows,["0","1","3"])["truth_counts"]["3"],0)
        with self.assertRaises(ValueError):compare(rows,["3"])

    @unittest.skipUnless(importlib.util.find_spec("sklearn"),"optional sklearn")
    def test_native_digits_macro_roster(self):
        from digits_macro_roster_replay import replay
        actual=replay()
        expected=json.loads(Path("digits-macro-roster-observed.json").read_text(encoding="utf8"))
        self.assertEqual(actual,expected)
        self.assertEqual(actual["native_score_checks"],630)
        self.assertEqual(actual["eligible_pairs"],945)
        self.assertEqual(actual["strict_reversals"],42)
        self.assertEqual(len(actual["changed_winners"]),1)
