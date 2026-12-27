"""Actual fixed Digits binary KNN predictions, calibration vs test-selected F1 thresholds."""
from fractions import Fraction
import hashlib
import json
from threshold_selection_receipt import assess


def replay():
    import numpy as np
    import sklearn
    from sklearn.datasets import load_digits
    from sklearn.model_selection import train_test_split
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.metrics import f1_score
    x,y=load_digits(return_X_y=True);y=(y==8)
    cases=[]
    for seed in (11,22,33,44,55):
        train,hold=train_test_split(np.arange(len(y)),test_size=.4,random_state=seed,stratify=y)
        cal,test=train_test_split(hold,test_size=.5,random_state=seed,stratify=y[hold])
        models={}
        for k in (3,9):
            model=KNeighborsClassifier(n_neighbors=k,n_jobs=1).fit(x[train],y[train])
            assert model.classes_.tolist()==[False,True]
            def rows(indices):
                q=model.predict_proba(x[indices])[:,1]
                votes=np.rint(q*k).astype(int)
                assert np.array_equal(votes/k,q)
                return [{"id":str(int(i)),"truth":bool(y[i]),"score":str(Fraction(int(v),k))} for i,v in zip(indices,votes)]
            a,b=rows(cal),rows(test);r=assess(a,b,diagnostic=True)
            for key,t in (("heldout",r["calibration_selected_threshold"]),("test_optimized_diagnostic",r["test_optimized_diagnostic"]["threshold"])):
                actual=f1_score([v["truth"] for v in b],[Fraction(v["score"])>=Fraction(t) for v in b])
                assert abs(actual-float(Fraction(r[key]["f1"])))<1e-12
            models[str(k)]=r
        def winner(field):
            a=Fraction(models["3"][field]["f1"]);b=Fraction(models["9"][field]["f1"])
            return "3" if a>b else "9" if b>a else "tie"
        cases.append({"seed":seed,"calibration_ids_sha256":hashlib.sha256(json.dumps(cal.tolist()).encode()).hexdigest(),
                      "test_ids_sha256":hashlib.sha256(json.dumps(test.tolist()).encode()).hexdigest(),
                      "models":models,"heldout_winner":winner("heldout"),
                      "test_optimized_winner":winner("test_optimized_diagnostic")})
    return {"sklearn":sklearn.__version__,"numpy":np.__version__,"positive_digit":8,
            "cases":cases,"winner_changes":sum(c["heldout_winner"]!=c["test_optimized_winner"] for c in cases)}


if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
