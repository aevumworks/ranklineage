import json
from pathlib import Path
import unittest
from causal_label_receipt import reference,compare,sha

FIX=Path(__file__).parent
def sample(pad=1,side='right',multiple=None):
    return dict(sequences=[[3,1,4,1],[5,1]],pad_id=pad,eos_id=1,padding_side=side,pad_multiple=multiple)

class LabelTests(unittest.TestCase):
    def test_explicit_positions(self):
        p=sample();a=reference(p)
        self.assertEqual(a['input_ids'],[[3,1,4,1],[5,1,1,1]])
        self.assertEqual(a['labels'],[[3,1,4,1],[5,1,-100,-100]])
        self.assertTrue(compare(p,a)['matched'])
        bad=reference(p);bad['labels']=[[3,-100,4,-100],[5,-100,-100,-100]]
        r=compare(p,bad);self.assertEqual(r['masked_eos'],3);self.assertEqual(r['masked_active'],3)

    def test_left_padding_and_explicit_attended_pad(self):
        p=sample(2,'left',8);p['sequences'][1]=[2,1]
        r=reference(p);self.assertEqual(r['attention_mask'][1],[0]*6+[1,1])
        self.assertEqual(r['labels'][1],[-100]*6+[2,1])
        r['labels'][1][-2]=-100
        self.assertEqual(compare(p,r)['masked_active'],1)
        self.assertEqual(compare(p,r)['masked_eos'],0)

    def test_other_errors(self):
        p=sample();r=reference(p);r['attention_mask'][1][-1]=1
        self.assertFalse(compare(p,r)['matched'])
        r=reference(p);r['labels'][1][-1]=1
        self.assertEqual(compare(p,r)['padding_supervised'],1)
        r=reference(p);r['labels'].reverse()
        self.assertFalse(compare(p,r)['matched'])
        for q in (dict(p,pad_multiple=0),dict(p,sequences=[[]]),dict(p,sequences=[[True]])):
            with self.assertRaises(ValueError):reference(q)

    def test_actual_demo(self):
        root=FIX/'causal-label-demo'
        p=json.loads((root/'approved.json').read_bytes())
        self.assertTrue(compare(p,json.loads((root/'explicit.json').read_bytes()))['matched'])
        self.assertEqual(compare(p,json.loads((root/'native.json').read_bytes()))['masked_eos'],4)

    def test_captured_releases(self):
        for f in ('causal-label-5260-observed.json','causal-label-5271-observed.json'):
            rows=json.loads((FIX/f).read_text())['cases']
            self.assertEqual(len(rows),16)
            self.assertEqual(sum(not r['native']['matched'] for r in rows),12)
            self.assertEqual(sum(r['native']['masked_eos'] for r in rows),32)
            self.assertEqual(sum(r['native']['masked_active'] for r in rows),40)
            self.assertTrue(all(r['explicit']['matched'] for r in rows))
