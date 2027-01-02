import copy,hashlib,itertools,json,unittest
from pathlib import Path
from factorial_weighted import calculate
from factorial_sensitivity import calculate as uniform
def plan(weights,fun):
    axes=[dict(name=x,levels=["0","1"],weights=w) for x,w in zip(("a","b"),weights)]
    rows=[dict(levels=list(map(str,k)),value=fun(*k)) for k in itertools.product(range(2),repeat=2)]
    return dict(axes=axes,rows=rows)
class WeightedTest(unittest.TestCase):
    def test_analytic_additive(self):
        p=plan([[1,3],[2,1]],lambda a,b:(2*a-1)+2*(2*b-1))
        self.assertEqual(calculate(p)["indices"],[dict(axis="a",first="27/155",total="27/155"),dict(axis="b",first="128/155",total="128/155")])
        p["axes"][0]["weights"]=[10,30]
        self.assertEqual(calculate(p)["indices"][0]["first"],"27/155")
    def test_uniform_compatibility(self):
        for f in (lambda a,b:a+2*b,lambda a,b:(2*a-1)*(2*b-1)):
            p=plan([[3,3],[7,7]],f)
            q=copy.deepcopy(p)
            for a in q["axes"]:del a["weights"]
            self.assertEqual(calculate(p)["indices"],uniform(q)["indices"])
    def test_invalid_weights(self):
        for w in ([1,0],[1,True],[1,-1],[1,1.5],[1,1000001],[1]):
            with self.assertRaises(ValueError):calculate(plan([w,[1,1]],lambda a,b:a+b))
        with self.assertRaises(ValueError):calculate(plan([[1,2],[1,1]],lambda a,b:7))
    def test_large_mass_without_replication(self):
        # 4096 actual grid rows, product mass 10**72, no replicated rows.
        axes=[dict(name=f"x{i}",levels=["0","1"],weights=[999999,1]) for i in range(12)]
        rows=[dict(levels=list(map(str,k)),value=sum(k)) for k in itertools.product(range(2),repeat=12)]
        result=calculate(dict(axes=axes,rows=rows))
        self.assertEqual(result["rows"],4096)
        self.assertTrue(all((r["first"],r["total"])==("1/12","1/12") for r in result["indices"]))
    def test_demo_and_native_captures(self):
        d=Path(__file__).with_name("factorial-weighted-demo")
        raw=(d/"approved.json").read_bytes();p=json.loads(raw)
        result=json.loads((d/"result.json").read_text())
        self.assertEqual(result.pop("plan_sha256"),hashlib.sha256(raw).hexdigest())
        self.assertEqual(calculate(p),result)
        p["rows"].reverse();self.assertEqual(calculate(p),result)
        for tag in ("117","118"):
            rows=json.loads(Path(__file__).with_name(f"factorial-weighted-{tag}-observed.json").read_text())["observations"]
            self.assertEqual(len(rows),20)
            self.assertTrue(all(r["evaluations"]==r["n"]*(len(r["weights"])+2) for r in rows))
            self.assertLess(max(r["max_abs_error"] for r in rows if r["n"]==2048),0.02)
