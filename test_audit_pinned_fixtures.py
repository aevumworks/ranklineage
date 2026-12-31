import hashlib,shutil,subprocess,tempfile,unittest
from pathlib import Path
from audit_pinned_fixtures import audit

@unittest.skipUnless(shutil.which("git"),"native Git required")
class FixtureAuditTests(unittest.TestCase):
    def test_pin_is_checked_against_index_before_windows_translation(self):
        with tempfile.TemporaryDirectory(prefix="fixture checkout ") as d:
            p=Path(d);subprocess.run(["git","init","-q",str(p)],check=True)
            def git(*args):subprocess.run(["git","-C",str(p),*args],check=True,capture_output=True)
            git("config","core.autocrlf","true")
            raw=b'{"fixture":1}\n';sha=hashlib.sha256(raw).hexdigest()
            (p/"capture.json").write_bytes(raw)
            (p/"demo.py").write_text("PIN="+repr(sha)+"\n")
            git("add",".")
            (p/"capture.json").unlink();git("checkout-index","-a","-f")
            r=audit(p);self.assertEqual(r["matched_files"],1)
            self.assertFalse(r["files"][0]["protected"])
            self.assertFalse(r["files"][0]["checkout_matches"])
            (p/".gitattributes").write_text("/capture.json -text\n")
            git("add",".gitattributes");(p/"capture.json").unlink();git("checkout-index","-a","-f")
            self.assertTrue(audit(p)["matches"])
            self.assertEqual((p/"capture.json").read_bytes(),raw)
            (p/"capture.json").write_bytes(raw+b" ")
            self.assertFalse(audit(p)["files"][0]["checkout_matches"])
    def test_approved_roster_detects_disappearing_digest_in_index(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);subprocess.run(["git","init","-q",str(p)],check=True)
            raws={"a.json":b"{}\n","b.json":b"[]\n"}
            approved={"version":1,"files":[{"path":k,"sha256":hashlib.sha256(v).hexdigest()} for k,v in raws.items()]}
            for k,v in raws.items():(p/k).write_bytes(v)
            (p/"demo.py").write_text(repr([x["sha256"] for x in approved["files"]]))
            (p/".gitattributes").write_text("*.json -text\n")
            def stage():subprocess.run(["git","-C",str(p),"add","."],check=True,capture_output=True)
            stage();self.assertTrue(audit(p,approved)["matches"])
            (p/"a.json").write_bytes(b'{"wrong":1}\n');stage()
            self.assertTrue(audit(p)["matches"])
            result=audit(p,approved)
            self.assertFalse(result["matches"])
            self.assertEqual(result["roster_missing_or_changed"],["a.json"])
            self.assertEqual(result["roster_unlisted"],[])

if __name__=="__main__":unittest.main()
