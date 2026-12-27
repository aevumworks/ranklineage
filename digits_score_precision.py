"""Real held-out Digits predictions; change only score representation."""
from fractions import Fraction
from importlib.metadata import version
import json
import math

from score_order_receipt import compare,score


def replay():
    import numpy as np
    from sklearn.datasets import load_digits
    from sklearn.model_selection import train_test_split
    from sklearn.linear_model import LogisticRegression
    from sklearn.naive_bayes import GaussianNB
    from sklearn.preprocessing import StandardScaler
    from sklearn.pipeline import make_pipeline
    from sklearn.metrics import roc_auc_score
    from threadpoolctl import threadpool_limits
    features,labels=load_digits(return_X_y=True)
    train,test,ytrain,truth=train_test_split(features,labels,test_size=.3,random_state=42,stratify=labels)
    results={}
    with threadpool_limits(limits=1):
        for name,model in (("logistic",make_pipeline(StandardScaler(),LogisticRegression(max_iter=1000))),
                           ("gaussian_nb",GaussianNB())):
            model.fit(train,ytrain)
            matrix=model.predict_proba(test)
            assert list(model.classes_)==list(range(10))
            projections={"float32":matrix.astype(np.float32).astype(np.float64),
                         "float16":matrix.astype(np.float16).astype(np.float64),
                         "rounded_3":np.round(matrix,3)}
            for projection,projected in projections.items():
                cases=[]
                for col in range(10):
                    y=truth==col
                    a,b=matrix[:,col],projected[:,col]
                    orig={str(i):(int(y[i]),score(str(float(x)))) for i,x in enumerate(a)}
                    cand={str(i):(int(y[i]),score(str(float(x)))) for i,x in enumerate(b)}
                    r=compare(orig,cand)
                    # An independent production metric must match exact pair counting.
                    for field,values in (("reference_auc",a),("candidate_auc",b)):
                        assert math.isclose(float(Fraction(r[field])),roc_auc_score(y,values),abs_tol=1e-12)
                    assert r["strict_reversals"]==r["broken_ties"]==0
                    cases.append({"class":col,**r})
                results[name+"_"+projection]={
                    "changed_auc_classes":sum(x["auc_delta"]!="0" for x in cases),
                    "changed_pair_classes":sum(x["changed_pairs"]>0 for x in cases),
                    "new_ties":sum(x["new_ties"] for x in cases),"cases":cases}
    return {"sklearn":version("scikit-learn"),"numpy":version("numpy"),"test_rows":len(truth),"groups":results}


if __name__=="__main__":print(json.dumps(replay(),indent=2,sort_keys=True))
