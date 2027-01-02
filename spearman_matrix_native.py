"""Mixed native matrices and exact separate-domain Gram control."""
from decimal import Decimal
import json
import warnings
from itertools import product
import math
import numpy as np
import scipy
from scipy.stats import spearmanr,rankdata
from spearman_matrix_receipt import verify,exact_matrix

def native_rows(a):
    return [[None if math.isnan(float(v)) else Decimal(str(float(v))) for v in row] for row in a]

def replay():
    cases=[]
    for n,base,rotation in product((8,32,128),(2**52,2**53,2**60),(0,1)):
        # First two columns remain nonconstant even when large counters collapse.
        index=np.arange(n,dtype=np.int64)
        arrays=[(index % 7).astype(np.float64)/2,
                (index[::-1] % 11).astype(np.float64)/4,
                index+base,
                index[::-1]+base,
                (np.roll(index,rotation+1)//2)-base,
                (np.roll(index,rotation+2)%5).astype(np.float64)/8]
        labels=["metric-a","metric-b","counter-up","counter-down","counter-ties","metric-c"]
        values=[{"name":name,"values":[int(v) if a.dtype.kind=="i" else Decimal(str(float(v))) for v in a]} for name,a in zip(labels,arrays)]
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            raw=verify(values,labels,native_rows(spearmanr(np.column_stack(arrays),axis=0).statistic))
            ranked=np.column_stack([rankdata(a) for a in arrays])
            control=verify(values,labels,native_rows(spearmanr(ranked,axis=0).statistic))
        assert control["accepted"]
        # Integer Gram after ranking, where integer values cannot overflow:
        # n <= 100000 and |2r-(n+1)| <= n-1.
        centered=(2*ranked).astype(np.int64)-(n+1)
        assert (centered.T@centered).tolist()==exact_matrix(values)[1]
        cases.append(dict(n=n,base=base,rotation=rotation,raw_mismatches=raw["mismatched"],corrected=control["accepted"],gram=control["gram"]))
    return dict(scipy=scipy.__version__,numpy=np.__version__,cases=cases)
if __name__=="__main__":print(json.dumps(replay(),indent=2))
