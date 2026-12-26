"""Reproduce the fixed digits classifiers; compare hypothetical group vs row resampling."""
import hashlib
import json
from paired_accuracy import assess as rows_assess
from group_resample import assess as groups_assess


def replay():
    import numpy as np
    import sklearn
    from sklearn.datasets import load_digits
    from sklearn.model_selection import train_test_split
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.linear_model import LogisticRegression
    X,y=load_digits(return_X_y=True)
    train,test=train_test_split(np.arange(len(y)),test_size=.3,random_state=42,stratify=y)
    models=[KNeighborsClassifier(n_neighbors=3),make_pipeline(StandardScaler(),LogisticRegression(max_iter=1000,random_state=42))]
    predictions=[m.fit(X[train],y[train]).predict(X[test]) for m in models]
    a,b=(p==y[test] for p in predictions)
    joint=[int(sum(a&b)),int(sum(a&~b)),int(sum(~a&b)),int(sum(~a&~b))]
    groups=[]
    for label in sorted(set(y[test])):
        mask=y[test]==label
        groups.append({"id":str(label),"rows":int(sum(mask)),
                       "a_only":int(sum(mask&a&~b)),"b_only":int(sum(mask&~a&b))})
    def digest(x):
        return hashlib.sha256(json.dumps(x.tolist(),separators=(",",":")).encode()).hexdigest()
    return {"sklearn":sklearn.__version__,"numpy":np.__version__,"test_index_sha256":digest(test),
            "prediction_sha256":[digest(p) for p in predictions],"joint_counts":joint,
            "groups":groups,"row_draws":rows_assess(*joint)["empirical_percent"],
            "whole_label_group_draws":groups_assess(groups)}


if __name__=="__main__":
    print(json.dumps(replay(),sort_keys=True,indent=2))
