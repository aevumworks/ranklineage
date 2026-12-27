"""Export lossless integer neighbor votes from the fixed public Digits grid."""
import json


def fixture():
    import numpy as np
    from sklearn.datasets import load_digits
    from sklearn.model_selection import train_test_split
    from sklearn.neighbors import KNeighborsClassifier
    x,y=load_digits(return_X_y=True)
    train,test=train_test_split(np.arange(len(y)),test_size=.30,random_state=42,stratify=y)
    neighbors=[2,4,8,16,32]
    votes={}
    for n in neighbors:
        fitted=KNeighborsClassifier(n_neighbors=n,n_jobs=1).fit(x[train],y[train])
        if list(fitted.classes_)!=list(range(10)):raise RuntimeError("unexpected labels")
        p=fitted.predict_proba(x[test])
        v=(p*n).astype(int)
        if not np.array_equal(v/n,p) or not np.all(v.sum(axis=1)==n):
            raise RuntimeError("lossless vote encoding unavailable")
        votes[str(n)]=v.tolist()
    return {"schema":"ranklineage.digits-topk-votes.v1","dataset":"sklearn.load_digits",
            "split_seed":42,"classes":list(map(str,range(10))),"neighbors":neighbors,
            "sample_ids":list(map(str,map(int,test))),"truth":list(map(str,map(int,y[test]))),
            "votes":votes}


if __name__=="__main__":
    print(json.dumps(fixture(),sort_keys=True,separators=(",",":")))
