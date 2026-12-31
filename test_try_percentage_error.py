import unittest
from try_percentage_error import run
class Trial(unittest.TestCase):
    def test_actual_captured_rank_policy(self):
        r=run()
        self.assertEqual((r["captured_seed"],r["rows"],r["models"]),(3,111,3))
        self.assertEqual([v["exit"] for v in r["cases"]],[0,0,0,0,2,2])
        self.assertEqual([v["winners"] for v in r["cases"]],[["knn"],["ridge"],["knn"],["ridge"],None,None])
        self.assertTrue(r["files_unchanged"])
        self.assertEqual(r["model_fits_this_run"],0)
if __name__=="__main__":unittest.main()
