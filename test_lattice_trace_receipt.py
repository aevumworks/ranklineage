import hashlib,json,subprocess,sys,unittest
from pathlib import Path
from lattice_trace_receipt import review
ROOT=Path(__file__).resolve().parent
class TraceTests(unittest.TestCase):
    def test_native_capture_pins(self):
        for version,pin in [('361','637cd9a67f3c64462f27137f76e9ef34150624f8e7ebc33205f6bc5926783552'),('370','77811961016b7529ec98268638d65276c37d1d3304be67b11721540adf5004ae')]:
            raw=(ROOT/f'lattice-trace-{version}-observed.json').read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),pin)
            rows=json.loads(raw)['rows'];self.assertEqual(len(rows),12)
            self.assertEqual(sum(x['receipt']['swaps'] for x in rows),1563);self.assertEqual(sum(x['receipt']['lengthening_swaps'] for x in rows),163)
            self.assertTrue(all(x['receipt']['final_edges_match'] for x in rows))
    def test_degree_preserving_direction(self):
        order=list(map(str,range(8)));a=[['0','4'],['1','5']];b=[['0','1'],['4','5']]
        good=review({'order':order,'edges':a},{'swaps':[{'remove':a,'add':b}],'final_edges':b})
        bad=review({'order':order,'edges':b},{'swaps':[{'remove':b,'add':a}],'final_edges':a})
        self.assertTrue(good['accepted']);self.assertEqual(good['final_ring_distance'],2)
        self.assertFalse(bad['accepted']);self.assertEqual(bad['lengthening_total'],6)
        with self.assertRaises(ValueError):review({'order':order,'edges':a},{'swaps':[{'remove':a,'add':[['0','2'],['4','5']]}],'final_edges':b})
    def test_actual_file_trace(self):
        d=ROOT/'examples/lattice-trace-demo';plan=d/'plan.json';trace=d/'native.json';p=plan.read_bytes();t=trace.read_bytes();pin=hashlib.sha256(p).hexdigest()
        self.assertEqual(pin,'df77463205a696f2dd55f08f1a77db6680fb84319647c98b4d9f0ae6045bb8af')
        self.assertEqual(hashlib.sha256(t).hexdigest(),'e7ad2b60a04365fbbfe9ed00bf3d281454a6693a78f567058fb1b00a55c47ab1')
        r=subprocess.run([sys.executable,'-S','-B',str(ROOT/'lattice_trace_receipt.py'),str(plan),str(trace),'--plan-sha256',pin],capture_output=True,timeout=15)
        self.assertEqual(r.returncode,1);self.assertEqual(json.loads(r.stdout),json.loads((d/'receipt.json').read_bytes()))
        self.assertEqual((plan.read_bytes(),trace.read_bytes()),(p,t))
if __name__=='__main__':unittest.main()
