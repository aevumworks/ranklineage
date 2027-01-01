import hashlib,json,unittest
from pathlib import Path
from page_roster_receipt import inspect,unique_object

class TestPageRoster(unittest.TestCase):
    def test_correct_and_reordered_delivery(self):
        plan={"ids":["A","B","C"],"limit":2}
        rows=[{"offset":0,"total":3,"ids":["A","B"]},{"offset":2,"total":3,"ids":["C"]}]
        self.assertTrue(inspect(plan,rows)["matched"])
        self.assertTrue(inspect(plan,rows[::-1])["matched"])
    def test_magic_total_cannot_hide_duplicates(self):
        r=inspect({"ids":["A","B","C"],"limit":2},
                  [{"offset":0,"total":3,"ids":["A","B"]},{"offset":2,"total":3,"ids":["A"]}])
        self.assertFalse(r["matched"])
        self.assertEqual(r["missing_ids"],["C"])
        self.assertEqual(r["duplicate_ids"],["A"])
        self.assertEqual(r["bad_total_offsets"],[])
        self.assertEqual(r["delivered_rows"],3)
    def test_missing_and_extra(self):
        r=inspect({"ids":["A","B"],"limit":1},[{"offset":8,"total":3,"ids":["Z"]}])
        self.assertEqual(r["missing_offsets"],[0,1])
        self.assertEqual(r["extra_offsets"],[8])
        self.assertEqual(r["unexpected_ids"],["Z"])
        self.assertEqual(r["bad_total_offsets"],[8])
    def test_empty_and_contract(self):
        self.assertTrue(inspect({"ids":[],"limit":1},[{"offset":0,"total":0,"ids":[]}])["matched"])
        for plan in [{"ids":["a","a"],"limit":1},{"ids":[],"limit":True}]:
            with self.assertRaises(ValueError):inspect(plan,[])
        with self.assertRaises(ValueError):json.loads('{"offset":0,"offset":1}',object_pairs_hook=unique_object)
    def test_fixed_native_trial(self):
        root=Path(__file__).parent/"examples/page-roster"
        pins={'plan.json': '67b8e26b328066ca7223142cb12b0c99d6c18d0ef8515d7cb8fd432335e1b33e', 'legacy.json': '3326b971aff5fcf485c13439b2427cbf3e584f241feca516dcd52ae27fef316c', 'grouped.json': '06c0e40cb248f878f9d41f03b0765ff77ef668686b9066beda8c8b09ec6a800d'}
        values={}
        for name,digest in pins.items():
            raw=(root/name).read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),digest)
            values[name]=json.loads(raw)
        self.assertFalse(inspect(values["plan.json"],values["legacy.json"])["matched"])
        self.assertTrue(inspect(values["plan.json"],values["grouped.json"])["matched"])
    def test_observed(self):
        raw=Path(__file__).with_name("page-roster-observed.json").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),"9d9be09cc8af62eb0263363422fb520113ae3059643e1f9b824663305944da9b")
        rows=json.loads(raw)
        self.assertEqual(len(rows),16)
        self.assertTrue(all(not x["legacy_match"] and x["grouped_match"] for x in rows))
        self.assertEqual(sum(x["missing"] for x in rows),156)
        self.assertEqual(sum(x["duplicate"] for x in rows),114)
