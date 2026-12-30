"""Evaluate rank-AP tie bounds on actual sklearn digits KNN votes.

The independent rank-order loop checks both exact bounds for each of
50 conditions. Equal-distance neighbor selection can vary across
native execution environments; a frozen vote hash is not itself a
correctness requirement for this independent bounds check.
"""
from fractions import Fraction
from itertools import combinations
import hashlib
import json
from average_precision_ties import assess


def replay():
    import numpy as np
    import sklearn
    from sklearn.datasets import load_digits
    from sklearn.model_selection import train_test_split
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.metrics import average_precision_score
    x,y=load_digits(return_X_y=True)
    train,test=train_test_split(np.arange(len(y)),test_size=.3,random_state=42,stratify=y)
    models=(1,3,5,11,21)
    scores=[]
    for k in models:
        p=KNeighborsClassifier(n_neighbors=k,n_jobs=1).fit(x[train],y[train]).predict_proba(x[test])
        v=np.rint(p*k).astype(int)
        assert np.array_equal(v/k,p)
        scores.append(v)
    def digest(a):
        return hashlib.sha256(json.dumps(a.tolist(),separators=(",",":")).encode()).hexdigest()
    sensitive=outside=guaranteed=reversals=0
    widest=None
    for c in range(10):
        truth=y[test]==c
        orders=(np.argsort(truth,kind="stable"),np.argsort(~truth,kind="stable"))
        bounds=[]
        for k,v in zip(models,scores):
            score=v[:,c]
            r=assess([{"id":str(int(t)),"score":int(s),"relevant":bool(label)}
                      for t,s,label in zip(test,score,truth)])
            a,b=map(Fraction,r["rank_average_precision_bounds"])
            independent=[]
            for order in orders:
                hit=0
                total=Fraction(0)
                for rank,i in enumerate(order[np.argsort(-score[order],kind="stable")],1):
                    if truth[i]:
                        hit+=1
                        total+=Fraction(hit,rank)
                independent.append(total/hit)
            assert independent==[a,b]
            sensitive+=a!=b
            threshold=float(average_precision_score(truth,score))
            outside+=threshold<float(a)-1e-12 or threshold>float(b)+1e-12
            if widest is None or b-a>widest[0]:
                widest=(b-a,c,k,a,b,threshold)
            bounds.append((a,b))
        for i,j in combinations(range(len(models)),2):
            a,b=bounds[i],bounds[j]
            guaranteed+=a[0]>b[1] or b[0]>a[1]
            reversals+=(a[0]-b[0])*(a[1]-b[1])<0
    width,digit,k,lo,hi,threshold=widest
    return {"sklearn":sklearn.__version__,"numpy":np.__version__,
            "roster":len(test),"test_index_sha256":digest(test),
            "vote_sha256":[digest(v) for v in scores],"conditions":50,
            "tie_sensitive_conditions":sensitive,"pair_comparisons":100,
            "guaranteed_strict_comparisons":guaranteed,"shared_order_strict_reversals":reversals,
            "threshold_ap_outside_rank_bounds":outside,
            "widest":{"digit":digit,"neighbors":k,"rank_ap_bounds":[float(lo),float(hi)],
                      "width":float(width),"sklearn_threshold_ap":threshold}}


if __name__=="__main__":
    print(json.dumps(replay(),indent=2,sort_keys=True))
