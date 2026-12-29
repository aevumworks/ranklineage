from itertools import product
import random
import unittest
from nullable_topk_receipt import select
from nullable_topk_partition import select_partitioned,review_partitioned


class PartitionTests(unittest.TestCase):
    def test_all_binary_partitions_and_global_ties(self):
        ids=[f"r{i}" for i in range(8)]
        tested=0
        for order in (["asc","desc"],["desc","asc"]):
            for k in (1,2,4,8):
                for assigned in range(1,255):
                    shards=[[x for i,x in enumerate(ids) if assigned>>i&1],
                            [x for i,x in enumerate(ids) if not (assigned>>i&1)]]
                    # Reverse each roster and shard order to stress global ordinal.
                    shards=[s[::-1] for s in shards[::-1]]
                    rows=[{"id":i,"scores":[None if j%3==0 else j//4,1]} for j,i in enumerate(ids)]
                    plan={"order":order,"k":k,"rows":rows}
                    result=select_partitioned(plan,shards)
                    self.assertEqual(result["merged_ids"],select(plan))
                    tested+=1
        self.assertEqual(tested,2032)

    def test_random_shards_and_local_receipts(self):
        rng=random.Random(2103)
        for _ in range(64):
            rows=[{"id":str(i),"scores":[rng.choice([None,2**53,2**53+1,0]),rng.choice([None,-1,0,2**64-1])]} for i in range(101)]
            ids=[x["id"] for x in rows];rng.shuffle(ids)
            shards=[ids[i::7] for i in range(7)];rng.shuffle(shards)
            plan={"order":["asc","desc"],"k":5,"rows":rows}
            result=select_partitioned(plan,shards)
            self.assertEqual(result["merged_ids"],select(plan))
            self.assertTrue(review_partitioned(plan,shards,result["local_ids"],result["merged_ids"])["matched"])
            # Corrupt a local roster even when final roster is correct.
            bad=[x[:] for x in result["local_ids"]];bad[0]=bad[0][::-1]
            r=review_partitioned(plan,shards,bad,result["merged_ids"])
            self.assertFalse(r["matched"]);self.assertTrue(r["global_receipt"]["matched"])

    def test_missing_duplicate_and_unknown_shards(self):
        plan={"order":["asc"],"k":1,"rows":[{"id":"a","scores":[0]},{"id":"b","scores":[0]}]}
        for bad in ([["a"]],[["a"],["a","b"]],[["a"],["c"]],[[],["a","b"]]):
            with self.assertRaises(ValueError):select_partitioned(plan,bad)
        # Naive local tie order would choose b; the global ordinal chooses a.
        self.assertEqual(select_partitioned(plan,[["b"],["a"]])["merged_ids"],["a"])
if __name__=="__main__":unittest.main()
