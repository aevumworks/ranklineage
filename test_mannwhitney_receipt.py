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
