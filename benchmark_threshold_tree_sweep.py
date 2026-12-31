"""Compare counts-only batch query with repeated full-partition review."""
import hashlib
import json
import math
import statistics
import time
from threshold_tree_receipt import expected
from threshold_tree_sweep import sweep


def benchmark(n=20000,k=128,balanced=False):
    # A deep, deliberately nonmonotone synthetic tree, no native model fit.
    plan={"leaf_ids":[f"id{i:05d}" for i in range(n)],
          "merges":[{"children":[0,1],"distance_hex":1.0.hex()}]+[
              {"children":[i,n+i-2],"distance_hex":float((37*i)%101).hex()}
              for i in range(2,n)],"threshold_hex":0.0.hex()}
    if balanced:
        nodes=list(range(n));merges=[]
        while len(nodes)>1:
            next_level=[]
            for i in range(0,len(nodes),2):
                if i+1==len(nodes):next_level.append(nodes[i]);continue
                next_level.append(n+len(merges))
                merges.append({"children":[nodes[i],nodes[i+1]],"distance_hex":float((37*len(merges))%101).hex()})
            nodes=next_level
        plan["merges"]=merges
    thresholds=[float((13*i)%103).hex() for i in range(k)]
    thresholds[0]=math.nextafter(1.,math.inf).hex()
    funcs={"repeated":lambda:[len(expected(dict(plan,threshold_hex=t))) for t in thresholds],
           "sweep":lambda:[row["clusters"] for row in sweep(plan,thresholds)]}
    times={k:[] for k in funcs}
    for i in range(3):
        order=list(funcs)
        if i%2:order.reverse()
        answers={}
        for name in order:
            start=time.perf_counter();answers[name]=funcs[name]();times[name].append(time.perf_counter()-start)
        if answers["repeated"]!=answers["sweep"]:raise RuntimeError("count mismatch")
    return {"shape":"balanced" if balanced else "chain","leaves":n,"thresholds":k,"counts_sha256":hashlib.sha256(json.dumps(answers["sweep"],separators=(",",":")).encode()).hexdigest(),
            "median_seconds":{name:statistics.median(t) for name,t in times.items()}}


if __name__=="__main__":print(json.dumps([benchmark(),benchmark(8192,128,True)],indent=2,sort_keys=True))
