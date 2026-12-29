import itertools,unittest
from special_order_receipt import select,review
class SpecialOrderTests(unittest.TestCase):
    def test_all_category_orders(self):
        values=[None,"-inf",-2**63,0,2**64-1,"+inf"]
        for direction,nulls in itertools.product(("asc","desc"),("first","last")):
            wanted=values[1:] if direction=="asc" else values[:0:-1]
            wanted=([None]+wanted) if nulls=="first" else (wanted+[None])
            for permutation in itertools.permutations(range(6)):
                plan={"order":[direction],"nulls":[nulls],"k":6,
                      "rows":[{"id":str(i),"scores":[values[i]]} for i in permutation]}
                self.assertEqual(select(plan),[str(values.index(v)) for v in wanted])
    def test_multikey_ties_and_wrong_tokens(self):
        p={"order":["asc","desc"],"nulls":["first","last"],"k":3,"rows":[
            {"id":"a","scores":["-inf",3]},{"id":"b","scores":[None,1]},
            {"id":"c","scores":[None,2]},{"id":"d","scores":[None,2]}]}
        self.assertEqual(select(p),["c","d","b"])
        self.assertFalse(review(p,["a","c","d"])["matched"])
        p["rows"][0]["scores"][0]=float("-inf")
        with self.assertRaises(ValueError):select(p)
