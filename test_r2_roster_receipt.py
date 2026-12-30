import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from r2_roster_receipt import analyze
from r2_roster_replay import fixture


class R2Tests(unittest.TestCase):
    def test_scale_and_constant_rank(self):
        a,b,c = [analyze(*fixture(*case)) for case in ((1,False),(10,False),(1,True))]
        for r in (a,b,c):self.assertEqual(r["policy_winners"]["uniform_finite"],["A"])
        self.assertEqual(a["policy_winners"]["variance_finite"],["B"])
        self.assertEqual(b["policy_winners"]["variance_finite"],["A"])
        self.assertEqual(c["policy_winners"]["variance_finite"],["B"])
        self.assertIsNone(c["policy_winners"]["strict_uniform"])
        self.assertEqual(c["per_output"]["A"]["z"]["raw"],"undefined_perfect")
        self.assertEqual(c["per_output"]["B"]["z"]["raw"],"negative_infinity")

    def test_pin_missing_and_unavailable_policy(self):
        plan,obs=fixture(1,True)
        with tempfile.TemporaryDirectory() as t:
            p,o=Path(t)/"p.json",Path(t)/"o.json"
            def run(raw,observations,pin=None):
                p.write_bytes(raw);o.write_text(json.dumps(observations),encoding="utf8")
                return subprocess.run([sys.executable,"-O","-S","-B",str(Path(__file__).with_name("r2_roster_receipt.py")),
                                       str(p),str(o),"--require-plan-sha256",pin or hashlib.sha256(raw).hexdigest()],
                                      capture_output=True,text=True,timeout=10)
            raw=json.dumps(plan).encode()
            self.assertEqual(run(raw,obs).returncode,0)
            self.assertEqual(run(raw,obs[:1]).returncode,1)
            self.assertEqual(run(raw,obs,"0"*64).returncode,2)
            plan["policy"]="strict_uniform"
            r=run(json.dumps(plan).encode(),obs)
            self.assertEqual(r.returncode,1)
            self.assertIsNone(json.loads(r.stdout)["winners"])
            for row in plan["truth"]:row["values"]["x"]=0
            r=analyze(plan,obs)
            self.assertIsNone(r["policy_winners"]["variance_finite"])
            obs[0]["rows"][0]["values"]["x"]=True
            with self.assertRaises(ValueError):analyze(plan,obs)

    def test_integer_sufficient_statistics_against_centered_fraction_oracle(self):
        from itertools import product
        from fractions import Fraction
        import r2_roster_receipt as r
        from unittest.mock import patch
        for n in (2,3,4):
            for offset in (-10**9+2,0,10**9-2):
                for v in product((-1,0,1),repeat=n):
                    truth={str(i):{"x":offset+a,"z":offset} for i,a in enumerate(v)}
                    expected={}
                    for c in ("x","z"):
                        ys=[row[c] for row in truth.values()]
                        m=Fraction(sum(ys),n)
                        expected[c]=sum((a-m)**2 for a in ys)
                    self.assertEqual(r.truth_moments(truth,{"x","z"}),expected)
        p,o=fixture()
        with patch.object(r,"truth_moments",wraps=r.truth_moments) as moments:
            optimized=r.analyze(p,o)
        self.assertEqual(moments.call_count,1)
        # Native replay and existing output checks cover the scored outputs.
        self.assertEqual(optimized["winners"],["A"])
