"""Exact top-k over disjoint complete shards using one global source ordinal."""
import heapq
from nullable_topk_receipt import _validate,review,MAX_ROWS

MAX_SHARDS=512


def select_partitioned(plan,shards):
    order,k,rows,source_ids=_validate(plan)
    if not isinstance(shards,list) or not 1<=len(shards)<=MAX_SHARDS:
        raise ValueError("bounded complete shard roster required")
    by_id={row["id"]:(idx,row["scores"]) for idx,row in enumerate(rows)}
    seen=set()
    for shard in shards:
        if not isinstance(shard,list) or not shard or len(shard)>MAX_ROWS:
            raise ValueError("nonempty bounded shard required")
        for ident in shard:
            if type(ident) is not str or ident not in source_ids or ident in seen:
                raise ValueError("shards must form a disjoint source roster")
            seen.add(ident)
    if seen!=source_ids:raise ValueError("shard roster incomplete")
    def key(ident):
        idx,scores=by_id[ident]
        return tuple((v is None,0 if v is None else v if d=="asc" else -v)
                     for v,d in zip(scores,order))+(idx,)
    local=[heapq.nsmallest(k,shard,key=key) for shard in shards]
    # Under the same strict total order, every global top-k item must be
    # among the top-k of its own shard. Global ordinal is never recomputed.
    merged=heapq.nsmallest(k,(ident for shard in local for ident in shard),key=key)
    return {"local_ids":local,"merged_ids":merged}


def review_partitioned(plan,shards,observed_local,observed_global):
    expected=select_partitioned(plan,shards)
    if not isinstance(observed_local,list) or len(observed_local)!=len(shards):
        raise ValueError("explicit observed roster for every shard required")
    for roster in observed_local:
        if not isinstance(roster,list) or len(roster)>MAX_ROWS or any(type(x) is not str or not 1<=len(x)<=256 for x in roster):
            raise ValueError("bounded literal local IDs required")
    wrong=[i for i,(a,b) in enumerate(zip(expected["local_ids"],observed_local),1) if a!=b]
    final=review(plan,observed_global)
    return {"matched":not wrong and final["matched"],"different_local_shards":wrong,
            "shard_count":len(shards),"retained_local_candidates":sum(map(len,expected["local_ids"])),
            "global_receipt":final}


def verify_bytes(approved,observed,pin):
    """Check named shard receipts independently of delivery order."""
    import hashlib,json
    from nullable_topk_receipt import MAX_BYTES
    if type(approved) is not bytes or hashlib.sha256(approved).hexdigest()!=pin:
        raise ValueError('approved plan digest')
    def unique(pairs):
        out={}
        for k,v in pairs:
            if k in out:raise ValueError('duplicate JSON field')
            out[k]=v
        return out
    def invalid(_):raise ValueError('nonfinite JSON')
    def parse(raw):
        if type(raw) is not bytes or not 1<=len(raw)<=MAX_BYTES:raise ValueError('JSON byte budget')
        return json.loads(raw.decode('utf-8'),object_pairs_hook=unique,parse_constant=invalid)
    plan,actual=parse(approved),parse(observed)
    if type(plan) is not dict or set(plan)!={'selection','shards'} or type(actual) is not dict or set(actual)!={'plan_sha256','local','merged_ids'} or actual['plan_sha256']!=pin:
        raise ValueError('explicit bound shard plan and result')
    shards,local=plan['shards'],actual['local']
    if type(shards) is not dict or not 1<=len(shards)<=MAX_SHARDS or any(type(k) is not str or not 1<=len(k)<=128 for k in shards) or type(local) is not dict or set(local)!=set(shards):
        raise ValueError('named shard roster')
    names=sorted(shards)
    report=review_partitioned(plan['selection'],[shards[k] for k in names],[local[k] for k in names],actual['merged_ids'])
    return report|{'plan_sha256':pin,'observed_sha256':hashlib.sha256(observed).hexdigest(),'local_results':len(names)}


def main():
    import argparse,json
    from pathlib import Path
    from nullable_topk_receipt import MAX_BYTES
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('approved',type=Path);p.add_argument('observed',type=Path);p.add_argument('--require-plan-sha256',required=True);a=p.parse_args()
    def read(path):
        with path.open('rb') as f:return f.read(MAX_BYTES+1)
    try:report=verify_bytes(read(a.approved),read(a.observed),a.require_plan_sha256)
    except (OSError,ValueError,RecursionError,OverflowError):p.exit(2,'partition evidence unavailable\n')
    print(json.dumps(report,sort_keys=True));return int(not report['matched'])

if __name__=='__main__':raise SystemExit(main())
