import hashlib,json,subprocess,sys,unittest
from pathlib import Path
from lattice_proposal_guard import select
from lattice_trace_receipt import review
ROOT=Path(__file__).resolve().parent
class GuardTests(unittest.TestCase):
    def test_pinned_native_candidate_rosters(self):
        for version,pin in [('361','bf01b45ccfaaf2f62d256edbb4e955f06f98185471ae2d85d33b62745ad25720'),('370','d39d5a568410161f82fd65d8b2885f61a52c57cd4d9529d1067e405bfcc6fc00')]:
            raw=(ROOT/f'lattice-guard-{version}-observed.json').read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),pin)
            rows=json.loads(raw)['rows'];self.assertEqual(len(rows),12)
            self.assertEqual(sum(x['accepted'] for x in rows),583)
            self.assertEqual(sum(x['rejected_lengthening'] for x in rows),57)
            self.assertEqual(sum(x['rejected_stale'] for x in rows),923)
            self.assertTrue(all(x['guarded_final_distance']<=x['initial_ring_distance'] for x in rows))
    def test_actual_trace_as_proposals(self):
        d=ROOT/'examples/lattice-trace-demo';p=d/'plan.json';t=d/'native.json';raw=p.read_bytes();trace=t.read_bytes();pin=hashlib.sha256(raw).hexdigest()
        a,b=json.loads(raw),json.loads(trace);result=select(a,b['swaps'])
        self.assertEqual((result['accepted_proposals'],result['rejected_lengthening'],result['rejected_stale']),(8,3,43))
        self.assertTrue(review(a,result['trace'])['accepted']);self.assertEqual(result['receipt']['final_ring_distance'],158)
        r=subprocess.run([sys.executable,'-S','-B',str(ROOT/'lattice_proposal_guard.py'),str(p),str(t),'--plan-sha256',pin],capture_output=True,timeout=15)
        self.assertEqual(r.returncode,0);self.assertEqual(json.loads(r.stdout),result);self.assertEqual((p.read_bytes(),t.read_bytes()),(raw,trace))
    def test_nonlengthening_accept_and_stale_reject(self):
        order=list(map(str,range(8)));a=[['0','4'],['1','5']];b=[['0','1'],['4','5']]
        plan={'order':order,'edges':a}
        proposal={'remove':a,'add':b}
        r=select(plan,[proposal,{'remove':b,'add':a},proposal])
        self.assertEqual(r['accepted_proposals'],1);self.assertEqual(r['rejected_lengthening'],1);self.assertEqual(r['rejected_stale'],1)
        self.assertEqual(r['receipt']['final_ring_distance'],2)
        with self.assertRaises(ValueError):select(plan,[{'remove':a,'add':[['0','2'],['1','5']]}])
if __name__=='__main__':unittest.main()
