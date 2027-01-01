import hashlib,json,unittest
from temporal_split_receipt import assess
def plan(gap=0):
    return {"schema":"temporal-split-v1","minimum_gap_ticks":gap,"rows":[
        {"id":"a","prediction_tick":1,"label_available_tick":4},
        {"id":"b","prediction_tick":3,"label_available_tick":3},
        {"id":"c","prediction_tick":5,"label_available_tick":7},
        {"id":"d","prediction_tick":5,"label_available_tick":5}]}
def check(p,train,test):
    a=json.dumps(p).encode();s=json.dumps({"schema":"temporal-folds-v1","folds":[{"id":"one","train":train,"test":test}]}).encode()
    return assess(a,s,hashlib.sha256(a).hexdigest())
class TestTemporal(unittest.TestCase):
    def test_strict_boundary(self):
        self.assertTrue(check(plan(),["a","b"],["c","d"])["matches"])
        r=check(plan(1),["a","b"],["c","d"]);self.assertEqual(r["folds"][0]["late_label_rows"],1)
    def test_same_timestamp(self):
        r=check(plan(),["c"],["d"]);self.assertEqual(r["folds"][0]["same_or_future_prediction_rows"],1)
    def test_overlap(self):
        r=check(plan(),["a","c"],["c"]);self.assertEqual(r["folds"][0]["overlapping_ids"],1)
    def test_unknown_duplicate_and_empty(self):
        for ids in (["missing"],["a","a"],[]):
            with self.assertRaises(ValueError):check(plan(),ids,["c"])
    def test_available_before_prediction_rejected(self):
        p=plan();p["rows"][0]["label_available_tick"]=0
        with self.assertRaises(ValueError):check(p,["a"],["c"])
    def test_wrong_pin(self):
        a=json.dumps(plan()).encode()
        s=json.dumps({"schema":"temporal-folds-v1","folds":[{"id":"one","train":["a"],"test":["c"]}]}).encode()
        with self.assertRaises(ValueError):assess(a,s,"0"*64)
