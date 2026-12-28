import json
import unittest
from pathlib import Path
from scalar_answer_receipt import review

class ScalarAnswerTests(unittest.TestCase):
    def test_exact_decimal_unit_and_numeric_distractors(self):
        self.assertTrue(review("24 yr","24.00 years","24 year")["matched"])
        self.assertTrue(review("9007199254740993","9007199254740993.0","9007199254740993")["matched"])
        for value in ("124 yr","24 v","",None,"not 24 yr","24 yr or 42 yr",True,"NaN","24e0 yr"):
            self.assertFalse(review("24 yr",value,"24 years")["matched"],value)
        self.assertFalse(review("9007199254740993","9007199254740992","9007199254740993")["matched"])
        self.assertFalse(review("24 yr","24 yr","124 years")["matched"])
        with self.assertRaises(ValueError):review("untyped value","x","x")
    def test_pinned_replay_reversal_and_exact_oracle(self):
        r=json.loads(Path(__file__).with_name("scalar-judge-observed.json").read_text())
        self.assertEqual(r["cases"],420)
        self.assertEqual(r["paired_systems"],{"A":{"legacy":0,"exact":30},"B":{"legacy":30,"exact":0}})
        self.assertEqual(sum(x["legacy_false_pass"] for x in r["case_groups"].values()),240)
        self.assertEqual(sum(x["legacy_false_fail"] for x in r["case_groups"].values()),60)
        self.assertEqual(sum(x["exact_mismatch"] for x in r["case_groups"].values()),0)
