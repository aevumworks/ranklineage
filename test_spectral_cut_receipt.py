import random
import unittest
from spectral_cut_receipt import inertia,review

class SpectralCutTests(unittest.TestCase):
    def test_zero_diagonal_and_exact_guard(self):
        self.assertEqual(inertia([[0,1],[1,0]],0),{"above":1,"below":1,"equal":0})
        p={"matrix":[[4,1],[1,4]],"cut":4,"guard":"1/4","k":1}
        self.assertTrue(review(p,[5])["match"])
        self.assertFalse(review(p,[3])["match"])
        with self.assertRaises(ValueError):review(dict(p,cut=3),[5])

    def test_known_congruence_inertia(self):
        rng=random.Random(7)
        for _ in range(40):
            n=6;d=[1,2,-1,-3,0,0]
            l=[[int(i==j) if i<=j else rng.randint(-3,3) for j in range(n)] for i in range(n)]
            a=[[sum(l[i][k]*d[k]*l[j][k] for k in range(n)) for j in range(n)] for i in range(n)]
            self.assertEqual(inertia(a,0),{"above":2,"below":2,"equal":2})

    def test_invalid(self):
        with self.assertRaises(ValueError):inertia([[1,3],[2,1]],0)
        with self.assertRaises(ValueError):inertia([[1]],"1e9")

if __name__=="__main__":unittest.main()
