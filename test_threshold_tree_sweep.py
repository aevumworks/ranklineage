import copy
import hashlib
import itertools
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from threshold_tree_sweep import sweep
from threshold_tree_receipt import expected
from test_threshold_tree_receipt import plan


class SweepTests(unittest.TestCase):
    def test_exact_many_thresholds(self):
        thresholds=[float(x).hex() for x in (2,0,.5,1,math.nextafter(1,math.inf),3,1)]
        for heights in itertools.product((0.,.5,1.,2.),repeat=3):
            p=plan(list("abcd"),[(0,1),(2,3),(4,5)],heights,1.)
            got=sweep(p,thresholds)
            self.assertEqual([i["threshold_hex"] for i in got],thresholds)
            for row in got:
                self.assertEqual(row["clusters"],len(expected(dict(p,threshold_hex=row["threshold_hex"]))))
        one=plan(["single"],[],[],0.)
        self.assertEqual(sweep(one,thresholds),[{"threshold_hex":t,"clusters":1} for t in thresholds])

    def test_deep_and_invalid(self):
        n=5000
        p=plan([str(i) for i in range(n)],[(0,1)]+[(i,n+i-2) for i in range(2,n)],[.5]*(n-1),1.)
        self.assertEqual([x["clusters"] for x in sweep(p,[0.0.hex(),.5.hex(),math.nextafter(.5,math.inf).hex()])],[n,n,1])
        bad=copy.deepcopy(p);bad["merges"][1]["children"]=[0,2]
        with self.assertRaises(ValueError):sweep(bad,[1.0.hex()])
        for thresholds in ([],["nan"],[0],[1.0.hex()]*100001):
            with self.assertRaises(ValueError):sweep(p,thresholds)

    def test_cli_approved_pins(self):
        p=plan(["a","b","c"],[(0,1),(2,3)],[1,.5],1.)
        with tempfile.TemporaryDirectory() as tmp:
            a,b=Path(tmp)/"tree.json",Path(tmp)/"thresholds.json"
            a.write_text(json.dumps(p));b.write_text(json.dumps([1.0.hex(),2.0.hex()]))
            pin=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
            cmd=[sys.executable,"-S","-B",str(Path(__file__).with_name("threshold_tree_sweep.py")),str(a),str(b),
                 "--plan-sha256",pin(a),"--thresholds-sha256",pin(b)]
            r=subprocess.run(cmd,capture_output=True)
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertEqual([i["clusters"] for i in json.loads(r.stdout)["counts"]],[3,1])
            cmd[-1]="0"*64
            bad=subprocess.run(cmd,capture_output=True)
            self.assertEqual((bad.returncode,bad.stdout),(2,b""))
