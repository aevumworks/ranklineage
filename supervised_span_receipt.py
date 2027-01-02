"""Explicit, pre-tokenized supervised spans for ordinary causal SFT batches."""
import argparse
import json
from causal_label_receipt import reference as ordinary_reference,collate as ordinary_collate
from causal_label_receipt import token,IGNORE,sha,bounded,unique


def reference(plan):
    if not isinstance(plan,dict) or set(plan)!={'batch','supervised_spans'}:
        raise ValueError('explicit batch and per-row supervised spans required')
    batch=plan['batch'];out=ordinary_reference(batch);ranges=plan['supervised_spans']
    if not isinstance(ranges,list) or len(ranges)!=len(batch['sequences']):
        raise ValueError('one span roster per original row')
    allowed=0;labels=[]
    for tokens,row,spans in zip(batch['sequences'],out['input_ids'],ranges):
        if not isinstance(spans,list) or len(spans)>len(tokens):raise ValueError('invalid span roster')
        end=0;label=[IGNORE]*len(row)
        offset=len(row)-len(tokens) if batch['padding_side']=='left' else 0
        for span in spans:
            if (not isinstance(span,list) or len(span)!=2 or any(type(v) is not int for v in span)
                    or not 1<=span[0]<span[1]<=len(tokens) or span[0]<end):
                raise ValueError('ordered non-overlapping spans with an active predecessor required')
            start,end=span
            label[offset+start:offset+end]=tokens[start:end]
            allowed+=end-start
        labels.append(label)
    if not allowed:raise ValueError('no supervised targets in batch')
    out['labels']=labels
    return out


def compare(plan,observed):
    expected=reference(plan)
    if not isinstance(observed,dict) or set(observed)!=set(expected):
        raise ValueError('three observed matrices required')
    for field,matrix in observed.items():
        if not isinstance(matrix,list) or len(matrix)!=len(expected[field]) or any(not isinstance(row,list) or len(row)!=len(expected[field][0]) for row in matrix):
            return dict(matched=False,reason='shape mismatch',field=field)
        valid=(lambda v:type(v) is int and v in (0,1)) if field=='attention_mask' else (lambda v:token(v) or (field=='labels' and type(v) is int and v==IGNORE))
        if any(not valid(v) for row in matrix for v in row):raise ValueError('invalid observed integer cell')
    differences={k:sum(a!=b for ar,br in zip(expected[k],observed[k]) for a,b in zip(ar,br)) for k in expected}
    eos=plan['batch']['eos_id'];counts=dict(supervised=0,supervised_eos=0,masked_supervised=0,masked_supervised_eos=0,
                                            wrong_supervised_id=0,prompt_supervised=0,padding_supervised=0)
    for mask,want,got in zip(expected['attention_mask'],expected['labels'],observed['labels']):
        for m,a,b in zip(mask,want,got):
            if a!=IGNORE:
                counts['supervised']+=1
                counts['supervised_eos']+=a==eos
                if b==IGNORE:
                    counts['masked_supervised']+=1
                    counts['masked_supervised_eos']+=a==eos
                elif a!=b:counts['wrong_supervised_id']+=1
            elif b!=IGNORE:
                counts['prompt_supervised' if m else 'padding_supervised']+=1
    return dict(matched=not any(differences.values()),mismatches=differences,**counts)


def collate(tokenizer,plan):
    """Use validated native padding; only explicitly approved targets get labels."""
    import numpy as np
    expected=reference(plan)
    base=ordinary_collate(tokenizer,plan['batch'])
    return dict(input_ids=base['input_ids'],attention_mask=base['attention_mask'],labels=np.array(expected['labels'],dtype=np.int64))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan');p.add_argument('--require-plan-sha256',required=True);p.add_argument('--observed')
    a=p.parse_args()
    try:
        raw=bounded(a.plan)
        if sha(raw)!=a.require_plan_sha256:raise ValueError('approved plan pin mismatch')
        plan=json.loads(raw,object_pairs_hook=unique)
        result=compare(plan,json.loads(bounded(a.observed),object_pairs_hook=unique)) if a.observed else reference(plan)
    except (OSError,ValueError,TypeError,KeyError,RecursionError):p.exit(2,'span label evidence unavailable\n')
    print(json.dumps(result,sort_keys=True));return int(a.observed is not None and not result['matched'])
if __name__=='__main__':raise SystemExit(main())
