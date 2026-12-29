"""Capture actual native weighted and rank-selection results as literal JSON."""
import json,sys,warnings
from pathlib import Path
import numpy as np
import scipy
from scipy.stats import quantile
from weighted_quantile_replay import encode
def save(path,doc):path.write_text(json.dumps(doc,separators=(",",":"),sort_keys=True)+"\n",encoding="utf8")
def main(out):
    out.mkdir(parents=True,exist_ok=True)
    q=[[0,1],[7,10],[1,1]]
    values=[100,"+inf",2];weights=[0,2,3];p=np.array([n/d for n,d in q])
    save(out/"plan.json",{"values":values,"weights":weights,"probabilities":q})
    x=np.array([float(v) for v in values]);w=np.array(weights)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore",RuntimeWarning)
        results={"native":quantile(x,p,weights=w,method="inverted_cdf"),
                 "reordered":quantile(x[[1,0,2]],p,weights=w[[1,0,2]],method="inverted_cdf"),
                 "filtered":quantile(x[w>0],p,weights=w[w>0],method="inverted_cdf"),
                 "expanded":quantile(np.repeat(x,w),p,method="inverted_cdf")}
    expanded=np.sort(np.repeat(x,w));n=len(expanded)
    results["direct_rank"]=[expanded[max(1,(a*n+b-1)//b)-1] for a,b in q]
    for name,vals in results.items():save(out/(name+".json"),[encode(v) for v in vals])
    print(scipy.__version__)
if __name__=="__main__":main(Path(sys.argv[1]))
