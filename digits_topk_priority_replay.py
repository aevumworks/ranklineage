"""Native sklearn top-k classification with equal scores and relabelled columns."""
import json

from topk_priority_receipt import assess


def replay():
    import numpy as np
    from sklearn.datasets import load_digits
    from sklearn.model_selection import train_test_split
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.metrics import top_k_accuracy_score
    x,y=load_digits(return_X_y=True)
    train,test=train_test_split(np.arange(len(y)),test_size=.30,random_state=42,stratify=y)
    p=KNeighborsClassifier(n_neighbors=4,n_jobs=1).fit(x[train],y[train]).predict_proba(x[test])
    labels=[str(i) for i in range(10)]
    doc={"classes":labels,"rows":[{"id":str(int(i)),"probabilities":[str(float(v)) for v in vals]}
                                     for i,vals in zip(test,p)]}
    truth={str(int(i)):str(int(y[i])) for i in test}
    results=[]
    # Re-encode the same named classes using arbitrary priorities.
    def native(order,k):
        ascending=list(reversed([int(c) for c in order]))
        encoding={c:i for i,c in enumerate(ascending)}
        actual=[encoding[int(y[i])] for i in test]
        return int(top_k_accuracy_score(actual,p[:,ascending],k=k,labels=np.arange(10),normalize=False))
    for k in (1,2,3):
        r=assess(doc,truth,k)
        r["native_declared_last_column_first_hits"]=native(labels[::-1],k)
        r["native_declared_first_column_first_hits"]=native(labels,k)
        r["native_min_witness_hits"]=native(r["min_priority_highest_first"],k)
        r["native_max_witness_hits"]=native(r["max_priority_highest_first"],k)
        for field,native_field in (("declared_last_column_first_hits","native_declared_last_column_first_hits"),
                                   ("declared_first_column_first_hits","native_declared_first_column_first_hits"),
                                   ("shared_priority_min_hits","native_min_witness_hits"),
                                   ("shared_priority_max_hits","native_max_witness_hits")):
            if r[field]!=r[native_field]:raise RuntimeError("native tie-policy mismatch")
        results.append(r)
    return {"dataset":"sklearn load_digits","test_rows":len(test),"neighbors":4,
            "split_seed":42,"metrics":results}


if __name__=="__main__":
    print(json.dumps(replay(),sort_keys=True,indent=2))
