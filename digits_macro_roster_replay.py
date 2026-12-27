"""Actual held-out digits predictions: 45 truth-selected two-class cohorts."""
from fractions import Fraction
from itertools import combinations
import hashlib
import json
from macro_roster_receipt import compare


def replay():
    import numpy as np
    import sklearn
    from sklearn.datasets import load_digits
    from sklearn.model_selection import train_test_split
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.linear_model import LogisticRegression
    from sklearn.neighbors import KNeighborsClassifier,NearestCentroid
    from sklearn.naive_bayes import GaussianNB
    from sklearn.svm import LinearSVC
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.dummy import DummyClassifier
    from sklearn.metrics import f1_score
    X,y=load_digits(return_X_y=True)
    train,test=train_test_split(np.arange(len(y)),test_size=.3,random_state=42,stratify=y)
    models={"dummy":DummyClassifier(strategy="most_frequent"),"knn3":KNeighborsClassifier(n_neighbors=3),
            "logistic":make_pipeline(StandardScaler(),LogisticRegression(max_iter=1000,random_state=42)),
            "centroid":NearestCentroid(),"gaussian_nb":GaussianNB(),
            "linear_svc":make_pipeline(StandardScaler(),LinearSVC(max_iter=5000,random_state=42)),
            "forest":RandomForestClassifier(n_estimators=100,random_state=42,n_jobs=1)}
    predictions={k:m.fit(X[train],y[train]).predict(X[test]) for k,m in models.items()}
    rows=[{"id":str(int(i)),"truth":str(int(y[i])),
           "predictions":{name:str(int(p[j])) for name,p in predictions.items()}}
          for j,i in enumerate(test)]
    reports=[];checks=0
    for pair in combinations(range(10),2):
        report=compare(rows,list(map(str,pair)))
        mask=np.isin(y[test],pair)
        for name,p in predictions.items():
            selected=report["models"][name]
            for labels,key in ((list(pair),"fixed_macro_f1"),(None,"observed_macro_f1")):
                native=f1_score(y[test][mask],p[mask],average="macro",labels=labels,zero_division=0)
                assert abs(float(Fraction(selected[key]))-native)<1e-12
                checks+=1
        reports.append(report)
    def digest(seq):
        return hashlib.sha256(json.dumps(seq,separators=(",",":")).encode()).hexdigest()
    return {"sklearn":sklearn.__version__,"numpy":np.__version__,
            "test_index_sha256":digest(test.tolist()),
            "prediction_sha256":{k:digest(v.tolist()) for k,v in predictions.items()},
            "cohorts":len(reports),"native_score_checks":checks,
            "eligible_pairs":sum(r["eligible_pairs"] for r in reports),
            "strict_reversals":sum(len(r["reversals"]) for r in reports),
            "changed_winners":[r for r in reports if r["winner_differs"]],
            "cohort_reversals":[{"labels":r["selected_labels"],"pairs":r["reversals"]}
                               for r in reports if r["reversals"]]}


if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
