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
if __name__=="__main__":unittest.main()
