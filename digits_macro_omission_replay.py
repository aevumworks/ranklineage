"""Paired exact deletion sensitivity for the previously observed 4/8 cohort."""
from collections import Counter
from fractions import Fraction
from itertools import combinations_with_replacement
import hashlib,json
from macro_roster_omission import assess,scores


def replay():
    import numpy as np
    import sklearn
    from sklearn.datasets import load_digits
    from sklearn.model_selection import train_test_split
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.linear_model import LogisticRegression
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.metrics import f1_score
    X,y=load_digits(return_X_y=True)
    tr,te=train_test_split(np.arange(len(y)),test_size=.3,stratify=y,random_state=42)
    p=KNeighborsClassifier(n_neighbors=3).fit(X[tr],y[tr]).predict(X[te])
    q=make_pipeline(StandardScaler(),LogisticRegression(max_iter=1000,random_state=42)).fit(X[tr],y[tr]).predict(X[te])
    rows=[{"id":str(int(i)),"truth":str(int(y[i])),
           "predictions":{"knn3":str(int(a)),"logistic":str(int(b))}}
          for i,a,b in zip(te,p,q)]
    labels=["4","8"]
    result=assess(rows,labels,"knn3","logistic")
    groups=Counter((r["truth"],r["predictions"]["knn3"],r["predictions"]["logistic"])
                   for r in rows if r["truth"] in labels)
    # Enumerate one representative per joint deleted outcome pattern;
    # native sklearn computes both policies on explicitly expanded rows.
    checks=0
    for k in (0,1,2):
        for omitted in combinations_with_replacement(sorted(groups),k):
            request=Counter(omitted)
            if any(v>groups[g] for g,v in request.items()):continue
            retained=groups-request
            pattern=[g for g,count in retained.items() for _ in range(count)]
            truth=[x[0] for x in pattern]
            exact=scores(retained,labels)
            for j in range(2):
                pred=[x[j+1] for x in pattern]
                for policy,roster in enumerate((labels,None)):
                    native=f1_score(truth,pred,average="macro",labels=roster,zero_division=0)
                    assert abs(native-float(exact[policy][j]))<1e-12
                    checks+=1
    def digest(value):
        return hashlib.sha256(json.dumps(value,separators=(",",":")).encode()).hexdigest()
    return {"sklearn":sklearn.__version__,"numpy":np.__version__,
            "test_index_sha256":digest(te.tolist()),
            "prediction_sha256":{"knn3":digest(p.tolist()),"logistic":digest(q.tolist())},
            "native_score_checks":checks,
            "joint_groups":[{"truth":a,"knn3":b,"logistic":c,"rows":n}
                            for (a,b,c),n in sorted(groups.items())],**result}

if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
