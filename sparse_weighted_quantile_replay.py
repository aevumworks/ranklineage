"""Compare an explicit sparse inverse-CDF contract to native dense NumPy controls."""
import json
import numpy as np
import scipy
from scipy.sparse import csc_matrix
from sparse_weighted_quantile import quantiles


def native(plan):
    weights=np.asarray(plan["weights"],dtype=np.int64)
    data=[];indices=[];ptr=[0]
    for col in plan["columns"]:
        for i,v in sorted(col):indices.append(i);data.append(v)
        ptr.append(len(indices))
    matrix=csc_matrix((np.asarray(data,dtype=np.int64),indices,ptr),shape=(len(weights),len(plan["columns"])))
    # Preserve explicitly stored zeros: do not eliminate_zeros().
    probs=[a/b for a,b in plan["probabilities"]]
    result=[]
    for j in range(matrix.shape[1]):
        if plan["implicit_zero_policy"]=="include":
            vals=matrix[:,j].toarray().ravel();w=weights
        else:
            lo,hi=matrix.indptr[j:j+2]
            vals=matrix.data[lo:hi];w=weights[matrix.indices[lo:hi]]
        positive=w>0
        if not positive.any():result.append(None);continue
        result.append([int(x) for x in np.quantile(vals[positive],probs,weights=w[positive],method="inverted_cdf")])
    return result


def experiment():
    rng=np.random.default_rng(827)
    probs=[[0,1],[1,8],[1,4],[1,2],[3,4],[7,8],[1,1]]
    rows=[];calls=0
    for i in range(24):
        n=(7,13,31)[i%3]
        weights=rng.integers(0,6,size=n).tolist();weights[-1]=max(1,weights[-1])
        cols=[]
        for j in range(4):
            indices=rng.choice(n,size=(i+j)%n,replace=False).tolist()
            vals=rng.integers(-5,6,size=len(indices)).tolist()
            cols.append([[int(k),int(v)] for k,v in zip(indices,vals)])
        for policy in ("include","ignore"):
            plan={"weights":weights,"columns":cols,"probabilities":probs,"implicit_zero_policy":policy}
            r=quantiles(plan)["quantiles"];observed=native(plan)
            if r!=observed:raise RuntimeError("native finite weighted quantile differs")
            calls+=sum(v is not None for v in observed)
            rows.append({"case":i,"policy":policy,"values":observed})
    return {"numpy":np.__version__,"scipy":scipy.__version__,"native_column_calls":calls,"cases":rows}


if __name__=="__main__":print(json.dumps(experiment(),sort_keys=True,separators=(",",":")))
