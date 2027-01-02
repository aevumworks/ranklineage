"""Actual SciPy mixed-dtype coefficient controls; no p-value assertions."""
from decimal import Decimal
import json
import itertools
import math
import warnings
import numpy as np
import scipy
from scipy.stats import spearmanr,spearmanrho,rankdata
from spearman_rank_receipt import check

def value(v):
    return None if math.isnan(float(v)) else Decimal(str(float(v)))

def replay():
    rows=[]
    templates=[([0,1,2,3,4,5,6,7],[1,2,3,4,5,6,7,8]),
               ([0,1,2,3,4,5,6,7],[8,7,6,5,4,3,2,1]),
               ([0,1,2,3,4,5,6,7],[1,2,3,4,6,5,8,7]),
               ([0,1,1,2,4,4,6,7],[1,2,1,2,2,5,6,2])]
    for base,(dx,y),kind in itertools.product((0,2**52,2**53,2**60,-2**60),templates,("integer","float")):
        x=[base+i for i in dx];y_exact=y if kind=="integer" else [Decimal(i)/2 for i in y]
        a=np.array(x,dtype=np.int64);b=np.array(y_exact,dtype=np.int64 if kind=="integer" else np.float64)
        out={}
        for fn in (spearmanr,spearmanrho):
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                raw=value(fn(a,b).statistic)
                independent=value(fn(rankdata(a),rankdata(b)).statistic)
            r=check(x,y_exact,raw);control=check(x,y_exact,independent)
            assert control["accepted"]
            out[fn.__name__]=dict(raw=r,typed_rank_control=control)
        rows.append(dict(base=base,case=templates.index((dx,y)),kind=kind,result=out))
    return dict(scipy=scipy.__version__,numpy=np.__version__,cases=rows)
if __name__=="__main__":print(json.dumps(replay(),indent=2))
