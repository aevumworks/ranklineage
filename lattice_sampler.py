"""Dependency-free current-state degree-preserving ring-distance sampler."""
import argparse
from collections import Counter
import hashlib
import json
import random
from lattice_trace_receipt import review,read,unique


def sample(plan,attempts,seed,require_connected=True):
    if (type(attempts)is not int or not 1<=attempts<=100000 or
            type(seed)is not int or not 0<=seed<2**64 or
            type(require_connected)is not bool):
        raise ValueError("bounded attempts, explicit unsigned seed and connectivity policy")
    # Admit the same initial graph with an independent empty trace.
    review(plan,{"swaps":[],"final_edges":plan["edges"]})
    order=plan["order"];positions={v:i for i,v in enumerate(order)}
    n=len(order)
    def pair(a,b):
        return (a,b) if a<b else (b,a)
    def distance(e):
        d=e[1]-e[0];return min(d,n-d)
    # Stable initial order; edge slots remain populated throughout sampling.
    edges=sorted(pair(positions[u],positions[v]) for u,v in plan["edges"])
    if len(edges)<2:
        raise ValueError("two initial edges required")
    state=set(edges)
    neighbors=[set() for _ in order]
    def add(e):
        a,b=e;state.add(e);neighbors[a].add(b);neighbors[b].add(a)
    def remove(e):
        a,b=e;state.remove(e);neighbors[a].remove(b);neighbors[b].remove(a)
    for a,b in edges:
        neighbors[a].add(b);neighbors[b].add(a)
    def connected():
        seen={0};queue=[0]
        while queue:
            v=queue.pop()
            for u in neighbors[v]-seen:
                seen.add(u);queue.append(u)
        return len(seen)==n
    if require_connected and not connected():
        raise ValueError("connected initial graph required")
    def named(e):
        return [order[e[0]],order[e[1]]]
    counts=Counter({"accepted":0,"shared_endpoint":0,"already_exists":0,
                    "lengthens":0,"disconnects":0})
    swaps=[];rng=random.Random(seed);trace_bytes=0
    for _ in range(attempts):
        i,j=rng.sample(range(len(edges)),2)
        old=(edges[i],edges[j])
        a,b=old[0];c,d=old[1]
        if len({a,b,c,d})!=4:
            counts["shared_endpoint"]+=1;continue
        if rng.randrange(2):
            proposed=(pair(a,c),pair(b,d))
        else:
            proposed=(pair(a,d),pair(b,c))
        if any(e in state for e in proposed):
            counts["already_exists"]+=1;continue
        if sum(map(distance,proposed))>sum(map(distance,old)):
            counts["lengthens"]+=1;continue
        for e in old:remove(e)
        for e in proposed:add(e)
        if require_connected and not connected():
            for e in proposed:remove(e)
            for e in old:add(e)
            counts["disconnects"]+=1;continue
        edges[i],edges[j]=proposed
        swap={"add":[named(x) for x in proposed],"remove":[named(x) for x in old]}
        trace_bytes+=len(json.dumps(swap,sort_keys=True))+2
        if trace_bytes>8*1024*1024:
            raise ValueError("accepted trace byte budget")
        swaps.append(swap)
        counts["accepted"]+=1
    trace={"swaps":swaps,"final_edges":[named(x) for x in sorted(state)]}
    if len(json.dumps(trace,sort_keys=True).encode("utf-8"))+1>8*1024*1024:
        raise ValueError("trace file byte budget")
    receipt=review(plan,trace)
    if not receipt["accepted"] or sum(counts.values())!=attempts:
        raise RuntimeError("independent trajectory acceptance failed")
    return {"attempts":attempts,"seed":seed,"require_connected":require_connected,
            "counts":dict(counts),"trace":trace,"receipt":receipt}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan")
    p.add_argument("--plan-sha256",required=True)
    p.add_argument("--attempts",type=int,required=True)
    p.add_argument("--seed",type=int,required=True)
    p.add_argument("--allow-disconnected",action="store_true")
    p.add_argument("--trace-only",action="store_true")
    a=p.parse_args()
    try:
        raw=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:
            raise ValueError("approved graph digest")
        result=sample(json.loads(raw,object_pairs_hook=unique),a.attempts,a.seed,not a.allow_disconnected)
    except (ValueError,TypeError,KeyError,OSError,RecursionError):
        p.exit(2,"ring sampling evidence unavailable\n")
    print(json.dumps(result["trace"] if a.trace_only else result,sort_keys=True))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
