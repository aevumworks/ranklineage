"""Complete fixed KNN grid: native verification of shared-priority ranking bounds."""
import itertools
import json
from paired_topk_priority_receipt import assess


def replay():
    import numpy as np
    from sklearn.datasets import load_digits
    from sklearn.model_selection import train_test_split
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.metrics import top_k_accuracy_score
    x,y=load_digits(return_X_y=True)
    train,test=train_test_split(np.arange(len(y)),test_size=.30,random_state=42,stratify=y)
    labels=[str(i) for i in range(10)]
    truth={str(int(i)):str(int(y[i])) for i in test}
    neighbors=[2,4,8,16,32]
    probs={n:KNeighborsClassifier(n_neighbors=n,n_jobs=1).fit(x[train],y[train]).predict_proba(x[test])
           for n in neighbors}
    docs={n:{"classes":labels,"rows":[{"id":str(int(i)),"probabilities":[str(float(v)) for v in vals]}
                     for i,vals in zip(test,p)]} for n,p in probs.items()}
    def native(p,order,k):
        asc=list(reversed([int(c) for c in order]))
        by_label={c:i for i,c in enumerate(asc)}
        return int(top_k_accuracy_score([by_label[int(y[i])] for i in test],p[:,asc],k=k,
                                        labels=np.arange(10),normalize=False))
    results=[]
    for k in (1,2,3):
        for a,b in itertools.combinations(neighbors,2):
            r=assess(docs[a],docs[b],truth,k)
            for w in (r["min_witness"],r["max_witness"]):
                order=w["priority_highest_first"]
                actual=(native(probs[a],order,k),native(probs[b],order,k))
                if actual!=(w["a_hits"],w["b_hits"]):
                    raise RuntimeError("native witness mismatch")
            r.update({"neighbors_a":a,"neighbors_b":b,"native_extrema_verified":True})
            results.append(r)
    return {"test_rows":len(test),"neighbors":neighbors,"split_seed":42,
            "comparisons":len(results),"strict_reversals":sum(r["strict_ranking_reversal_possible"] for r in results),
            "separate_bounds_wider":sum(r["separate_priority_loose_min"]<r["shared_min_b_minus_a"] or
                                       r["separate_priority_loose_max"]>r["shared_max_b_minus_a"] for r in results),
            "native_metric_invocations":4*len(results),"results":results}


if __name__=="__main__":
    print(json.dumps(replay(),sort_keys=True,indent=2))
