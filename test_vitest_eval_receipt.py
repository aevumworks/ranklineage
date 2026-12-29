import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from vitest_eval_receipt import review


def fixture(statuses,*,success=True,file_status="passed"):
    return {"success":success,"numPassedTests":statuses.count("passed"),
            "numFailedTests":statuses.count("failed"),"numPendingTests":statuses.count("skipped")+statuses.count("pending"),
            "numTodoTests":statuses.count("todo"),"numTotalTests":len(statuses),
            "testResults":[{"name":"fixture.test.js","status":file_status,
                            "assertionResults":[{"title":"case","ancestorTitles":[str(i)],"status":s} for i,s in enumerate(statuses)]}]}


class VitestReceiptTests(unittest.TestCase):
    def test_separate_status_and_no_denominator(self):
        r=review(fixture(["passed","skipped","todo"]))
        self.assertEqual(r["executed_pass_rate"],"1")
        self.assertEqual((r["failed"],r["skipped"],r["todo"]),(0,1,1))
        self.assertTrue(r["all_attempted_passed"])
        self.assertFalse(r["all_assertions_executed_and_passed"])
        r=review(fixture(["skipped","todo"]))
        self.assertIsNone(r["executed_pass_rate"]);self.assertFalse(r["all_attempted_passed"])
        r=review(fixture(["skipped"],success=False,file_status="failed"))
        self.assertEqual(r["failed_files_without_failed_assertion"],1)
        self.assertIsNone(r["executed_pass_rate"])
        self.assertFalse(r["all_attempted_passed"])
    def test_inconsistency_and_ambiguous_identity_refused(self):
        src=fixture(["passed","failed"],success=False,file_status="failed")
        for edit in ("duplicate","count","unknown","false_success"):
            r=copy.deepcopy(src)
            if edit=="duplicate":r["testResults"][0]["assertionResults"][1]["ancestorTitles"]=["0"]
            elif edit=="count":r["numPassedTests"]=2
            elif edit=="unknown":r["testResults"][0]["assertionResults"][1]["status"]="unknown"
            else:r["success"]=True
            with self.assertRaises(ValueError):review(r)
    def test_cli_pinned_failed_report_is_readable(self):
        data=json.dumps(fixture(["failed"],success=False,file_status="failed")).encode()
        with TemporaryDirectory() as td:
            p=Path(td)/"report.json";p.write_bytes(data)
            cmd=[sys.executable,"-S","-B",str(Path(__file__).with_name("vitest_eval_receipt.py")),str(p),"--report-sha256",hashlib.sha256(data).hexdigest()]
            r=subprocess.run(cmd,capture_output=True,text=True)
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertEqual(json.loads(r.stdout)["failed"],1)
            self.assertEqual(p.read_bytes(),data)
            self.assertEqual(subprocess.run(cmd[:-1]+["0"*64],capture_output=True).returncode,2)
if __name__=="__main__":unittest.main()
