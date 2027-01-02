"""Position-based ordinary causal-language-model labels for pre-tokenized batches."""
import argparse
import hashlib
import json
from pathlib import Path

LIMIT=16*1024*1024
MAX_CELLS=1_000_000
IGNORE=-100


def sha(raw):return hashlib.sha256(raw).hexdigest()


def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError('duplicate JSON field')
        out[k]=v
    return out


def token(v):
    return type(v) is int and 0<=v<=2**31-1


def reference(plan):
    if not isinstance(plan,dict) or set(plan)!={'sequences','pad_id','eos_id','padding_side','pad_multiple'}:
        raise ValueError('explicit ordinary causal batch plan required')
    rows=plan['sequences'];pad=plan['pad_id'];eos=plan['eos_id'];side=plan['padding_side'];multiple=plan['pad_multiple']
    if not token(pad) or not token(eos) or side not in ('left','right') or (multiple is not None and (type(multiple) is not int or not 1<=multiple<=1024)):
        raise ValueError('invalid padding contract')
    if not isinstance(rows,list) or not 1<=len(rows)<=4096 or any(not isinstance(r,list) or not r or any(not token(v) for v in r) for r in rows):
        raise ValueError('nonempty ragged token rows required')
    width=max(map(len,rows))
    if multiple:width=((width+multiple-1)//multiple)*multiple
    if width>65536 or width*len(rows)>MAX_CELLS:raise ValueError('padded cell budget')
    ids=[];masks=[];labels=[]
    for r in rows:
        n=width-len(r)
        if side=='left':
            ids.append([pad]*n+r);masks.append([0]*n+[1]*len(r));labels.append([IGNORE]*n+r)
        else:
            ids.append(r+[pad]*n);masks.append([1]*len(r)+[0]*n);labels.append(r+[IGNORE]*n)
    return dict(input_ids=ids,attention_mask=masks,labels=labels)


def compare(plan,observed):
    expected=reference(plan)
    if not isinstance(observed,dict) or set(observed)!={'input_ids','attention_mask','labels'}:
        raise ValueError('three explicit observed arrays required')
    rows=len(expected['labels']);width=len(expected['labels'][0])
    for field,matrix in observed.items():
        if not isinstance(matrix,list) or len(matrix)!=rows or any(not isinstance(r,list) or len(r)!=width for r in matrix):
            return dict(matched=False,reason='shape mismatch',field=field)
        valid=(lambda v: type(v) is int and v in (0,1)) if field=='attention_mask' else (lambda v: token(v) or (field=='labels' and type(v) is int and v==IGNORE))
        if any(not valid(v) for r in matrix for v in r):raise ValueError('invalid observed integer cell')
    mismatches={k:sum(a!=b for ra,rb in zip(expected[k],observed[k]) for a,b in zip(ra,rb)) for k in expected}
    # Classification uses the independently approved sequence positions, NOT
    # the candidate's mask or equality to the padding ID.
    eos=plan['eos_id']
    active_eos=sum(v==eos for r in expected['labels'] for v in r)
    masked_eos=sum(a==eos and b==IGNORE for ra,rb in zip(expected['labels'],observed['labels']) for a,b in zip(ra,rb))
    masked_active=sum(a!=IGNORE and b==IGNORE for ra,rb in zip(expected['labels'],observed['labels']) for a,b in zip(ra,rb))
    padding_supervised=sum(a==IGNORE and b!=IGNORE for ra,rb in zip(expected['labels'],observed['labels']) for a,b in zip(ra,rb))
    return dict(matched=not any(mismatches.values()),mismatches=mismatches,active_eos=active_eos,
                masked_eos=masked_eos,masked_active=masked_active,padding_supervised=padding_supervised)


def collate(tokenizer,plan):
    """Use public tokenizer.pad, verify position contract, then construct labels."""
    import numpy as np
    expected=reference(plan)
    if (tokenizer.pad_token_id!=plan['pad_id'] or tokenizer.eos_token_id!=plan['eos_id'] or tokenizer.padding_side!=plan['padding_side']):
        raise ValueError('tokenizer and approved plan differ')
    rows=[dict(input_ids=list(r),attention_mask=[1]*len(r)) for r in plan['sequences']]
    batch=tokenizer.pad(rows,padding=True,pad_to_multiple_of=plan['pad_multiple'],return_tensors='np')
    ids=np.asarray(batch['input_ids']);mask=np.asarray(batch['attention_mask'])
    # Compare source IDs/mask first, independent of candidate labels.
    if ids.dtype.kind not in 'iu' or mask.dtype.kind not in 'iub' or ids.tolist()!=expected['input_ids'] or mask.tolist()!=expected['attention_mask']:
        raise ValueError('tokenizer padding violates approved positions')
    ids=ids.astype(np.int64,copy=True);mask=mask.astype(np.int64,copy=True)
    labels=np.where(mask==1,ids,IGNORE)
    return dict(input_ids=ids,attention_mask=mask,labels=labels)


def bounded(path):
    with Path(path).open('rb') as f:raw=f.read(LIMIT+1)
    if len(raw)>LIMIT:raise ValueError('input budget')
    return raw


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan');p.add_argument('--require-plan-sha256',required=True);p.add_argument('--observed')
    a=p.parse_args()
    try:
        raw=bounded(a.plan)
        if sha(raw)!=a.require_plan_sha256:raise ValueError('approved plan pin mismatch')
        plan=json.loads(raw,object_pairs_hook=unique)
        if a.observed:result=compare(plan,json.loads(bounded(a.observed),object_pairs_hook=unique))
        else:result=reference(plan)
    except (OSError,ValueError,TypeError,KeyError,RecursionError):p.exit(2,'causal label evidence unavailable\n')
    print(json.dumps(result,sort_keys=True));return int(a.observed is not None and not result['matched'])
if __name__=='__main__':raise SystemExit(main())
