"""Explore actual KNN digits vote-score ties using a common roster."""
from itertools import combinations
import hashlib
import json
from precision_ties import assess


def replay():
    import numpy as np
    import sklearn
    from sklearn.datasets import load_digits
    from sklearn.model_selection import train_test_split
    from sklearn.neighbors import KNeighborsClassifier
    X,y=load_digits(return_X_y=True)
    train,test=train_test_split(np.arange(len(y)),test_size=.3,random_state=42,stratify=y)
    models=(1,3,5,11,21)
    cutoffs=(10,25,50,100)
    votes=[]
    for n in models:
        p=KNeighborsClassifier(n_neighbors=n,n_jobs=1).fit(X[train],y[train]).predict_proba(X[test])
        v=np.rint(p*n).astype(int)
        if not np.array_equal(v/n,p):
            raise AssertionError("native vote scores were not exactly recoverable")
        votes.append(v)
    def digest(x):
        return hashlib.sha256(json.dumps(x.tolist(),separators=(",",":")).encode()).hexdigest()
    ambiguous=guaranteed=0
    flips=[]
    for c in range(10):
        truth=y[test]==c
        orders=[np.argsort(truth,kind="stable"),np.argsort(~truth,kind="stable")]
        for k in cutoffs:
            counts=[]
            for v in votes:
                scores=v[:,c]
                r=assess([{"id":str(int(t)),"score":int(score),"relevant":bool(label)}
                          for t,score,label in zip(test,scores,truth)],k)
                actual=[int(truth[order[np.argsort(-scores[order],kind="stable")[:k]]].sum())
                        for order in orders]
                if actual!=r["relevant_count_bounds"]:
                    raise AssertionError("native sorting disagrees with exact tie bounds")
                ambiguous+=r["tie_order_changes_precision"]
                counts.append(actual)
            for i,j in combinations(range(len(models)),2):
                a,b=counts[i],counts[j]
                guaranteed+=a[0]>b[1] or b[0]>a[1]
                if (a[0]-b[0])*(a[1]-b[1])<0:
                    flips.append({"digit":c,"k":k,"models":[models[i],models[j]],"hits":[a,b]})
    return {"sklearn":sklearn.__version__,"numpy":np.__version__,"test_index_sha256":digest(test),
            "vote_sha256":[digest(v) for v in votes],"roster":len(test),"models":list(models),
            "cutoffs":list(cutoffs),"conditions":len(models)*10*len(cutoffs),
            "tie_sensitive_conditions":ambiguous,"pair_comparisons":len(list(combinations(models,2)))*10*len(cutoffs),
            "guaranteed_strict_comparisons":guaranteed,"shared_order_strict_reversals":flips}


if __name__=="__main__":
    print(json.dumps(replay(),indent=2,sort_keys=True))
