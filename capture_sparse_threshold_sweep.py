"""Capture actual selected sparse threshold sweeps for a dependency-free trial."""
import json
import numpy as np
from scipy import sparse
import scipy,sklearn
from sklearn.preprocessing import LabelBinarizer
from sparse_threshold_sweep_replay import digest

def capture():
    fixtures=[
        ("binary-csr",sparse.csr_matrix,
         [[0.],[.25],[.5],[.75],[1.],[.875],[.125],[.625]],
         [[False],[False],[False],[True],[True],[True],[False],[False]]),
        ("multilabel-csc",sparse.csc_array,
         [[.25,.75,0],[.5,.625,1],[.875,.25,.5],[0,.125,.75],[.75,.5,.25]],
         [[False,True,False],[False,False,True],[True,False,False],[False,False,True],[True,False,False]])]
    records={};thresholds=(.25,.5,.75)
    for name,factory,rows,truth in fixtures:
        arr=np.array(rows,dtype=np.float64)
        lb=LabelBinarizer().fit([0,1] if name=="binary-csr" else np.array(truth,dtype=int))
        for order_name,order in (("ascending",thresholds),("descending",thresholds[::-1])):
            for mode in ("reuse","copy"):
                src=factory(arr)
                # This approved plan is made from literal fixture scores and
                # the original storage before calling the estimator.
                plan={"source_sha256":digest(src),"labels":[str(j) for j in range(arr.shape[1])],
                      "rows":[{"id":str(i),"truth":y,"scores_hex":[float(v).hex() for v in row]} for i,(y,row) in enumerate(zip(truth,rows))],
                      "thresholds_hex":[float(t).hex() for t in thresholds]}
                observed=[]
                for t in order:
                    before=digest(src)
                    current=src if mode=="reuse" else src.copy()
                    native=lb.inverse_transform(current,threshold=t)
                    if sparse.issparse(native):native=native.toarray()
                    pred=np.asarray(native).reshape(arr.shape)
                    observed.append({"threshold_hex":float(t).hex(),"source_before_sha256":before,"source_after_sha256":digest(src),
                                     "rows":[{"id":str(i),"prediction":[bool(v) for v in row]} for i,row in enumerate(pred)]})
                records[f"{name}/{order_name}/{mode}"]={"plan":plan,"observed":observed}
    return {"sklearn":sklearn.__version__,"scipy":scipy.__version__,"records":records}

if __name__=="__main__":print(json.dumps(capture(),sort_keys=True,separators=(",",":")))
