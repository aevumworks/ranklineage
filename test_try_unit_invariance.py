import unittest
from try_unit_invariance import run

class ReplayTests(unittest.TestCase):
    def test_actual_capture_and_contract_controls(self):
        r=run();self.assertEqual(r["versions"],2)
        self.assertEqual(r["model_fits_this_run"],0);self.assertTrue(r["files_unchanged"])
        self.assertEqual([x["exit"] for x in r["cases"]],[0,0,0,0,0,0,1,1,2,0,1,0,1,0,0,1,1,2])
        self.assertEqual([x["changed_ids"] for x in r["cases"] if x["case"] in ("axis0_7_default","axis1_7_default")],[[],[],["0","1","2"],["0","1","3"]])
if __name__=="__main__":unittest.main()
