import itertools
import unittest
from feature_overlap import audit,nonoverlap_training_positions


class OverlapTest(unittest.TestCase):
    def test_exact_row_and_unique_key_counts_independent_of_order(self):
        a=[("a",),("a",),("b",),("c",)];b=[("b",),("b",),("a",),("d",)]
        r=audit(a,b)
        self.assertEqual((r["shared_keys"],r["train_overlap_rows"],r["test_overlap_rows"]),(2,3,3))
        self.assertEqual(nonoverlap_training_positions(a,b),[3])
        self.assertEqual(audit([a[3]],b)["shared_keys"],0)

    def test_exhaustive_small_sequences(self):
        for n,m in itertools.product(range(1,5),repeat=2):
            for a,b in itertools.product(itertools.product("abc",repeat=n),itertools.product("abc",repeat=m)):
                r=audit(a,b)
                self.assertEqual(r["shared_keys"],len(set(a)&set(b)))
                self.assertEqual(r["train_overlap_rows"],sum(any(k==x for x in b) for k in a))
                self.assertEqual(r["test_overlap_rows"],sum(any(k==x for x in a) for k in b))
                self.assertEqual(nonoverlap_training_positions(a,b),[i for i,k in enumerate(a) if k not in b])

    def test_empty_split_rejected(self):
        for a,b in [([],["a"]),(["a"],[])]:
            with self.assertRaises(ValueError):audit(a,b)


if __name__=="__main__":unittest.main()
