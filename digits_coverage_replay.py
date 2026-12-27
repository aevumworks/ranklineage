"""Actual Digits fixed multiclass KNN predictions under explicit abstention policies."""
from fractions import Fraction
import hashlib
import json
from coverage_receipt import compare


def replay():
    import numpy as np
    import sklearn
    from sklearn.datasets import load_digits
    from sklearn.model_selection import train_test_split
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.metrics import accuracy_score
    x,y=load_digits(return_X_y=True); cases=[]
    for seed in (11,22,33,44,55):
        tr,te=train_test_split(np.arange(len(y)),test_size=.3,random_state=seed,stratify=y)
        rows=[{"id":str(int(i))} for i in te]; data={}
        for key,k in (("a",3),("b",9)):
            model=KNeighborsClassifier(n_neighbors=k,n_jobs=1).fit(x[tr],y[tr])
            prob=model.predict_proba(x[te]); pred=model.classes_[prob.argmax(axis=1)]
            assert np.array_equal(pred,model.predict(x[te]))
            confidence=prob.max(axis=1); votes=np.rint(confidence*k).astype(int)
            assert np.array_equal(votes/k,confidence)
            for row,v,c in zip(rows,votes,pred==y[te]):
                row[key+"_confidence"]=str(Fraction(int(v),k));row[key+"_correct"]=bool(c)
            data[key]=(pred,votes,k)
        result=compare(rows,"9/10","9/10")
        for key,(pred,votes,k) in data.items():
            for policy in ("all_rows","fixed_confidence_threshold","at_minimum_coverage"):
                r=result[policy][key]
                t=Fraction(r["threshold"]);mask=votes*t.denominator>=t.numerator*k
                assert int(mask.sum())==r["accepted"]
                assert abs(accuracy_score(y[te][mask],pred[mask])-float(Fraction(r["conditional_accuracy"])))<1e-12
        cases.append({"seed":seed,"test_ids_sha256":hashlib.sha256(json.dumps(te.tolist()).encode()).hexdigest(),
                      "report":result})
    return {"sklearn":sklearn.__version__,"numpy":np.__version__,"cases":cases,
            "fixed_threshold_conditional_reversals":sum(c["report"]["all_rows"]["higher_conditional_accuracy"]=="a"
               and c["report"]["fixed_confidence_threshold"]["higher_conditional_accuracy"]=="b" for c in cases)}


if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
