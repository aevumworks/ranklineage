"""Exact matched-omission benchmark on invented benchmark scores."""
from io import StringIO
from itertools import product
import hashlib
import json
from random import Random
from time import perf_counter
from rankdiff import grid,load_rows,ranking,compare_order,_omission_support

def baseline(dataset,pairs):
    models,design,_=dataset
    counts={tuple(p):[0,0] for p in pairs}
    subsets=0
    for starts in product(*design.values()):
        subsets+=1
        leave=dict(zip(design,starts))
        h=ranking(dataset,'harmonic',models,leave)
        ar=ranking(dataset,'arithmetic',models,leave)
        for x,y in counts:
            d=(h[x]-h[y])*(ar[x]-ar[y])
            counts[x,y][0]+=d<0
            counts[x,y][1]+=d==0
    return {'subsets':subsets,'old_rows_formula_reversals':[
        {'pair':list(p),'reversed_subsets':v[0],'tied_subsets':v[1]} for p,v in counts.items()]}

def replay():
    rng=Random(1625)
    lines=["model,stage,phase,episode,warmup_ticks,score\n"]
    for m in range(12):
        for s in range(4):
            for k in range(8):
                cents=rng.randint(0,1000)
                lines.append(f'M{m},s{s},blind,e{k},{k},{cents//100}.{cents%100:02d}\n')
    dataset=grid(load_rows(StringIO(''.join(lines))),'blind')
    models=dataset[0]
    pairs=compare_order(ranking(dataset,'harmonic',models),ranking(dataset,'arithmetic',models))['reversals']
    timings={}
    results=[]
    for name,fn in [('direct',baseline),('cached',_omission_support)]:
        start=perf_counter();report=fn(dataset,pairs);timings[name]=perf_counter()-start;results.append(report)
    assert results[0]==results[1]
    return {'models':12,'stages':4,'starts_per_stage':8,'subsets':4096,'reversal_pairs':len(pairs),
        'identical':True,'report_sha256':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest(),
        'seconds':timings}
if __name__=='__main__':print(json.dumps(replay(),indent=2))
