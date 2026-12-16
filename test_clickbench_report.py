from fractions import Fraction
import unittest
from clickbench import QUERIES
from clickbench_report import omissions

class OmissionAuditTests(unittest.TestCase):
    def test_jackknife_can_change_rank(self):
        profiles={"a":{"result":[[1]+[0]*2]*QUERIES},
                  "b":{"result":[[Fraction(1,2),0,0]]*(QUERIES-1)+[[10**18,0,0]]}}
        r=omissions(profiles,False)
        self.assertEqual(r["full_query_winners"],["a"])
        self.assertEqual(r["winner_changes"],{f"Q{QUERIES-1}":["b"]})
        self.assertEqual(r["winner_counts"],{"a":QUERIES-1,"b":1})
