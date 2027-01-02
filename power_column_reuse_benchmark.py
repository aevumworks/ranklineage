"""Bounded timing replay; exact equality is required before any timing claim."""
import json,time,statistics
import numpy as np
import sklearn
from sklearn.preprocessing import PowerTransformer
from power_column_reuse import transform

def benchmark():
    rng=np.random.default_rng(63)
    unique=rng.normal(size=(256,8))
    results=[]
    for repeats in (1,8):
        x=np.asfortranarray(np.tile(unique,(1,repeats)))
        times=[[],[]]
        for round in range(3):
            for method in ((0,1) if round%2==0 else (1,0)):
                t=time.perf_counter()
                if method==0:
                    p=PowerTransformer();ref=p.fit_transform(np.array(x,order='F',copy=True));values=p.lambdas_
                else:
                    actual,lambdas,meta=transform(x)
                times[method].append(time.perf_counter()-t)
            if ref.tobytes()!=actual.tobytes() or values.tobytes()!=lambdas.tobytes():raise ValueError('exact output mismatch')
        a,b=map(statistics.median,times);results.append(dict(rows=256,columns=x.shape[1],unique=8,full_s=a,compact_s=b,speedup=a/b))
    return dict(sklearn=sklearn.__version__,results=results)
if __name__=='__main__':print(json.dumps(benchmark(),indent=2,sort_keys=True))
