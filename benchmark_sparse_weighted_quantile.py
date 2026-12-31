"""Compare exact sparse query with a native dense-per-column reference."""
import json
import statistics
import time
import numpy as np
from sparse_weighted_quantile import quantiles
from sparse_weighted_quantile_replay import native

def run():
    rng=np.random.default_rng(112)
    n=40000;cols=32;k=256
    plan={"weights":rng.integers(1,5,size=n).tolist(),
          "columns":[[[i,v] for i,v in zip(rng.choice(n,size=k,replace=False).tolist(),
                                          rng.integers(-5,6,size=k).tolist())] for _ in range(cols)],
          "probabilities":[[0,1],[1,8],[1,2],[7,8],[1,1]],"implicit_zero_policy":"include"}
    functions={"dense_column_control":lambda:native(plan),"sparse":lambda:quantiles(plan)["quantiles"]}
    times={name:[] for name in functions}
    for i in range(5):
        order=list(functions)
        if i%2:order.reverse()
        results={}
        for name in order:
            start=time.perf_counter();results[name]=functions[name]();times[name].append(time.perf_counter()-start)
        if results["dense_column_control"]!=results["sparse"]:raise RuntimeError("different quantile outputs")
    return {"rows":n,"columns":cols,"stored_entries":k*cols,
            "dense_logical_values":n*cols,"same_quantiles":True,
            "median_seconds":{name:statistics.median(t) for name,t in times.items()}}

if __name__=="__main__":print(json.dumps(run(),indent=2,sort_keys=True))
