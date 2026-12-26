"""Native sklearn Digits comparison using fixed predictions and two PR summaries."""
from itertools import combinations
import hashlib
import json
from pr_integration_receipt import metrics,order


def replay():
    import numpy as np
    import sklearn
    from sklearn.datasets import load_digits
    from sklearn.metrics import average_precision_score,auc,precision_recall_curve
    from sklearn.model_selection import train_test_split
    from sklearn.neighbors import KNeighborsClassifier
    x,y=load_digits(return_X_y=True)
    train,test=train_test_split(np.arange(len(y)),test_size=.3,random_state=42,stratify=y)
    models=(1,3,5,11,21)
    votes={}
    for k in models:
        p=KNeighborsClassifier(n_neighbors=k,n_jobs=1).fit(x[train],y[train]).predict_proba(x[test])
        v=np.rint(p*k).astype(int)
        assert np.array_equal(v/k,p)
        votes[k]=v
    cases=[];reversals=[];top=[]
    for digit in range(10):
        truth=(y[test]==digit).tolist()
        values={}
        for k in models:
            score=votes[k][:,digit].tolist()
            ap,trap=metrics(truth,score)
            precision,recall,_=precision_recall_curve(truth,score)
            native_ap=float(average_precision_score(truth,score))
            native_trap=float(auc(recall,precision))
            assert abs(float(ap)-native_ap)<1e-12
            assert abs(float(trap)-native_trap)<1e-12
            values[k]=(ap,trap)
            cases.append({"digit":digit,"k":k,"ap":str(ap),"trapezoid":str(trap),
                          "sklearn_ap":native_ap,"sklearn_trapezoid":native_trap})
        for a,b in combinations(models,2):
            oa=order(values[a][0],values[b][0]);ot=order(values[a][1],values[b][1])
            if {oa,ot}=={"a","b"}:
                reversals.append({"digit":digit,"a_k":a,"b_k":b,
                                  "ap_winner":a if oa=="a" else b,"trapezoid_winner":a if ot=="a" else b})
        top.append({"digit":digit,"ap":[k for k in models if values[k][0]==max(v[0] for v in values.values())],
                    "trapezoid":[k for k in models if values[k][1]==max(v[1] for v in values.values())]})
    digest=lambda a:hashlib.sha256(json.dumps(a.tolist(),separators=(",",":")).encode()).hexdigest()
    return {"sklearn":sklearn.__version__,"numpy":np.__version__,"roster":len(test),
            "test_index_sha256":digest(test),"vote_sha256":{str(k):digest(v) for k,v in votes.items()},
            "conditions":len(cases),"pair_comparisons":100,"strict_reversals":reversals,"top_sets":top,"cases":cases}


if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
