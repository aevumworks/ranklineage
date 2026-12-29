import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from live_stop_receipt import review,sha


def raw(x):return json.dumps(x,sort_keys=True).encode()


class LiveStopTests(unittest.TestCase):
    def setUp(self):
        self.trace=[{"round":3,"event":"first","champion":3}]
        for i,event in enumerate(("kept","no_recording","kept","kept","kept"),2):
            self.trace.append({"round":3*i,"event":event,"champion":3,
                               "vs":3,"delta":-.02 if event=="kept" else None})
    def check(self,policy,claim,trace=None):
        p=raw({"k":3,"ungraded_policy":policy})
        return review(p,raw({"trace":self.trace if trace is None else trace,"claimed_stop":claim}),sha(p))
    def test_declared_reset_vs_pause(self):
        self.assertTrue(self.check("reset",{"round":18,"champion":3})["matched"])
        self.assertTrue(self.check("pause",{"round":15,"champion":3})["matched"])
        for p in ("reset","pause"):
            self.assertFalse(self.check(p,{"round":12,"champion":3})["matched"])
    def test_ungraded_and_invalid_identity(self):
        trace=copy.deepcopy(self.trace[:4])
        for row in trace[1:]:row["event"]="kept";row["delta"]=None
        self.assertTrue(self.check("reset",None,trace)["matched"])
        for change in ({"vs":True},{"vs":4},{"champion":4},{"round":3},{"event":"unknown"},{"delta":True}):
            bad=copy.deepcopy(trace);bad[1].update(change)
            with self.assertRaises(ValueError):self.check("reset",None,bad)
        del trace[1]["delta"]
        with self.assertRaises(ValueError):self.check("reset",None,trace)
    def test_cli_and_pinned_evidence(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"policy.json";e=Path(td)/"evidence.json"
            contract=raw({"k":3,"ungraded_policy":"reset"});p.write_bytes(contract)
            command=[sys.executable,"-S","-B",str(Path(__file__).with_name("live_stop_receipt.py")),
                     str(p),str(e),"--require-policy-sha256",sha(contract)]
            for claim,exit_code in (({"round":18,"champion":3},0),({"round":12,"champion":3},1)):
                e.write_bytes(raw({"trace":self.trace,"claimed_stop":claim}))
                result=subprocess.run(command,capture_output=True,timeout=10)
                self.assertEqual(result.returncode,exit_code)
                self.assertEqual(p.read_bytes(),contract)
            e.write_bytes(b'{"trace":[],"trace":[],"claimed_stop":null}')
            self.assertEqual(subprocess.run(command,capture_output=True,timeout=10).returncode,2)
            self.assertEqual(subprocess.run(command[:-1]+["0"*64],capture_output=True,timeout=10).returncode,2)
