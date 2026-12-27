"""Actual fixed Digits predictions: all 10 omissions and all 10 KNN pairs."""
from fractions import Fraction
import hashlib
from itertools import combinations
import json
from label_scope_receipt import compare

def replay():
    import numpy as np
    import sklearn
    from sklearn.datasets import load_digits
    from sklearn.model_selection import train_test_split
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.metrics import confusion_matrix,accuracy_score
    x,y=load_digits(return_X_y=True)
    tr,te=train_test_split(np.arange(len(y)),test_size=.3,stratify=y,random_state=42)
    ks=(1,3,5,7,9)
    pred={k:KNeighborsClassifier(n_neighbors=k,n_jobs=1).fit(x[tr],y[tr]).predict(x[te]) for k in ks}
    changes=[];checks=0;omissions=0
    for omitted in range(10):
        labels=[n for n in range(10) if n!=omitted];truth=y[te];mask=truth!=omitted
        native={}
        for k in ks:
            p=pred[k];cm=confusion_matrix(truth,p,labels=labels)
            native[k]=(int(accuracy_score(truth[mask],p[mask],normalize=False)),int(mask.sum()),int(cm.trace()),int(cm.sum()))
            omissions+=int(mask.sum())-int(cm.sum())
        for a,b in combinations(ks,2):
            rows=[{"id":str(int(i)),"truth":str(int(t)),"a":str(int(p)),"b":str(int(q))}
                  for i,t,p,q in zip(te,truth,pred[a],pred[b])]
            report=compare(rows,list(map(str,labels)))
            for name,k in (("a",a),("b",b)):
                n=report[name]
                assert (n["truth_selected_correct"],n["truth_selected_rows"],n["matrix_trace"],n["matrix_rows"])==native[k]
            checks+=1
            if report["winner_differs"]:
                changes.append({"omitted":omitted,"a_k":a,"b_k":b,
                                "truth_winner":report["truth_selected_winner"],"matrix_winner":report["matrix_winner"],
                                "a":list(native[a]),"b":list(native[b])})
    synthetic=[{"id":str(i),"truth":"yes" if i%2 else "no",
                "a":("yes" if i%2 else "no") if i<8 else ("no" if i%2 else "yes"),
                "b":("yes" if i%2 else "no") if i<5 else "other"} for i in range(10)]
    s=compare(synthetic,["yes","no"])
    for key in ("a","b"):
        cm=confusion_matrix([r["truth"] for r in synthetic],[r[key] for r in synthetic],labels=["yes","no"])
        assert (int(cm.trace()),int(cm.sum()))==(s[key]["matrix_trace"],s[key]["matrix_rows"])
    return {"sklearn":sklearn.__version__,"numpy":np.__version__,"test_rows":len(te),
            "test_ids_sha256":hashlib.sha256(json.dumps(te.tolist()).encode()).hexdigest(),
            "pair_checks":checks,"excluded_truth_selected_prediction_instances":omissions,
            "changes":changes,"synthetic":s}

if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
