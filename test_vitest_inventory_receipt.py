import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from vitest_inventory_receipt import reconcile
from test_vitest_eval_receipt import fixture


def plan():
    return {"tests":[{"file":"a.test.js","ancestorTitles":["0"],"title":"case","policy":"execute"},
                     {"file":"a.test.js","ancestorTitles":["1"],"title":"case","policy":"skip"}]}


def report(root,statuses):
    r=fixture(statuses)
    r["testResults"][0]["name"]=root+"/a.test.js"
    return r


class InventoryTests(unittest.TestCase):
    def test_missing_or_policy_mismatch_without_test_failures(self):
        p=plan();root="/work/repo"
        self.assertTrue(reconcile(p,report(root,["passed","skipped"]),root)["accepted"])
        r=reconcile(p,report(root,["passed"]),root)
        self.assertFalse(r["accepted"]);self.assertEqual(r["missing_tests"],1)
        self.assertTrue(r["report"]["all_assertions_executed_and_passed"])
        r=reconcile(p,report(root,["skipped","skipped"]),root)
        self.assertFalse(r["accepted"]);self.assertEqual(r["required_not_executed"],1)
        self.assertEqual(r["policy_mismatches"],1)
        windows=r"C:\work\repo"
        self.assertTrue(reconcile(p,report(windows,["passed","skipped"]),windows)["accepted"])
    def test_ambiguous_or_external_rosters(self):
        p=plan();root="/work/repo";r=report(root,["passed","skipped"])
        with self.assertRaises(ValueError):reconcile(p,r,"/work/other")
        bad=copy.deepcopy(p);bad["tests"].append(bad["tests"][0])
        with self.assertRaises(ValueError):reconcile(bad,r,root)
        bad=copy.deepcopy(p);bad["tests"][0]["file"]="../a.test.js"
        with self.assertRaises(ValueError):reconcile(bad,r,root)
    def test_cli_verify_both_pins(self):
        with TemporaryDirectory() as d:
            root=Path(d);p=root/"plan.json";r=root/"report.json"
            raw=json.dumps(plan()).encode();p.write_bytes(raw)
            body=json.dumps(report(str(root),["passed","skipped"])).encode();r.write_bytes(body)
            cmd=[sys.executable,"-S","-B",str(Path(__file__).with_name("vitest_inventory_receipt.py")),str(p),str(r),
                 "--plan-sha256",hashlib.sha256(raw).hexdigest(),"--report-sha256",hashlib.sha256(body).hexdigest(),"--report-root",str(root)]
            good=subprocess.run(cmd,capture_output=True,text=True)
            self.assertEqual(good.returncode,0,good.stderr)
            self.assertEqual(p.read_bytes(),raw);self.assertEqual(r.read_bytes(),body)
            r.write_bytes(body+b"\n")
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
if __name__=="__main__":unittest.main()
