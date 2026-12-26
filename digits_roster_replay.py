"""Actual fixed Digits predictions; repeated IDs hide a changed evaluation roster."""
import hashlib
import json
from roster_audit import audit


def replay():
    import numpy as np
    import sklearn
    from sklearn.datasets import load_digits
    from sklearn.model_selection import train_test_split
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.linear_model import LogisticRegression
    from sklearn.neighbors import KNeighborsClassifier
    X,y=load_digits(return_X_y=True)
    train,test=train_test_split(np.arange(len(y)),test_size=.3,random_state=42,stratify=y)
    models=[KNeighborsClassifier(n_neighbors=3),
            make_pipeline(StandardScaler(),LogisticRegression(max_iter=1000,random_state=42))]
    a,b=[m.fit(X[train],y[train]).predict(X[test])==y[test] for m in models]
    expected=[str(i) for i in test]
    # Fixed model predictions: reweight only by replacing roster positions.
    a_only=[int(i) for i in np.flatnonzero(a&~b)]
    b_only=[int(i) for i in np.flatnonzero(b&~a)]
    rows=[]
    for k in (0,1,2):
        # Two distinct previously present B-only rows are duplicated once.
        selected=np.arange(len(test))
        for remove, repeat in zip(a_only[:k], b_only[:k]):
            selected[remove]=repeat
        roster=[expected[i] for i in selected]
        report=audit(expected,roster)
        rows.append({"replacements":k,"row_count":len(roster),"knn_correct":int(sum(a[selected])),
                     "logistic_correct":int(sum(b[selected])),"roster":report})
    return {"sklearn":sklearn.__version__,"numpy":np.__version__,
            "approved_roster_sha256":hashlib.sha256(json.dumps(expected,separators=(",",":")).encode()).hexdigest(),
            "a_only":len(a_only),"b_only":len(b_only),"cases":rows}


if __name__=="__main__":
    print(json.dumps(replay(),sort_keys=True,indent=2))
