import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from logprob_roster_receipt import from_roster, review
from sse_logprob_receipt import capture


def frame(choices, rid="fixture"):
    return {"id": rid, "object": "chat.completion.chunk", "choices": choices}


def wire(frames, done=True):
    return ("".join("data: " + json.dumps(x) + "\n\n" for x in frames)
            + ("data: [DONE]\n\n" if done else "")).encode()


def fixture():
    token = {"token": "汉", "bytes": [230, 177, 137], "logprob": -0.5}
    return [frame([{"index": 0, "finish_reason": None,
                    "logprobs": {"content": [token, token]}}]),
            frame([{"index": 0, "finish_reason": "stop", "logprobs": None},
                   {"index": 1, "finish_reason": "length", "logprobs": None}]),
            frame([])]


class CaptureTests(unittest.TestCase):
    def test_exact_native_shape_and_repeated_tokens(self):
        expected = from_roster("fixture", "content", {
            0: [("汉", (230, 177, 137), -0.5)] * 2, 1: []})
        raw = wire(fixture())
        for candidate in (raw, raw.replace(b"\n", b"\r\n"), b": keepalive\n\n" + raw):
            self.assertTrue(review(expected, capture(candidate, "fixture", "content", 2))["matches"])
        actual = capture(raw, "fixture", "content", 2)
        actual["choices"][0]["tokens"].pop()
        self.assertFalse(review(expected, actual)["matches"])

    def test_incomplete_or_wrong_association(self):
        f = fixture()
        for raw in (wire(f, False), wire(f[:1]), wire(f)[:-1],
                    wire(f) + b"data: {}\n\n",
                    wire([*f, frame([{"index": 0, "finish_reason": None}])])):
            with self.assertRaises(ValueError):
                capture(raw, "fixture", "content", 2)
        for rid, n in (("wrong", 2), ("fixture", 3), ("fixture", 1)):
            with self.assertRaises(ValueError):
                capture(wire(f), rid, "content", n)

    def test_untrusted_structure(self):
        f = fixture()
        cases = []
        a = copy.deepcopy(f); a[0]["choices"][0]["logprobs"]["content"][0]["bytes"] = {"bad": 1}; cases.append(a)
        a = copy.deepcopy(f); a[0]["choices"][0]["logprobs"]["content"][0]["logprob"] = True; cases.append(a)
        a = copy.deepcopy(f); a[0]["choices"].append(a[0]["choices"][0]); cases.append(a)
        for a in cases:
            with self.assertRaises(ValueError):
                result = capture(wire(a), "fixture", "content", 2)
                review(result, result)

    def test_actual_cli(self):
        raw = wire(fixture())
        good = capture(raw, "fixture", "content", 2)
        bad = copy.deepcopy(good); bad["choices"][0]["tokens"] *= 2
        with tempfile.TemporaryDirectory() as d:
            a, b = [Path(d) / n for n in ("wire.sse", "received.json")]
            cmd = [sys.executable, "-S", "-B", str(Path(__file__).with_name("sse_logprob_receipt.py")),
                   str(a), str(b), "--response-id", "fixture", "--channel", "content", "--choices", "2"]
            for stream, target, code in ((raw, good, 0), (raw, bad, 1), (raw[:-1], good, 2)):
                a.write_bytes(stream); b.write_text(json.dumps(target), encoding="utf8")
                pin = hashlib.sha256(stream).hexdigest()
                result = subprocess.run(cmd + ["--require-sse-sha256", pin], capture_output=True)
                self.assertEqual(result.returncode, code)
            self.assertEqual(a.read_bytes(), raw[:-1])


if __name__ == "__main__":
    unittest.main()
