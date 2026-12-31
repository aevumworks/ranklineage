import copy
import itertools
import math
import unittest
from threshold_tree_receipt import expected, review


def plan(ids, pairs, values, threshold):
    return {"leaf_ids":ids, "merges":[{"children":list(p),"distance_hex":float(v).hex()}
            for p,v in zip(pairs,values)], "threshold_hex":float(threshold).hex()}


class ThresholdTreeTests(unittest.TestCase):
    def test_inversion(self):
        p=plan(["a","b","c"],[(0,1),(2,3)],[1,.5],1.)
        self.assertEqual(expected(p),[["a"],["b"],["c"]])
        self.assertFalse(review(p,[["a","b"],["c"]])["matched"])
        p["threshold_hex"]=math.nextafter(1.,math.inf).hex()
        self.assertEqual(expected(p),[["a","b","c"]])

    def test_disjoint_branches(self):
        p=plan(list("abcd"),[(0,1),(2,3),(4,5)],[3,.5,.1],1.)
        self.assertEqual(expected(p),[["a"],["b"],["c","d"]])
        self.assertTrue(review(p,[["d","c"],["b"],["a"]])["matched"])
        self.assertFalse(review(p,[["a","c"],["b"],["d"]])["matched"])

    def test_exhaustive_pair_oracle(self):
        # For this fixed tree, pairs become equivalent iff all merges in the
        # leaves' smallest covering subtree are below the cutoff.
        for heights in itertools.product((0.,.5,1.,2.),repeat=3):
            for threshold in (0.,.5,1.,2.,3.):
                p=plan(list("abcd"),[(0,1),(2,3),(4,5)],heights,threshold)
                groups=expected(p)
                owner={v:i for i,g in enumerate(groups) for v in g}
                for a,b in itertools.combinations("abcd",2):
                    required=heights[:1] if (a,b)==("a","b") else heights[1:2] if (a,b)==("c","d") else heights
                    self.assertEqual(owner[a]==owner[b],max(required)<threshold)

    def test_malformed(self):
        p=plan(list("abcd"),[(0,1),(2,3),(4,5)],[3,.5,.1],1.)
        bad=copy.deepcopy(p); bad["merges"][1]["children"]=[0,2]
        with self.assertRaises(ValueError): expected(bad)
        bad=copy.deepcopy(p); bad["merges"][0]["distance_hex"]="nan"
        with self.assertRaises(ValueError): expected(bad)
        self.assertFalse(review(p,[["a"],["c","d"]])["matched"])
        with self.assertRaises(ValueError): review(p,[["a"],["a"],["c","d"]])

    def test_deep_tree(self):
        n=5000
        p=plan([str(i) for i in range(n)],[(0,1)]+[(i,n+i-2) for i in range(2,n)],[.5]*(n-1),1.)
        groups=expected(p)
        self.assertEqual(len(groups),1)
        self.assertEqual(len(groups[0]),n)

    def test_pinned_native_captures(self):
        import hashlib,json
        from pathlib import Path
        for suffix,digest in (("18","9c7ccb8fea898d9c22fcd59cbbc3bae675e82be4b1494a94bef8ce8cffe3db8d"),
                              ("191","2908515ee501be2f1c9bd88c5a69f17bbd0b0a9190358c63240e4c0bd2f5eb2e")):
            raw=(Path(__file__).parent/f"ward-threshold-{suffix}-observed.json").read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),digest)
            report=json.loads(raw)
            self.assertEqual(report["counts"]["path"]["wrong"],53)
            self.assertEqual(report["counts"]["unrestricted"]["wrong"],0)
            self.assertEqual(sum(x["control_wrong"] for x in report["counts"].values()),0)
            for e in report["examples"]:
                p={"leaf_ids":[str(i) for i in range(len(e["X"]))],"merges":[{"children":c,"distance_hex":h}
                    for c,h in zip(e["children"],e["distance_hex"])],"threshold_hex":e["threshold_hex"]}
                self.assertTrue(review(p,[[str(x) for x in g] for g in e["expected"]])["matched"])
                self.assertFalse(review(p,[[str(x) for x in g] for g in e["actual"]])["matched"])

    def test_cli(self):
        import hashlib,json,subprocess,sys,tempfile
        from pathlib import Path
        p=plan(["a","b","c"],[(0,1),(2,3)],[1,.5],1.)
        with tempfile.TemporaryDirectory(prefix="树 cut ") as tmp:
            a,b=Path(tmp)/"计划.json",Path(tmp)/"结果.json"
            a.write_text(json.dumps(p),encoding="utf-8")
            pin=hashlib.sha256(a.read_bytes()).hexdigest()
            cmd=[sys.executable,"-S","-B",str(Path(__file__).with_name("threshold_tree_receipt.py")),str(a),str(b),"--plan-sha256"]
            b.write_text(json.dumps([["a"],["b"],["c"]]),encoding="utf-8")
            self.assertEqual(subprocess.run(cmd+[pin],capture_output=True).returncode,0)
            b.write_text(json.dumps([["a","b"],["c"]]),encoding="utf-8")
            self.assertEqual(subprocess.run(cmd+[pin],capture_output=True).returncode,1)
            self.assertEqual(subprocess.run(cmd+["0"*64],capture_output=True).returncode,2)
