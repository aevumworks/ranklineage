"""Held-out Digits: fixed predictions, explicitly different macro AUC modes."""
import hashlib,json,math
from fractions import Fraction
from importlib.metadata import version
from multiclass_auc_receipt import aggregate

def replay():
    import numpy as np
    from sklearn.datasets import load_digits
    from sklearn.model_selection import train_test_split
    from sklearn.linear_model import LogisticRegression
    from sklearn.naive_bayes import GaussianNB
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.tree import DecisionTreeClassifier
    from sklearn.metrics import roc_auc_score
    from threadpoolctl import threadpool_limits
    x,y=load_digits(return_X_y=True)
    x1,x2,y1,y2,idx1,idx2=train_test_split(x,y,np.arange(len(y)),test_size=.3,random_state=42,stratify=y)
    with threadpool_limits(limits=1):
        models={}
        for name,m in [("logistic",LogisticRegression(max_iter=1000)),("naive",GaussianNB()),("knn",KNeighborsClassifier(n_neighbors=5,n_jobs=1)),("tree",DecisionTreeClassifier(max_depth=8,random_state=42))]:
            m.fit(x1,y1)
            if list(m.classes_)!=list(range(10)):raise ValueError("class order")
            models[name]=m.predict_proba(x2)
    rows=[]
    for focus in [None,*range(10)]:
        groups=[np.flatnonzero(y2==c)[:40 if focus is None or focus==c else 5] for c in range(10)]
        idx=np.concatenate(groups);support=[len(g) for g in groups]
        roster=hashlib.sha256(",".join(str(int(i)) for i in idx2[idx]).encode()).hexdigest()
        for name,p in models.items():
            counts=[]
            for i in range(10):
                for j in range(10):
                    if i==j:continue
                    a,b=p[groups[i],i][:,None],p[groups[j],i][None,:]
                    counts.append((i,j,2*int(np.count_nonzero(a>b))+int(np.count_nonzero(a==b))))
            r=aggregate(support,counts)
            native={mode:float(roc_auc_score(y2[idx],p[idx],multi_class=mode,average="macro")) for mode in ("ovr","ovo")}
            if not all(math.isclose(float(Fraction(r[mode])),native[mode],rel_tol=0,abs_tol=1e-12) for mode in native):
                raise ValueError("independent pair aggregation differs")
            rows.append({"model":name,"focus":focus,"support":support,"roster_sha256":roster,**r})
    return {"sklearn":version("scikit-learn"),"numpy":version("numpy"),"cases":rows,
            "different":sum(not r["equal"] for r in rows)}
if __name__=="__main__":print(json.dumps(replay(),indent=2,sort_keys=True))
