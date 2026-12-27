import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from fit_roster_receipt import review

ROOT=Path(__file__).resolve().parent


class FitRosterTests(unittest.TestCase):
    def test_same_counts_do_not_establish_train_only_membership(self):
        approved={"train_ids":["a","b"],"test_ids":["c","d"],"stages":["scale","fit"]}
        obs={"stages":[{"stage":"scale","fit_ids":["b","a"]},{"stage":"fit","fit_ids":["a","b"]}]}
        self.assertTrue(review(approved,obs)["matched"])
        bad=copy.deepcopy(obs);bad["stages"][0]["fit_ids"]=["a","c"]
        r=review(approved,bad)
        self.assertFalse(r["matched"])
        scale=next(x for x in r["stages"] if x["stage"]=="scale")
        self.assertEqual((scale["fit_rows"],scale["missing_train_rows"],scale["heldout_fit_rows"]),(2,1,1))
        self.assertFalse(review(approved,{"stages":obs["stages"][1:]})["matched"])
        extra=copy.deepcopy(obs);extra["stages"].append({"stage":"other","fit_ids":["a","b"]})
        self.assertEqual(review(approved,extra)["unexpected_stages"],1)
        with self.assertRaises(ValueError):review(approved,{"stages":[obs["stages"][0]]*2})
        duplicate=copy.deepcopy(obs);duplicate["stages"][0]["fit_ids"]=["a","a"]
        with self.assertRaises(ValueError):review(approved,duplicate)

    def test_cli_redacts_row_ids_and_distinguishes_unavailable(self):
        approved={"train_ids":["private_train"],"test_ids":["private_test"],"stages":["scale"]}
        with tempfile.TemporaryDirectory() as tmp:
            a=Path(tmp)/"a.json";b=Path(tmp)/"b.json";a.write_text(json.dumps(approved))
            cmd=[sys.executable,"-B",str(ROOT/"fit_roster_receipt.py"),str(a),str(b)]
            for ids,expected in [(["private_train"],0),(["private_test"],1),(["private_train"]*2,2)]:
                b.write_text(json.dumps({"stages":[{"stage":"scale","fit_ids":ids}]}))
                r=subprocess.run(cmd,capture_output=True,timeout=15)
                self.assertEqual(r.returncode,expected,r.stderr)
                self.assertNotIn(b"private_",r.stdout+r.stderr)

    def test_native_preprocessing_fit_receipt(self):
        try:
            import sklearn,numpy,pandas
        except ImportError:
            self.skipTest("native sklearn and pandas replay dependencies")
        if (sklearn.__version__,numpy.__version__,pandas.__version__)!=("1.8.0","2.3.5","2.2.3"):
            self.skipTest("pinned scientific package versions")
        from preprocessing_fit_replay import replay
        result=replay()
        expected=json.loads((ROOT/"preprocessing-fit-observed.json").read_text(encoding="utf8"))
        self.assertEqual(result,expected)
        self.assertEqual(len(result["cases"]),10)
        reversals=[c for c in result["cases"] if {v["winner"] for v in c["variants"].values()}=={"1","9"}]
        self.assertEqual([(c["dataset"],c["seed"]) for c in reversals],[("digits",11)])
        for c in result["cases"]:
            self.assertTrue(c["variants"]["train_only"]["fit_receipt"]["matched"])
            self.assertFalse(c["variants"]["global_feature_fit"]["fit_receipt"]["matched"])
