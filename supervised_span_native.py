"""Actual native tokenizer/collator controls for an explicit SFT supervision roster."""
import json
import numpy as np
import transformers,tokenizers
from causal_label_native import fixture,actual
from supervised_span_receipt import collate,compare

def span_fixture(alias,side,multiple,kind):
    batch,t=fixture(alias,side,multiple,'eos');pad=batch['pad_id']
    batch['sequences']=([[3,1,4,1,5,1],[3,5,1],[1,3,4,1]] if kind=='eos'
                        else [[3,pad,4,1,5,pad],[3,pad,1],[pad,3,4,1]])
    p=dict(batch=batch,supervised_spans=[[[2,4],[5,6]],[[1,3]],[[2,4]]])
    return p,t

def captures(p,t):
    native,ordinary=actual(p['batch'],t)
    explicit={k:v.tolist() for k,v in collate(t,p).items()}
    return native,ordinary,explicit

def run():
    rows=[]
    for kind in ('eos','attended_pad'):
        for alias in (False,True):
            for side in ('left','right'):
                for multiple in (None,8):
                    p,t=span_fixture(alias,side,multiple,kind)
                    before=json.dumps(p,sort_keys=True)
                    a,b,c=captures(p,t)
                    result=compare(p,c)
                    if not result['matched'] or before!=json.dumps(p,sort_keys=True):raise ValueError('span labels or original plan differ')
                    rows.append(dict(kind=kind,alias=alias,side=side,multiple=multiple,native=compare(p,a),all_active=compare(p,b),explicit=result))
    return dict(transformers=transformers.__version__,tokenizers=tokenizers.__version__,numpy=np.__version__,cases=rows)
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
