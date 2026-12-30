import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from jaccard_roster_receipt import analyze,exact
from jaccard_roster_replay import example


class JaccardTests(unittest.TestCase):
    def test_same_predictions_reverse_winner(self):
        plan, obs = example()
        r = analyze(plan, obs)
        self.assertEqual(r["policy_winners"], {"micro:0": ["B"], "micro:1": ["B"],
                                              "samples:0": ["A"], "samples:1": ["B"]})
        self.assertEqual(r["scores"]["A"]["samples:0"], "1/3")
        self.assertEqual(r["scores"]["B"]["samples:1"], "5/9")
        obs[0]["rows"].reverse()
        self.assertEqual(analyze(plan, obs), r)
        obs[0]["rows"].pop()
        self.assertFalse(analyze(plan, obs)["complete"])
        self.assertIsNone(analyze(plan, obs)["winners"])

    def test_unknown_duplicate_and_missing(self):
        plan, obs = example()
        self.assertFalse(analyze(plan, obs[:1])["complete"])
        obs[0]["rows"][0]["labels"] = ["unknown"]
        with self.assertRaises(ValueError): analyze(plan, obs)
        plan, obs = example()
        obs[0]["rows"][0]["labels"] = ["a", "a"]
        with self.assertRaises(ValueError): analyze(plan, obs)
        plan["zero_division"] = True
        with self.assertRaises(ValueError): analyze(plan, obs)

    def test_grouped_denominators_match_direct_fraction_oracle(self):
        from fractions import Fraction
        import random
        rng=random.Random(28)
        def oracle(truth,pred):
            parts=[(len(truth[k]&pred[k]),len(truth[k]|pred[k])) for k in truth]
            i,u=map(sum,zip(*parts));n=len(parts)
            empty=sum(b==0 for a,b in parts)
            return ({"micro:0":Fraction(i,u) if u else Fraction(0),
                     "micro:1":Fraction(i,u) if u else Fraction(1),
                     "samples:0":sum((Fraction(a,b) if b else Fraction(0) for a,b in parts),Fraction())/n,
                     "samples:1":sum((Fraction(a,b) if b else Fraction(1) for a,b in parts),Fraction())/n},
                    {"rows":n,"empty_union_rows":empty,"intersections":i,"unions":u})
        for length,width in [(1,3),(5,6),(10,16),(4096,256)]:
            for mode in range(4):
                labels=list(range(width));truth={};pred={}
                for k in range(length):
                    a,b=(0,0) if mode==0 else (width,width) if mode==1 else (
                        rng.randrange(width+1),rng.randrange(width+1)) if mode==2 else (min(width,2),min(width,3))
                    truth[k]=set(rng.sample(labels,a));pred[k]=set(rng.sample(labels,b))
                self.assertEqual(exact(truth,pred),oracle(truth,pred))
        with self.assertRaises(ValueError):exact({}, {})

    def test_cli_pin_and_optimized(self):
        plan, obs = example()
        with tempfile.TemporaryDirectory() as tmp:
            p, o = Path(tmp)/"plan.json", Path(tmp)/"obs.json"
            p.write_text(json.dumps(plan), encoding="utf8")
            o.write_text(json.dumps(obs), encoding="utf8")
            command = [sys.executable, "-O", "-S", "-B", str(Path(__file__).with_name("jaccard_roster_receipt.py")),
                       str(p), str(o), "--require-plan-sha256"]
            pin = hashlib.sha256(p.read_bytes()).hexdigest()
            r = subprocess.run(command+[pin], capture_output=True, timeout=10)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads(r.stdout), analyze(plan, obs))
            self.assertEqual(subprocess.run(command+["0"*64], capture_output=True, timeout=10).returncode, 2)
            o.write_text(json.dumps(obs[:1]), encoding="utf8")
            self.assertEqual(subprocess.run(command+[pin], capture_output=True, timeout=10).returncode, 1)
