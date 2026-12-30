import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from weighted_loss_receipt import review

def plan(targets):
    return {"class_weights":["0","1","4"],"ignore_index":-100,
            "batches":[{"id":"x","shape":[len(targets)],"targets":targets}]}

def obs(values,ident="x"):
    return {"id":ident,"state":"returned","shape":[len(values)],"dtype":"float32","values":values}

class WeightedLossTests(unittest.TestCase):
    def test_identical_losses_are_not_identical_metric(self):
        values=[obs(["0","0","0","2"])]
        a=review(plan([-100,0,1,2]),values)
        b=review(plan([2,1,1,2]),values)
        self.assertEqual((a["effective_weight"],a["weighted_mean"]),("5","2/5"))
        self.assertEqual((b["effective_weight"],b["weighted_mean"]),("10","1/5"))
        self.assertEqual((a["ignored_elements"],a["nonignored_zero_weight_elements"],a["positive_weight_elements"]),(1,1,2))
        self.assertEqual(a["loss_sum"],b["loss_sum"])
        self.assertEqual(review(plan([1,1]),[obs(["0","0"])])["weighted_mean"],"0")
        zero=review(plan([-100,0,0,-100]),[obs(["0"]*4)])
        self.assertEqual(zero["metric_state"],"undefined_zero_weight")
        self.assertIsNone(zero["weighted_mean"])

    def test_partition_and_invalid_targets(self):
        p=plan([-100,0,1,2]);p["batches"]=[{"id":"a","shape":[2],"targets":[-100,0]},
                                        {"id":"b","shape":[2],"targets":[1,2]}]
        self.assertEqual(review(p,[obs(["0","2"],"b"),obs(["0","0"],"a")])["weighted_mean"],"2/5")
        self.assertFalse(review(p,[obs(["1","0"],"a"),obs(["0","2"],"b")])["matched"])
        self.assertEqual(review(p,[obs(["0","2"],"b")])["metric_state"],"unavailable")
        for targets in ([3],[True],[-1]):
            with self.assertRaises(ValueError):review(plan(targets),[obs(["0"])])

    def test_cli(self):
        p=plan([-100,0,1,2])
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/"plan",Path(d)/"obs"
            a.write_text(json.dumps(p),encoding="utf8")
            pin=hashlib.sha256(a.read_bytes()).hexdigest()
            cmd=[sys.executable,"-S","-B","weighted_loss_receipt.py",str(a),str(b),"--require-plan-sha256"]
            for values,code in ((["0","0","0","2"],0),(["1","0","0","2"],1)):
                b.write_text(json.dumps([obs(values)]),encoding="utf8")
                self.assertEqual(subprocess.run(cmd+[pin],capture_output=True).returncode,code)
            self.assertEqual(subprocess.run(cmd+["0"*64],capture_output=True).returncode,2)


    def test_streamed_exact_weights_cache_and_late_validation(self):
        import random
        from fractions import Fraction
        rng=random.Random(496)
        for n in (1,17,257,1000):
            for distinct in (False,True):
                targets=[rng.choice((-100,0,1,2)) for _ in range(n)]
                values=[("0" if t in (-100,0) else
                         f"{i}.125" if distinct else rng.choice(("0","1.125","-0.125","1.0")))
                        for i,t in enumerate(targets)]
                p=plan(targets);p["class_weights"]=["0","0.25","1.125"]
                result=review(p,[obs(values)])
                denominator=sum(({"-100":Fraction(0),"0":Fraction(0),"1":Fraction(1,4),
                                 "2":Fraction(9,8)}[str(t)] for t in targets),Fraction(0))
                numerator=sum(map(Fraction,values),Fraction(0))
                self.assertEqual(result["effective_weight"],str(denominator))
                self.assertEqual(result["loss_sum"],str(numerator))
                self.assertEqual(result["weighted_mean"],str(numerator/denominator) if denominator else None)
                self.assertEqual(result["ignored_elements"],targets.count(-100))
                self.assertEqual(result["nonignored_zero_weight_elements"],targets.count(0))
                self.assertEqual(result["positive_weight_elements"],targets.count(1)+targets.count(2))
        # An earlier zero-weight discrepancy does not conceal a malformed late scalar.
        with self.assertRaises(ValueError):
            review(plan([0,1]),[obs(["1","nan"])])
        self.assertEqual(review(plan([0,1]),[obs(["1","2"])])["differences"],
                         [{"id":"x","reason":"nonzero_loss_at_zero_effective_weight"}])
