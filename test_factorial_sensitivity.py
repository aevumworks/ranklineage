import itertools,json,unittest,hashlib
from pathlib import Path
from factorial_sensitivity import calculate
def plan(fun):
    axes=[dict(name=x,levels=["0","1"]) for x in ("a","b")]
    rows=[dict(levels=list(map(str,k)),value=fun(*k)) for k in itertools.product(range(2),repeat=2)]
    return dict(axes=axes,rows=rows)
class FactorialTest(unittest.TestCase):
    def test_additive(self):
        self.assertEqual(calculate(plan(lambda a,b:a+2*b))["indices"],[
            {"axis":"a","first":"1/5","total":"1/5"},{"axis":"b","first":"4/5","total":"4/5"}])
    def test_pure_interaction(self):
        for r in calculate(plan(lambda a,b:(2*a-1)*(2*b-1)))["indices"]:
            self.assertEqual((r["first"],r["total"]),("0","1"))
    def test_refusal(self):
        with self.assertRaises(ValueError):calculate(plan(lambda a,b:1))
        p=plan(lambda a,b:a+b);p["rows"][-1]=p["rows"][0]
        with self.assertRaises(ValueError):calculate(p)
        p=plan(lambda a,b:a+b);p["rows"].pop()
        with self.assertRaises(ValueError):calculate(p)
    def test_order_and_native_evidence(self):
        d=Path(__file__).with_name("factorial-sensitivity-demo")
        approved=json.loads((d/"approved.json").read_text());expected=json.loads((d/"result.json").read_text())
        self.assertEqual(expected.pop("plan_sha256"),hashlib.sha256((d/"approved.json").read_bytes()).hexdigest())
        self.assertEqual(calculate(approved),expected)
        approved["rows"].reverse();self.assertEqual(calculate(approved),expected)
        for tag in ("117","118"):
            rows=json.loads(Path(__file__).with_name(f"factorial-sensitivity-{tag}-observed.json").read_text())["observations"]
            self.assertEqual(len(rows),20)
            self.assertTrue(all(r["evaluations"]==r["n"]*(len(r["levels"])+2) for r in rows))
            self.assertLess(max(r["max_abs_error"] for r in rows if r["n"]==2048),0.01)
