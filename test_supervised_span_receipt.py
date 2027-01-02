import json
from pathlib import Path
import unittest
from supervised_span_receipt import reference,compare

FIX=Path(__file__).parent

def plan(side='right'):
    return dict(batch=dict(sequences=[[3,1,4,1],[5,1]],pad_id=1,eos_id=1,padding_side=side,pad_multiple=None),
                supervised_spans=[[[2,4]],[[1,2]]])

class SpanTest(unittest.TestCase):
    def test_manual_labels(self):
        for side in ('left','right'):
            p=plan(side);r=reference(p)
            second=[-100,-100,-100,1] if side=='left' else [-100,1,-100,-100]
            self.assertEqual(r['labels'],[[-100,-100,4,1],second])
            self.assertTrue(compare(p,r)['matched'])
            self.assertEqual(compare(p,r)['supervised_eos'],2)
            # The exact same ID 1 can be authorized in one position, excluded in another.
            r['labels'][0][1]=1
            result=compare(p,r)
            self.assertEqual(result['prompt_supervised'],1)
            self.assertFalse(result['matched'])

    def test_invalid_spans(self):
        for bad in ([[[0,2]],[[1,2]]],[[[1,3],[2,4]],[[1,2]]],[[[2,5]],[[1,2]]],[[[True,2]],[[1,2]]],[[],[]]):
            with self.assertRaises(ValueError):reference(dict(plan(),supervised_spans=bad))
        # An entirely unsupervised row can still be batched with another row.
        r=reference(dict(plan(),supervised_spans=[[],[[1,2]]]))
        self.assertEqual(r['labels'][0],[-100]*4)

    def test_bad_output(self):
        p=plan();r=reference(p)
        r['labels'][0][3]=-100;r['labels'][1][-1]=1;r['labels'][0][2]=5
        result=compare(p,r)
        self.assertEqual(result['masked_supervised_eos'],1)
        self.assertEqual(result['padding_supervised'],1)
        self.assertEqual(result['wrong_supervised_id'],1)

    def test_native_demo(self):
        root=FIX/'supervised-span-demo';p=json.loads((root/'approved.json').read_bytes())
        for name in ('native','all-active','explicit'):
            r=compare(p,json.loads((root/(name+'.json')).read_bytes()))
            self.assertEqual(r['matched'],name=='explicit')
        self.assertEqual(compare(p,json.loads((root/'all-active.json').read_bytes()))['prompt_supervised'],6)

    def test_native_records(self):
        for name in ('supervised-span-5260-observed.json','supervised-span-5271-observed.json'):
            rows=json.loads((FIX/name).read_text())['cases']
            self.assertEqual(len(rows),16)
            self.assertEqual(sum(r['native']['masked_supervised'] for r in rows),44)
            self.assertEqual(sum(r['native']['masked_supervised_eos'] for r in rows),36)
            self.assertEqual(sum(r['native']['prompt_supervised'] for r in rows),72)
            self.assertEqual(sum(r['all_active']['prompt_supervised'] for r in rows),96)
            self.assertTrue(all(r['explicit']['matched'] for r in rows))
