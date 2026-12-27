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

    def test_fold_labels_and_missing_fold_are_independent(self):
        from fit_roster_receipt import review_folds
        approved={"folds":[{"fold":"a","train_ids":["x"],"test_ids":["y"],"stages":["fit"]},
                           {"fold":"b","train_ids":["y"],"test_ids":["x"],"stages":["fit"]}]}
        observed={"folds":[{"fold":"a","stages":[{"stage":"fit","fit_ids":["x"]}]},
                           {"fold":"b","stages":[{"stage":"fit","fit_ids":["y"]}]}]}
        self.assertTrue(review_folds(approved,observed)["matched"])
        swapped=copy.deepcopy(observed);swapped["folds"][0]["fold"]="b";swapped["folds"][1]["fold"]="a"
        self.assertFalse(review_folds(approved,swapped)["matched"])
        self.assertFalse(review_folds(approved,{"folds":[observed["folds"][0]]})["matched"])
        with self.assertRaises(ValueError):review_folds(approved,{"folds":[observed["folds"][0]]*2})

    def test_native_crossval_pipeline_fit_rosters(self):
        try:
            import sklearn,numpy,pandas
        except ImportError:
            self.skipTest("native sklearn and pandas replay dependencies")
        if (sklearn.__version__,numpy.__version__,pandas.__version__)!=("1.8.0","2.3.5","2.2.3"):
            self.skipTest("pinned scientific package versions")
        from crossval_fit_replay import replay
        result=replay()
        self.assertEqual(result,json.loads((ROOT/"crossval-fit-observed.json").read_text(encoding="utf8")))
        self.assertTrue(all(f["prediction_changes"]==0 and f["returned_cv_accuracy_matches"] for f in result["folds"]))
        self.assertTrue(result["receipts"]["actual_pipeline"]["matched"])
        self.assertFalse(result["receipts"]["equal_count_contamination"]["matched"])
        self.assertFalse(result["receipts"]["swapped_fold_identity"]["matched"])
        for f in result["receipts"]["equal_count_contamination"]["folds"]:
            scale=next(s for s in f["stages"] if s["stage"]=="scale")
            self.assertEqual(scale["fit_rows"],f["approved_train_rows"])
            self.assertEqual(scale["heldout_fit_rows"],10)
