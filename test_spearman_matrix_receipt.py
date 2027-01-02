from decimal import Decimal
import json
from pathlib import Path
import random
import unittest
from spearman_matrix_receipt import exact_matrix,verify
from spearman_rank_receipt import terms,coefficient
class MatrixReceipt(unittest.TestCase):
    def test_pairwise_reference(self):
        rng=random.Random(91)
        for _ in range(75):
            n=rng.randrange(2,30)
            vectors=[[2**60+rng.randrange(8) if j%2 else Decimal(rng.randrange(8))/4 for _ in range(n)] for j in range(5)]
            cols=[dict(name=str(i),values=v) for i,v in enumerate(vectors)]
            labels,gram=exact_matrix(cols)
            for i in range(5):
                for j in range(5):
                    self.assertEqual((gram[i][j],gram[i][i],gram[j][j]),terms(vectors[i],vectors[j]))
    def test_roster_constant_and_wrong_cell(self):
        cols=[dict(name="counter",values=[2**60,2**60+1]),dict(name="constant",values=[1,1])]
        self.assertTrue(verify(cols,["counter","constant"],[[1,None],[None,None]])["accepted"])
        self.assertEqual(verify(cols,["counter","constant"],[[1,None],[1,None]])["mismatched"],[["constant","counter"]])
        with self.assertRaises(ValueError):verify(cols,["constant","counter"],[[1,None],[None,None]])
        with self.assertRaises(ValueError):exact_matrix(cols+[cols[0]])
        with self.assertRaises(ValueError):exact_matrix([cols[0],dict(name="short",values=[1])])
    def test_native_records(self):
        for v in ("117","118"):
            rows=json.loads((Path(__file__).resolve().parent/f"spearman-matrix-{v}-observed.json").read_text())["cases"]
            self.assertEqual(len(rows),18)
            self.assertEqual(sum(len(r["raw_mismatches"]) for r in rows),270)
            self.assertTrue(all(r["corrected"] for r in rows))

    def test_compute_then_review_cli(self):
        import subprocess,sys,tempfile
        cols=[dict(name="counter",values=[2**60+i for i in range(4)]),
              dict(name="metric",values=[0,2,1,3])]
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/"input.json"
            p.write_text(json.dumps({"columns":cols}),encoding="utf-8")
            script=Path(__file__).resolve().parent/"spearman_matrix_receipt.py"
            res=subprocess.run([sys.executable,"-S",str(script),str(p),"--compute"],capture_output=True,check=True)
            calculated=json.loads(res.stdout)
            p.write_text(json.dumps(dict(columns=cols,**calculated)),encoding="utf-8")
            res=subprocess.run([sys.executable,"-S",str(script),str(p)],capture_output=True,check=True)
            self.assertTrue(json.loads(res.stdout)["accepted"])
