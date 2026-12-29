import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from empty_batch_loss_receipt import review


def returned(ident,shape,values,dtype="float32"):
    return {"id":ident,"state":"returned","shape":shape,"dtype":dtype,"values":values}


class LossTests(unittest.TestCase):
    def test_exact_elements_not_batch_means(self):
        plan={"batches":[{"id":"empty","shape":[0,3]},{"id":"a","shape":[2]},{"id":"b","shape":[1]}]}
        got=[returned("b",[1],["4"]),returned("empty",[0,3],[]),returned("a",[2],["1","2"])]
        r=review(plan,got)
        self.assertTrue(r["matched"])
        self.assertEqual(r["loss_mean"],"7/3")
        self.assertEqual(r["verified_zero_element_batches"],1)
        for altered in ([got[0],returned("empty",[0],[]),got[2]],
                [got[0],{"id":"empty","state":"unavailable"},got[2]],
                [got[0],got[2]],
                [got[0],returned("empty",[],["0"]),got[2]]):
            bad=review(plan,altered)
            self.assertFalse(bad["matched"])
            self.assertIsNone(bad["loss_mean"])

    def test_all_empty_and_scalar(self):
        plan={"batches":[{"id":"x","shape":[2,0]}]}
        r=review(plan,[returned("x",[2,0],[])])
        self.assertEqual((r["metric_state"],r["loss_sum"],r["loss_mean"]),("undefined_empty","0",None))
        scalar={"batches":[{"id":"x","shape":[]}]}
        self.assertEqual(review(scalar,[returned("x",[],["0"])] )["loss_mean"],"0")
        with self.assertRaises(ValueError):
            review(scalar,[returned("x",[],["nan"])])
        with self.assertRaises(ValueError):
            review(scalar,[returned("x",[],[0])])

    def test_cli_pin_and_fail_closed(self):
        p={"batches":[{"id":"x","shape":[0,2]}]}
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/"plan",Path(d)/"obs"
            a.write_text(json.dumps(p),encoding="utf8")
            pin=hashlib.sha256(a.read_bytes()).hexdigest()
            cmd=[sys.executable,"-S","-B","empty_batch_loss_receipt.py",str(a),str(b),"--require-plan-sha256"]
            for obs,code in (([returned("x",[0,2],[])],0),([returned("x",[0],[])],1),([],1)):
                b.write_text(json.dumps(obs),encoding="utf8")
                self.assertEqual(subprocess.run(cmd+[pin],capture_output=True).returncode,code)
            self.assertEqual(subprocess.run(cmd+["0"*64],capture_output=True).returncode,2)
