import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from logprob_roster_receipt import from_roster, review


def fixture():
    return from_roster("request-1", "content", {
        0: [("A", (65,), -0.25), ("A", (65,), -0.25)],
        1: [("B", (66,), -0.375)],
    })


class RosterTests(unittest.TestCase):
    def test_preserve_repetition_and_choice_order(self):
        a = fixture()
        b = copy.deepcopy(a)
        b["choices"].reverse()
        self.assertTrue(review(a, b)["matches"])
        b["choices"][1]["tokens"].pop()
        self.assertEqual(review(a, b)["changed_choices"], 1)
        self.assertFalse(review(a, b)["matches"])

    def test_equal_count_different_records_and_association(self):
        a = fixture()
        for field, value in (("token", "C"), ("bytes", None),
                             ("logprob_hex", (-0.125).hex())):
            b = copy.deepcopy(a)
            b["choices"][0]["tokens"][0][field] = value
            r = review(a, b)
            self.assertFalse(r["matches"])
            self.assertEqual(r["approved_occurrences"], r["received_occurrences"])
        for field, value in (("request_id", "request-2"), ("channel", "refusal")):
            b = copy.deepcopy(a)
            b[field] = value
            self.assertFalse(review(a, b)["association_matches"])

    def test_duplicate_extra_missing_and_order(self):
        a = fixture()
        b = copy.deepcopy(a)
        b["choices"][1]["tokens"] *= 2
        self.assertEqual(review(a, b)["changed_choices"], 1)
        b = copy.deepcopy(a)
        b["choices"][1]["index"] = 3
        r = review(a, b)
        self.assertEqual((r["missing_choices"], r["extra_choices"]), (1, 1))
        b = copy.deepcopy(a)
        b["choices"][0]["tokens"][1]["token"] = "C"
        c = copy.deepcopy(b)
        c["choices"][0]["tokens"].reverse()
        self.assertFalse(review(b, c)["matches"])

    def test_refusal_empty_and_signed_zero(self):
        a = from_roster("request-1", "refusal", {0: [("Z", None, -0.0)], 1: []})
        b = from_roster("request-1", "refusal", {0: [("Z", None, 0.0)], 1: []})
        self.assertFalse(review(a, b)["matches"])
        self.assertTrue(review(a, a)["matches"])
        b["choices"].pop()
        self.assertEqual(review(a, b)["missing_choices"], 1)

    def test_invalid(self):
        a = fixture()
        variants = []
        b = copy.deepcopy(a); b["complete"] = False; variants.append(b)
        b = copy.deepcopy(a); b["choices"][1]["index"] = 0; variants.append(b)
        b = copy.deepcopy(a); b["choices"][0]["index"] = True; variants.append(b)
        b = copy.deepcopy(a); b["choices"][0]["tokens"][0]["bytes"] = [True]; variants.append(b)
        b = copy.deepcopy(a); b["choices"][0]["tokens"][0]["logprob_hex"] = "nan"; variants.append(b)
        for b in variants:
            with self.assertRaises(ValueError):
                review(a, b)

    def test_real_cli(self):
        a = fixture()
        b = copy.deepcopy(a); b["choices"][1]["tokens"] *= 2
        with tempfile.TemporaryDirectory() as d:
            src, dst = [Path(d) / x for x in ("a.json", "b.json")]
            raw = json.dumps(a).encode()
            src.write_bytes(raw)
            dst.write_bytes(json.dumps(b).encode())
            pin = hashlib.sha256(raw).hexdigest()
            cmd = [sys.executable, "-S", "-B",
                   str(Path(__file__).with_name("logprob_roster_receipt.py")), str(src)]
            for path, digest, code in ((src, pin, 0), (dst, pin, 1), (src, "0"*64, 2)):
                run = subprocess.run(cmd + [str(path), "--require-approved-sha256", digest],
                                     capture_output=True)
                self.assertEqual(run.returncode, code)
                if code < 2:
                    self.assertEqual(json.loads(run.stdout)["matches"], code == 0)
            dst.write_bytes(b'{"schema":"a","schema":"b"}')
            run = subprocess.run(cmd + [str(dst), "--require-approved-sha256", pin],
                                 capture_output=True)
            self.assertEqual(run.returncode, 2)
            self.assertEqual(src.read_bytes(), raw)


if __name__ == "__main__":
    unittest.main()
