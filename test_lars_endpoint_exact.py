import unittest
from fractions import Fraction
from lars_endpoint_exact import solve,check

class ExactEndpointTests(unittest.TestCase):
    def test_known_rational_solution(self):
        r=solve([[1,0],[1,1],[1,2]],[1,2,4])
        self.assertEqual(r[2],[Fraction(5,6),Fraction(7,3),Fraction(23,6)])
        self.assertTrue(check(r,[5/6,7/3,23/6])["accepted"])
        self.assertFalse(check(r,[1,2,4])["accepted"])
    def test_orthogonal_residual_alone_is_not_prediction_identity(self):
        r=solve([[1],[1],[1]],[2,2,2])
        result=check(r,[1,2,3])
        self.assertTrue(result["normal_equation_accepted"])
        self.assertFalse(result["prediction_accepted"])
        self.assertFalse(result["accepted"])
    def test_duplicate_column_refuses_rank_deficiency(self):
        with self.assertRaises(ValueError):solve([[1,1],[2,2]],[1,2])
        with self.assertRaises(ValueError):solve([[True],[1]],[1,2])
        with self.assertRaises(ValueError):solve([[float("nan")],[1]],[1,2])
        with self.assertRaises(ValueError):check(solve([[1],[2]],[1,2]),[1])
if __name__=="__main__":unittest.main()
