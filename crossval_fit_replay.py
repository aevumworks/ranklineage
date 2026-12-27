"""Capture actual cloned sklearn pipeline fits and equal-count held-out substitutions."""
import argparse
import hashlib
import json
from pathlib import Path

from fit_roster_receipt import review_folds


def replay(export=None):
    import numpy as np
    import pandas as pd
    import sklearn
    from sklearn.datasets import load_digits
    from sklearn.model_selection import StratifiedKFold,cross_validate
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler

    class TracedScaler(StandardScaler):
        def fit(self,X,y=None,sample_weight=None):
            self.fit_ids_=[str(i) for i in X.index]
            return super().fit(X,y,sample_weight)

    class TracedKNN(KNeighborsClassifier):
        def fit(self,X,y):
            self.fit_ids_=[str(i) for i in X.index]
            return super().fit(X,y)

    x,y=load_digits(return_X_y=True)
    frame=pd.DataFrame(x,index=[f"row-{i}" for i in range(len(y))])
    cv=StratifiedKFold(n_splits=5,shuffle=True,random_state=11)
    splits=list(cv.split(frame,y))
    contract={"folds":[{"fold":str(i),"train_ids":frame.iloc[tr].index.tolist(),
                       "test_ids":frame.iloc[te].index.tolist(),"stages":["scale","classifier"]}
                      for i,(tr,te) in enumerate(splits)]}
    pipe=Pipeline([("scale",TracedScaler().set_output(transform="pandas")),
                   ("classifier",TracedKNN(n_neighbors=3,n_jobs=1))])
    actual=cross_validate(pipe,frame,y,cv=cv,n_jobs=1,return_estimator=True,
                          return_indices=True,error_score="raise",scoring="accuracy")
    traces={"actual_pipeline":{"folds":[]},"equal_count_contamination":{"folds":[]}}
    outcomes=[]

    def record(scaler,classifier,index):
        return {"fold":str(index),"stages":[{"stage":"scale","fit_ids":scaler.fit_ids_},
                                          {"stage":"classifier","fit_ids":classifier.fit_ids_}]}
    for i,(tr,te) in enumerate(splits):
        assert np.array_equal(tr,actual["indices"]["train"][i]) and np.array_equal(te,actual["indices"]["test"][i])
        model=actual["estimator"][i]
        scaler= model.named_steps["scale"]; classifier=model.named_steps["classifier"]
        correct_pred=model.predict(frame.iloc[te])
        assert int(scaler.n_samples_seen_)==len(tr)
        traces["actual_pipeline"]["folds"].append(record(scaler,classifier,i))
        # Keep the exact scaler fit count and classifier's approved rows.
        # Deliberately replace ten training feature rows with ten held-out
        # feature rows, without fitting any held-out labels.
        fit=np.concatenate([tr[10:],te[:10]])
        contaminated=TracedScaler().set_output(transform="pandas").fit(frame.iloc[fit])
        tx=contaminated.transform(frame.iloc[tr]);ex=contaminated.transform(frame.iloc[te])
        altered_classifier=TracedKNN(n_neighbors=3,n_jobs=1).fit(tx,y[tr])
        altered_pred=altered_classifier.predict(ex)
        assert int(contaminated.n_samples_seen_)==len(tr)
        traces["equal_count_contamination"]["folds"].append(record(contaminated,altered_classifier,i))
        count=lambda p:int((p==y[te]).sum())
        digest=lambda p:hashlib.sha256(np.asarray(p,dtype="<i8").tobytes()).hexdigest()
        outcomes.append({"fold":str(i),"train_count":len(tr),"test_count":len(te),
                         "actual_correct":count(correct_pred),"contaminated_correct":count(altered_pred),
                         "prediction_changes":int((correct_pred!=altered_pred).sum()),
                         "actual_prediction_sha256":digest(correct_pred),"contaminated_prediction_sha256":digest(altered_pred),
                         "returned_cv_accuracy_matches":bool(abs(actual["test_score"][i]-count(correct_pred)/len(te))<1e-12)})
    traces["swapped_fold_identity"]={"folds":[{"fold":str((int(f["fold"])+1)%5),"stages":f["stages"]}
                                             for f in traces["actual_pipeline"]["folds"]]}
    receipts={key:review_folds(contract,trace) for key,trace in traces.items()}
    assert receipts["actual_pipeline"]["matched"]
    assert not receipts["equal_count_contamination"]["matched"] and not receipts["swapped_fold_identity"]["matched"]
    for f in receipts["equal_count_contamination"]["folds"]:
        scale=next(s for s in f["stages"] if s["stage"]=="scale")
        assert scale["fit_rows"]==f["approved_train_rows"] and scale["heldout_fit_rows"]==10
        assert next(s for s in f["stages"] if s["stage"]=="classifier")["matched"]
    if export is not None:
        export.mkdir(exist_ok=False)
        (export/"approved.json").write_text(json.dumps(contract),encoding="utf8")
        for key,trace in traces.items():(export/(key+".json")).write_text(json.dumps(trace),encoding="utf8")
    return {"sklearn":sklearn.__version__,"numpy":np.__version__,"pandas":pd.__version__,
            "folds":outcomes,"receipts":receipts}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--export",type=Path)
    a=p.parse_args();print(json.dumps(replay(a.export),indent=2,sort_keys=True))
