import hashlib,itertools,json
from pathlib import Path
import subprocess,sys,tempfile,unittest
from sparse_weighted_quantile import quantiles


def expanded(plan):
    result=[]
    for col in plan["columns"]:
        coords=dict(col)
        values=sorted(v for i,w in enumerate(plan["weights"])
                      if i in coords or plan["implicit_zero_policy"]=="include"
                      for v in [coords.get(i,0)]*w)
        result.append([values[max(0,(a*len(values)+b-1)//b-1)] for a,b in plan["probabilities"]] if values else None)
    return result


class SparseWeightedQuantile(unittest.TestCase):
    def test_exact_small_cases(self):
        for weights,positions,policy in itertools.product(itertools.product(range(3),repeat=3),
                    itertools.product((None,-2,0,5),repeat=3),("include","ignore")):
            plan={"weights":list(weights),"columns":[[[i,v] for i,v in enumerate(positions) if v is not None]],
                  "probabilities":[[0,1],[1,4],[1,2],[3,4],[1,1]],"implicit_zero_policy":policy}
            self.assertEqual(quantiles(plan)["quantiles"],expanded(plan))

    def test_explicit_zero_and_invalid(self):
        p={"weights":[0,3,4],"columns":[[[1,0]],[],[[2,5]]],"probabilities":[[0,1],[1,1]],"implicit_zero_policy":"ignore"}
        self.assertEqual(quantiles(p)["quantiles"],[[0,0],None,[5,5]])
        for bad in ([[[1,0],[1,2]]],[[[3,0]]],[[[1,True]]]):
            with self.assertRaises(ValueError):quantiles(dict(p,columns=bad))
        with self.assertRaises(ValueError):quantiles(dict(p,probabilities=[[2,1]]))

    def test_cli_pin(self):
        p={"weights":[2,3],"columns":[[[1,5]]],"probabilities":[[1,2]],"implicit_zero_policy":"include"}
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"plan.json";raw=json.dumps(p).encode();f.write_bytes(raw)
            cmd=[sys.executable,"-S","-B",str(Path(__file__).with_name("sparse_weighted_quantile.py")),str(f),"--plan-sha256",hashlib.sha256(raw).hexdigest()]
            r=subprocess.run(cmd,capture_output=True)
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertEqual(json.loads(r.stdout)["quantiles"],[[5]])
            cmd[-1]="0"*64
            r=subprocess.run(cmd,capture_output=True)
            self.assertEqual((r.returncode,r.stdout),(2,b""))
