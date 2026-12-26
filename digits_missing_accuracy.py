"""Native fixed digits replay with deterministic position-only missingness."""
import hashlib
import json
from pathlib import Path
from fractions import Fraction
from missing_accuracy import assess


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
    preds=[m.fit(X[train],y[train]).predict(X[test]) for m in models]
    def digest(x):return hashlib.sha256(json.dumps(x.tolist(),separators=(",",":")).encode()).hexdigest()
    pinned=json.loads(Path(__file__).with_name("digits-paired-observed.json").read_text())
    hashes=[digest(x) for x in preds]
    if digest(test)!=pinned["test_index_sha256"] or hashes!=pinned["prediction_sha256"]:
        raise RuntimeError("native prediction fingerprints differ from pinned earlier run")
    a,b=(p==y[test] for p in preds)
    rows=[{"id":str(int(t)),"a":bool(a[i]) if i%7 else None,"b":bool(b[i]) if i%11 else None}
          for i,t in enumerate(test)]
    result=assess(rows)
    full=Fraction(int(sum(a))-int(sum(b)),len(test))
    lo,hi=map(Fraction,result["full_roster_difference_a_minus_b"])
    if not lo<=full<=hi:raise AssertionError("known complete difference outside bounds")
    return {"sklearn":sklearn.__version__,"numpy":np.__version__,"test_index_sha256":digest(test),
            "prediction_sha256":hashes,"mask":"A missing at zero-based positions divisible by 7; B by 11",
            "full_correct":{"a":int(sum(a)),"b":int(sum(b))},
            "full_difference":str(full),"masked":result}


if __name__=="__main__":
    print(json.dumps(replay(),indent=2,sort_keys=True))
