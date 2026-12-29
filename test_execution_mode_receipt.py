import hashlib
import json
from pathlib import Path
import unittest
from execution_mode_receipt import review


def raw(v):return json.dumps(v,sort_keys=True,separators=(",",":")).encode()


class ExecutionModeReceiptTests(unittest.TestCase):
    def setUp(self):
        self.contract=raw({"version":1,"cases":{"valid":{"accepted":True,"result_sha256":"a"*64},
                                               "invalid":{"accepted":False,"exception":"AssertionError"}}})
        self.pin=hashlib.sha256(self.contract).hexdigest()
        self.good=[{"case":case,"mode":mode,"outcome":want}
                   for case,want in json.loads(self.contract)["cases"].items()
                   for mode in ("normal","optimized")]

    def test_mode_invariance_is_not_correctness(self):
        same_wrong=[{**row,"outcome":{"accepted":True,"result_sha256":"b"*64}} for row in self.good]
        result=review(self.contract,raw(same_wrong),self.pin)
        self.assertFalse(result["matched"])
        self.assertEqual(result["mode_divergent_cases"],[])
        self.assertEqual(len(result["failed_observations"]),4)
        self.assertTrue(review(self.contract,raw(list(reversed(self.good))),self.pin)["matched"])

    def test_different_result_digest_with_same_acceptance(self):
        rows=[dict(row) for row in self.good]
        next(row for row in rows if row["case"]=="valid" and row["mode"]=="optimized")["outcome"]={"accepted":True,"result_sha256":"b"*64}
        r=review(self.contract,raw(rows),self.pin)
        self.assertEqual(r["mode_divergent_cases"],["valid"])
        self.assertEqual(r["matched_by_mode"],{"normal":2,"optimized":1})

    def test_incomplete_duplicate_wrong_pin_and_schema_refused(self):
        mutations=[self.good[:-1],self.good[:-1]+[self.good[0]],
                   [*self.good[:-1],{**self.good[-1],"mode":"other"}],
                   [*self.good[:-1],{**self.good[-1],"outcome":{"accepted":1,"result_sha256":"a"*64}}]]
        for rows in mutations:
            with self.assertRaises(ValueError):review(self.contract,raw(rows),self.pin)
        with self.assertRaises(ValueError):review(self.contract,raw(self.good),"0"*64)

    def test_all_native_fixture_observations(self):
        evidence=json.loads((Path(__file__).parent/"salt-rle-mode-observed.json").read_text())
        contract=raw(evidence["contract"]);pin=evidence["contract_sha256"]
        self.assertEqual(len(evidence["contract"]["cases"]),25)
        for key,v in evidence["variants"].items():
            self.assertEqual(review(contract,raw(v["observations"]),pin),v["receipt"])
            self.assertEqual(v["receipt"]["matched"],key=="explicit_guard_candidate")
        self.assertEqual(evidence["variants"]["baseline"]["receipt"]["matched_by_mode"],{"normal":17,"optimized":6})
        self.assertEqual(evidence["variants"]["explicit_guard_candidate"]["receipt"]["matched_by_mode"],{"normal":25,"optimized":25})
