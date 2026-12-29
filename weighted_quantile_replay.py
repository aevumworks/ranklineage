"""Native SciPy weighted inverted CDF; compare weighted, filtered and expanded calls."""
import itertools,json,math,warnings
import numpy as np
import scipy
from scipy.stats import quantile
from weighted_quantile_receipt import reference,qualify

PATTERNS=[
    ([100,"+inf",2],[0,2,3]),
    ([-5,"+inf","+inf",2],[0,1,2,1]),
    (["-inf","+inf",7,0],[2,2,1,0]),
    ([-100,1,2,4],[0,2,3,1]),
    (["+inf",3,9,"-inf"],[0,2,0,1]),
]
Q=((0,1),(1,4),(1,2),(3,4),(7,10),(1,1))

def decode(v):return float(v) if type(v) is str else float(v)
def encode(v):
    v=float(v)
    if math.isnan(v):return None
    if math.isinf(v):return "+inf" if v>0 else "-inf"
    if v.is_integer() and abs(v)<=2**53:return int(v)
    return None

def replay():
    summaries=[];total={k:0 for k in ("native","filtered","expanded","direct_rank")}
    for i,(values,weights) in enumerate(PATTERNS):
        expected=[reference(values,weights,n,d) for n,d in Q]
        counts={k:0 for k in total};nans={k:0 for k in total};q70={k:0 for k in total};permutations=0
        for order in itertools.permutations(range(len(values))):
            permutations+=1
            v=[values[j] for j in order];w=[weights[j] for j in order]
            if [reference(v,w,n,d) for n,d in Q]!=expected:raise ValueError("reference order")
            x=np.array([decode(k) for k in v]);weights_arr=np.array(w)
            q=np.array([n/d for n,d in Q])
            with warnings.catch_warnings():
                warnings.simplefilter("ignore",RuntimeWarning)
                methods={
                    "native":quantile(x,q,weights=weights_arr,method="inverted_cdf"),
                    "filtered":quantile(x[weights_arr>0],q,weights=weights_arr[weights_arr>0],method="inverted_cdf"),
                    "expanded":quantile(np.repeat(x,weights_arr),q,method="inverted_cdf"),
                }
            # Independent direct rank selection in the small expanded synthetic
            # array avoids interpolating infinity; no production expansion.
            expanded=np.sort(np.repeat(x,weights_arr));size=len(expanded)
            methods["direct_rank"]=[expanded[max(1,(n*size+d-1)//d)-1] for n,d in Q]
            for name,result in methods.items():
                count=sum(not qualify(encode(val),want) for val,want in zip(result,expected))
                counts[name]+=count;total[name]+=count
                nans[name]+=sum(math.isnan(float(val)) for val in result)
                q70[name]+=int(not qualify(encode(result[4]),expected[4]))
        summaries.append({"pattern":i,"permutations":permutations,"quantiles":len(Q),
                          "expected":expected,"mismatches":counts,"nan_results":nans,"q70_mismatches":q70})
    return {"scipy":scipy.__version__,"numpy":np.__version__,"patterns":summaries,"mismatches":total,
            "quantile_decisions_per_method":sum(r["permutations"]*r["quantiles"] for r in summaries)}
if __name__=="__main__":print(json.dumps(replay(),indent=2,sort_keys=True))
