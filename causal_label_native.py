"""Native NumPy collator vs independently authorized ragged token positions."""
import json
import numpy as np
import transformers,tokenizers
from transformers import DataCollatorForLanguageModeling,PreTrainedTokenizerFast
from tokenizers import Tokenizer
from tokenizers.models import WordLevel
from causal_label_receipt import reference,compare,collate

def fixture(alias,side,multiple,kind):
    pad=1 if alias else 2
    vocab={'[UNK]':0,'[EOS]':1,'[PAD]':2,'A':3,'B':4,'C':5}
    t=Tokenizer(WordLevel(vocab,unk_token='[UNK]'))
    fast=PreTrainedTokenizerFast(tokenizer_object=t,unk_token='[UNK]',eos_token='[EOS]',pad_token='[EOS]' if alias else '[PAD]',padding_side=side)
    rows=[[3,1,4,1],[5,1],[1,3,5]] if kind=='eos' else [[3,pad,4,1],[pad,5],[1,3,5]]
    p=dict(sequences=rows,pad_id=pad,eos_id=1,padding_side=side,pad_multiple=multiple)
    return p,fast

def actual(plan,tokenizer):
    c=DataCollatorForLanguageModeling(tokenizer=tokenizer,mlm=False,return_tensors='np',pad_to_multiple_of=plan['pad_multiple'])
    native=c([dict(input_ids=list(r),attention_mask=[1]*len(r)) for r in plan['sequences']])
    obs={k:np.asarray(native[k]).tolist() for k in ('input_ids','attention_mask','labels')}
    fixed={k:v.tolist() for k,v in collate(tokenizer,plan).items()}
    return obs,fixed

def run():
    rows=[]
    for kind in ('eos','attended_pad'):
        for alias in (False,True):
            for side in ('left','right'):
                for multiple in (None,8):
                    p,t=fixture(alias,side,multiple,kind)
                    before=json.dumps(p,sort_keys=True);obs,fixed=actual(p,t)
                    if not compare(p,fixed)['matched'] or before!=json.dumps(p,sort_keys=True):raise ValueError('explicit position repair failed')
                    rows.append(dict(kind=kind,alias=alias,side=side,multiple=multiple,native=compare(p,obs),explicit=compare(p,fixed)))
    return dict(transformers=transformers.__version__,tokenizers=tokenizers.__version__,numpy=np.__version__,cases=rows)
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
