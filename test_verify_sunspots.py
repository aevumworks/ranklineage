import json
from pathlib import Path
import tempfile
import unittest
from verify_sunspots_availability import ROOT,verify

class TestSunspotsReceipt(unittest.TestCase):
    def test_all_predictions(self):
        r=verify(ROOT/"observed.json")
        self.assertTrue(r["matched"]);self.assertEqual(r["checked_predictions"],2400)
    def test_changed_score(self):
        self.mutate(lambda r:r["paired_results"][0].update(native_mae=999))
    def test_duplicate_pair(self):
        self.mutate(lambda r:r["paired_results"].append(r["paired_results"][0]))
    def test_missing_predictions(self):
        self.mutate(lambda r:r["paired_results"][0]["native_predictions"].pop())
    def mutate(self,fn):
        r=json.loads((ROOT/"observed.json").read_text());fn(r)
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"candidate.json";p.write_text(json.dumps(r))
            with self.assertRaises(ValueError):verify(p)
