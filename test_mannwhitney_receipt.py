import itertools,unittest
from mannwhitney_receipt import reference

class MannWhitneyTests(unittest.TestCase):
    def test_pair_oracle_and_swap(self):
        samples=[x for n in (1,2,3) for x in itertools.product((-1,0,1),repeat=n)]
        for a in samples:
            for b in samples:
                got=reference(a,b)
                want=sum(2*(x>y)+(x==y) for x in a for y in b)
                self.assertEqual(got["twice_u"],want)
                swapped=reference(b,a)
                self.assertEqual(want+swapped["twice_u"],2*len(a)*len(b))
                self.assertEqual(got["pvalue"],swapped["pvalue"])
                self.assertEqual(got,reference(a[::-1],b[::-1]))
    def test_degenerate_and_separated(self):
        self.assertEqual(reference([0]*11587,[0]*11587)["twice_u"],11587**2)
        self.assertIsNone(reference([0]*11587,[0]*11587)["pvalue"])
        self.assertEqual(reference([1],[0])["pvalue"],1)
        self.assertLess(reference([1]*10,[0]*10)["pvalue"],.001)
    def test_refuses_invalid(self):
        for a in ([],[True],[1.5],[2**24+1]):
            with self.assertRaises(ValueError):reference(a,[0])

    def test_frequency_receipt_and_strict_identity(self):
        import hashlib,json
        from mannwhitney_receipt import review
        def encoded(x):return json.dumps(x,sort_keys=True).encode()
        plan=encoded({"x":[[0,11587]],"y":[[0,11587]]})
        pin=hashlib.sha256(plan).hexdigest()
        good={"plan_sha256":pin,"twice_u":11587**2,"pvalue_hex":None}
        self.assertTrue(review(plan,encoded(good),pin)["matched"])
        self.assertFalse(review(plan,encoded(good|{"pvalue_hex":(0.).hex()}),pin)["matched"])
        self.assertFalse(review(plan,encoded(good|{"twice_u":134258544}),pin)["matched"])
        for bad in (good|{"plan_sha256":"0"*64},good|{"twice_u":True},good|{"pvalue_hex":"nan"},good|{"pvalue_hex":"0x1.0p+1"}):
            with self.assertRaises(ValueError):review(plan,encoded(bad),pin)
        for bad in ({"x":[[0,1],[0,1]],"y":[[0,1]]},{"x":[[0,200001]],"y":[[0,1]]},{"x":[[True,1]],"y":[[0,1]]}):
            raw=encoded(bad);newpin=hashlib.sha256(raw).hexdigest()
            with self.assertRaises(ValueError):review(raw,encoded(good|{"plan_sha256":newpin}),newpin)
        with self.assertRaises(ValueError):review(plan,encoded(good),"0"*64)
        with self.assertRaises(ValueError):review(plan,b'{"twice_u":1,"twice_u":2}',pin)

    def test_frequency_matches_raw(self):
        import hashlib,json
        from collections import Counter
        from mannwhitney_receipt import review
        for a,b in (([1,1,2],[2,3,3]),([1]*20,[0]*20),([1,2],[1,2])):
            r=reference(a,b);plan=json.dumps({"x":list(Counter(a).items()),"y":list(Counter(b).items())}).encode()
            pin=hashlib.sha256(plan).hexdigest();p=r["pvalue"]
            observed=json.dumps({"plan_sha256":pin,"twice_u":r["twice_u"],"pvalue_hex":p.hex()}).encode()
            self.assertEqual(review(plan,observed,pin)["expected"],r)

    def test_approved_threshold_independent_of_numeric_tolerance(self):
        import hashlib,json
        from mannwhitney_receipt import review
        plan={"x":[[0,3310],[1,795]],"y":[[0,3379],[1,726]],
              "decision":{"threshold":"0.05","guard_band":"0.000000000001"}}
        def run(policy,p):
            raw=json.dumps(policy).encode();pin=hashlib.sha256(raw).hexdigest()
            observed=json.dumps({"plan_sha256":pin,"twice_u":17134270,"pvalue_hex":p.hex()}).encode()
            return review(raw,observed,pin)
        r=run(plan,0.04999999)
        self.assertTrue(r["p_matches"]);self.assertFalse(r["matched"])
        self.assertEqual((r["reference_decision"],r["observed_decision"]),("not_below","below"))
        self.assertTrue(run(plan,0.05000032217891607)["matched"])
        guarded=plan|{"decision":{"threshold":"0.05","guard_band":"0.000001"}}
        self.assertEqual(run(guarded,0.05000032217891607)["reference_decision"],"indeterminate")
        self.assertFalse(run(guarded,0.05000032217891607)["matched"])
        for bad in ({"threshold":0.05,"guard_band":"0.000001"},{"threshold":"0.05","guard_band":"0.0"},{"threshold":"0.05","guard_band":"0.1"}):
            with self.assertRaises(ValueError):run(plan|{"decision":bad},0.05)

    def test_native_report_preserves_counts_and_decisions(self):
        import copy,json
        from pathlib import Path
        from mannwhitney_swap_compare import compare
        report=json.loads(Path(__file__).with_name("mannwhitney-swap-118-observed.json").read_text())
        changed=copy.deepcopy(report)
        changed["examples"][0]["p"][0]+=1e-9
        self.assertTrue(compare(changed,report))
        changed["examples"][0]["p"][0]=0.050000001
        self.assertFalse(compare(changed,report))
        changed=copy.deepcopy(report);changed["counts"]["float32-decision-different"]-=1
        self.assertFalse(compare(changed,report))

class HostedSwapReplayTests(unittest.TestCase):
    def test_second_observed_host_report_keeps_original_tolerance(self):
        import copy,json,subprocess,sys,tempfile
        from pathlib import Path
        from mannwhitney_swap_compare import compare
        root=Path(__file__).resolve().parent
        original=root/"mannwhitney-swap-118-observed.json"
        hosted=root/"mannwhitney-swap-118-hosted-observed.json"
        a,b=(json.loads(p.read_text()) for p in (original,hosted))
        self.assertEqual(a["counts"],b["counts"])
        self.assertFalse(compare(b,a))
        self.assertTrue(compare(b,b))
        edit=copy.deepcopy(b);edit["examples"][0]["p"][0]=0.050000001
        self.assertFalse(compare(edit,a));self.assertFalse(compare(edit,b))
        edit=copy.deepcopy(b);edit["counts"]["float32-decision-different"]-=1
        self.assertFalse(compare(edit,a));self.assertFalse(compare(edit,b))
        cmd=[sys.executable,"-S","-B",str(root/"mannwhitney_swap_compare.py"),str(hosted),str(original)]
        self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,1)
        self.assertEqual(subprocess.run(cmd+[str(hosted)],capture_output=True).returncode,0)

class BinaryConditionalTests(unittest.TestCase):
    def test_small_binary_rosters_against_full_enumeration(self):
        from itertools import combinations
        from fractions import Fraction
        from mannwhitney_binary_conditional import exact
        for n in range(1,5):
            for x in range(n+1):
                for y in range(n+1):
                    pooled=[1]*(x+y)+[0]*(2*n-x-y)
                    observed=abs(x-y)
                    allocations=list(combinations(range(2*n),n))
                    tail=sum(abs(2*sum(pooled[i] for i in a)-x-y)>=observed for a in allocations)
                    r=exact(n,x,y)
                    self.assertEqual(r["assignments"],len(allocations))
                    self.assertEqual(Fraction(r["p"]),Fraction(tail,len(allocations)))
                    self.assertEqual(r["p"],exact(n,y,x)["p"])
        self.assertGreater(float(Fraction(exact(100,57,43)["p"])),.05)
        with self.assertRaises(ValueError):exact(1025,1,1)
