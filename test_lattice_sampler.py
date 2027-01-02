import hashlib
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest
from lattice_sampler import sample
from lattice_trace_receipt import review


def cycle(n):
    return {"order":[str(i) for i in range(n)],"edges":[[str(i),str((i+1)%n)] for i in range(n)]}


class SamplerTests(unittest.TestCase):
    def test_deterministic_and_initial_order_independent(self):
        plan=cycle(20)
        plan["edges"] += [[str(i),str(i+10)] for i in range(10)]
        result=sample(plan,1000,7)
        self.assertEqual(result,sample(dict(plan,edges=plan["edges"][::-1]),1000,7))
        self.assertGreater(result["counts"]["accepted"],0)
        self.assertTrue(review(plan,result["trace"])["accepted"])
        self.assertEqual(sum(result["counts"].values()),1000)

    def test_connectedness_after_every_swap(self):
        for seed in range(16):
            plan=cycle(12)
            plan["edges"] += [[str(i),str(i+6)] for i in range(6)]
            result=sample(plan,300,seed)
            state={frozenset(e) for e in plan["edges"]}
            for swap in result["trace"]["swaps"]:
                state.difference_update(map(frozenset,swap["remove"]))
                state.update(map(frozenset,swap["add"]))
                reached={plan["order"][0]}
                # Independent closure, not the sampler's adjacency queue.
                for _ in plan["order"]:
                    reached |= set().union(*(e for e in state if reached&e))
                self.assertEqual(reached,set(plan["order"]))
            self.assertEqual(state,{frozenset(e) for e in result["trace"]["final_edges"]})

    def test_actual_bridge_rollback_changes_trajectory(self):
        plan={"order":list("abcdef"),"edges":[["a","b"],["b","c"],["d","e"],["e","f"],["a","d"],["c","f"]]}
        guarded=sample(plan,50,1,True)
        unguarded=sample(plan,50,1,False)
        self.assertGreater(guarded["counts"]["disconnects"],0)
        self.assertNotEqual(guarded["trace"],unguarded["trace"])
        self.assertTrue(guarded["receipt"]["accepted"])

    def test_disconnected_policy_and_invalid_inputs(self):
        plan={"order":["a","b","c","d"],"edges":[["a","b"],["c","d"]]}
        with self.assertRaises(ValueError):
            sample(plan,10,1)
        self.assertTrue(sample(plan,10,1,False)["receipt"]["accepted"])
        for attempts,seed in ((0,1),(100001,1),(1,-1),(1,True)):
            with self.assertRaises(ValueError):
                sample(cycle(5),attempts,seed)

    def test_cli_pins_and_independent_trace(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);path=root/"plan.json"
            raw=json.dumps(cycle(10)).encode();path.write_bytes(raw)
            cmd=[sys.executable,"-S","-B",str(Path(__file__).with_name("lattice_sampler.py")),str(path),"--attempts","200","--seed","3","--trace-only","--plan-sha256"]
            pin=hashlib.sha256(raw).hexdigest()
            got=subprocess.run(cmd+[pin],capture_output=True)
            self.assertEqual(got.returncode,0)
            self.assertTrue(review(cycle(10),json.loads(got.stdout))["accepted"])
            self.assertEqual(subprocess.run(cmd+["0"*64],capture_output=True).returncode,2)
            self.assertEqual(path.read_bytes(),raw)


if __name__=="__main__":
    unittest.main()
