"""Count strict maximal subtree cuts for many approved binary64 thresholds."""
import argparse
from bisect import bisect_left
import hashlib
import json
from pathlib import Path
from nullable_topk_receipt import _read
from threshold_tree_receipt import binary64,MAX_LEAVES

MAX_THRESHOLDS=100_000


def event_heights(plan):
    """Validate a full binary tree; collect the subtree maximum of every merge."""
    if type(plan) is not dict or set(plan)!={"leaf_ids","merges","threshold_hex"}:
        raise ValueError("approved full tree and threshold required")
    ids,merges=plan["leaf_ids"],plan["merges"]
    if (type(ids) is not list or not 1<=len(ids)<=MAX_LEAVES or
            any(type(x) is not str or not 1<=len(x)<=256 for x in ids) or
            len(set(ids))!=len(ids) or type(merges) is not list or len(merges)!=len(ids)-1):
        raise ValueError("full binary tree and distinct leaf IDs required")
    binary64(plan["threshold_hex"])
    n=len(ids)
    active=[True]*n+[False]*(n-1)
    height=[0.0]*(2*n-1)
    for node,merge in enumerate(merges,n):
        if type(merge) is not dict or set(merge)!={"children","distance_hex"}:
            raise ValueError("merge shape")
        pair=merge["children"]
        if (type(pair) is not list or len(pair)!=2 or
                any(type(x) is not int or not 0<=x<node or not active[x] for x in pair) or pair[0]==pair[1]):
            raise ValueError("merge must consume two active subtrees")
        a,b=pair
        active[a]=active[b]=False;active[node]=True
        height[node]=max(binary64(merge["distance_hex"]),height[a],height[b])
    if sum(active)!=1 or not active[-1]:
        raise ValueError("tree not fully connected")
    return sorted(height[n:])


def sweep(plan,thresholds):
    if type(thresholds) is not list or not 1<=len(thresholds)<=MAX_THRESHOLDS:
        raise ValueError("bounded nonempty threshold roster")
    values=[binary64(x) for x in thresholds]
    heights=event_heights(plan)
    n=len(heights)+1
    return [{"threshold_hex":token,"clusters":n-bisect_left(heights,t)}
            for token,t in zip(thresholds,values)]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("thresholds",type=Path)
    p.add_argument("--plan-sha256",required=True);p.add_argument("--thresholds-sha256",required=True)
    a=p.parse_args()
    try:
        raw,plan=_read(a.plan);ts,thresholds=_read(a.thresholds)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256 or hashlib.sha256(ts).hexdigest()!=a.thresholds_sha256:
            raise ValueError("approved digest mismatch")
        r=sweep(plan,thresholds)
    except (ValueError,TypeError,OSError,OverflowError,RecursionError,UnicodeError):
        p.exit(2,"threshold sweep evidence unavailable\n")
    print(json.dumps({"scope":"strict_subtree_cluster_counts","counts":r},sort_keys=True));return 0


if __name__=="__main__":raise SystemExit(main())
