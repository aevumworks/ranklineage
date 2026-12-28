import hashlib
import itertools
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from object_result_policy_receipt import review

def raw(x):return json.dumps(x,separators=(",",":"),sort_keys=True).encode()
def pin(x):return hashlib.sha256(x).hexdigest()
def fixture(states,policy="exactly_one",ui=True,after=7):
    p={"run_id":"fixture-run","target_sha256":"a"*64,"policy":policy,"before_non_eval_count":7}
    o={"run_id":"fixture-run","target_sha256":"a"*64,"snapshot_id":"fixture-snapshot",
       "coverage_complete":True,"ui_used":ui,"after_non_eval_count":after,
       "matches":[{"object_id":str(i),"has_a":a,"has_b":b} for i,(a,b) in enumerate(states)]}
    return p,o

class ObjectReceiptTests(unittest.TestCase):
    def test_permutation_invariant_policy_guards(self):
        for n in range(5):
            for states in itertools.product(itertools.product((False,True),repeat=2),repeat=n):
                good=sum(a and b for a,b in states)
                for policy,ui,equal in itertools.product(("exactly_one","any_complete"),(False,True),(False,True)):
                    p,o=fixture(states,policy,ui,7 if equal else 8);a=raw(p)
                    r=review(a,raw(o),pin(a));guard=ui and equal
                    self.assertEqual(r["matched"],guard and (n==good==1 if policy=="exactly_one" else good>0))
                    self.assertEqual(r["first_match_order_sensitive"],guard and 0<good<n)
                    o["matches"].reverse()
                    reverse=review(a,raw(o),pin(a))
                    for key in ("matched","exactly_one_passed","any_complete_passed","first_match_order_sensitive"):
                        self.assertEqual(r[key],reverse[key])
    def test_cli_refuses_stale_duplicate_partial_and_wrong_pin(self):
        p,o=fixture([(True,True)])
        with TemporaryDirectory() as d:
            a=Path(d)/"plan";b=Path(d)/"observed";a.write_bytes(raw(p))
            cmd=[sys.executable,"-S","-B","-m","object_result_policy_receipt",str(a),str(b),"--require-plan-sha256",pin(raw(p))]
            for value,code in ((o,0),({**o,"matches":[]},1),({**o,"coverage_complete":False},2),
                               ({**o,"run_id":"stale"},2),({**o,"matches":o["matches"]*2},2),
                               ({**o,"after_non_eval_count":True},2)):
                payload=raw(value);b.write_bytes(payload)
                r=subprocess.run(cmd,capture_output=True,timeout=10);self.assertEqual(r.returncode,code,r.stderr)
                self.assertEqual(b.read_bytes(),payload)
            b.write_bytes(raw(o));self.assertEqual(subprocess.run(cmd[:-1]+["0"*64],capture_output=True,timeout=10).returncode,2)
