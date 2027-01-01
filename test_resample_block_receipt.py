import unittest
from resample_block_receipt import review
class ResampleBlockTests(unittest.TestCase):
    def setUp(self):
        self.plan={"worker_ids":["a","b","c"],"draws_per_worker":2,"context_sha256":"a"*64}
        self.rows=[{"worker_id":i,"draws":2,"context_sha256":"a"*64,"sha256":k*64} for i,k in zip("abc","123")]
    def test_distinct_and_exact_duplicates(self):
        self.assertTrue(review(self.plan,self.rows)["all_declared_blocks_distinct"])
        self.rows[2]["sha256"]=self.rows[0]["sha256"]
        r=review(self.plan,self.rows[::-1]);self.assertTrue(r["complete"]);self.assertFalse(r["all_declared_blocks_distinct"])
        self.assertEqual(r["duplicate_full_blocks"],[["a","c"]])
    def test_missing_and_mismatched_context(self):
        self.rows[1]["context_sha256"]="b"*64
        r=review(self.plan,self.rows[:2]);self.assertEqual(r["missing_workers"],["c"]);self.assertEqual(r["mismatched_workers"],["b"])
        self.assertFalse(r["complete"])
    def test_reject_ambiguous_ids(self):
        for rows in [self.rows+[self.rows[0]],self.rows+[dict(self.rows[0],worker_id="d")]]:
            with self.assertRaises(ValueError):review(self.plan,rows)
        self.plan["worker_ids"]=["a","a"]
        with self.assertRaises(ValueError):review(self.plan,self.rows)
