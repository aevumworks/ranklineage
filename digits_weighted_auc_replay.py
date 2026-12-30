"""Independent direct pair oracle and actual sklearn native weighted AUC."""
import hashlib,itertools,json,math
from fractions import Fraction
from importlib.metadata import version
from weighted_auc_receipt import weighted_auc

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
    # Same full held-out rows and same four models for all prespecified weights.
    predictions={}
    with threadpool_limits(limits=1):
        for name,m in [("logistic",LogisticRegression(max_iter=1000)),("naive",GaussianNB()),("knn",KNeighborsClassifier(n_neighbors=5,n_jobs=1)),("tree",DecisionTreeClassifier(max_depth=8,random_state=42))]:
            m.fit(x1,y1)
            assert list(m.classes_)==list(range(10))
            predictions[name]=m.predict_proba(x2)
    classes=[]
    for target in range(10):
        labels=[int(k==target) for k in y2]
        controls=[("uniform",None,1)]+[(f"digit_{c}_x8",c,8) for c in range(10) if c!=target]+[(f"digit_{c}_zero",c,0) for c in range(10) if c!=target]
        cases=[]
        positive=np.flatnonzero(y2==target);negative=np.flatnonzero(y2!=target)
        for name,focus,factor in controls:
            weights=[factor if int(k)==focus else 1 for k in y2]
            w=np.array(weights,dtype=np.int64)
            results={}
            for model,matrix in predictions.items():
                scores=[float(v) for v in matrix[:,target]]
                r=weighted_auc(labels,scores,weights)
                vals=np.array(scores)
                a=vals[positive,None];b=vals[negative][None,:]
                pair=w[positive,None]*w[negative][None,:]
                wins=int(pair[a>b].sum());ties=int(pair[a==b].sum())
                expected=Fraction(2*wins+ties,2*int(w[positive].sum())*int(w[negative].sum()))
                native=float(roc_auc_score(labels,scores,sample_weight=weights))
                replicated=float(roc_auc_score(np.repeat(labels,weights),np.repeat(scores,weights)))
                if (r["wins"],r["ties"],Fraction(r["auc"]))!=(wins,ties,expected) or not all(math.isclose(float(expected),v,rel_tol=0,abs_tol=1e-12) for v in (native,replicated)):
                    raise ValueError("weighted independence check failed")
                results[model]=r
            cases.append({"name":name,"models":results})
        def sign(a,b):return (a>b)-(a<b)
        baseline=cases[0]["models"]
        reversals=[]
        for case in cases[1:]:
            for a,b in itertools.combinations(predictions,2):
                old=sign(Fraction(baseline[a]["auc"]),Fraction(baseline[b]["auc"]))
                new=sign(Fraction(case["models"][a]["auc"]),Fraction(case["models"][b]["auc"]))
                if old*new==-1:reversals.append([case["name"],a,b])
        ranges={model:{"uniform":baseline[model]["auc"],
                       "min":str(min(Fraction(c["models"][model]["auc"]) for c in cases)),
                       "max":str(max(Fraction(c["models"][model]["auc"]) for c in cases))}
                for model in predictions}
        # The hash pins every exact weighted pair result; the script reruns them.
        case_sha=hashlib.sha256(json.dumps(cases,sort_keys=True,separators=(",",":")).encode()).hexdigest()
        classes.append({"target":target,"positive_rows":len(positive),"cases":len(cases),
                        "strict_reversals":reversals,"ranges":ranges,"case_sha256":case_sha})
    return {"sklearn":version("scikit-learn"),"numpy":version("numpy"),"rows":len(y2),
            "roster_sha256":hashlib.sha256(",".join(map(str,idx2)).encode()).hexdigest(),
            "comparisons":sum(c["cases"] for c in classes)*len(predictions),
            "strict_reversal_count":sum(len(c["strict_reversals"]) for c in classes),"classes":classes}
if __name__=="__main__":print(json.dumps(replay(),indent=2,sort_keys=True))
