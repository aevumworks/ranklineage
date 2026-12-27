"""Native sklearn fit-stage row inventory and held-out preprocessing sensitivity."""
import argparse
import hashlib
import json
from pathlib import Path

from fit_roster_receipt import review


def replay(export=None):
    import numpy as np
    import pandas as pd
    import sklearn
    from sklearn.datasets import load_digits,load_wine
    from sklearn.model_selection import train_test_split
    from sklearn.preprocessing import StandardScaler
    from sklearn.neighbors import KNeighborsClassifier

    class TracedScaler(StandardScaler):
        def fit(self,X,y=None,sample_weight=None):
            self.fit_ids_=[str(x) for x in X.index]
            return super().fit(X,y,sample_weight)

    class TracedKNN(KNeighborsClassifier):
        def fit(self,X,y):
            self.fit_ids_=[str(x) for x in X.index]
            return super().fit(X,y)

    if export is not None:export.mkdir(exist_ok=False)
    cases=[]
    for dataset,loader in [("digits",load_digits),("wine",load_wine)]:
        x,y=loader(return_X_y=True)
        frame=pd.DataFrame(x,index=[f"row-{i}" for i in range(len(y))])
        for seed in (11,22,33,44,55):
            tr,te=train_test_split(np.arange(len(y)),test_size=.3,random_state=seed,stratify=y)
            train,test=frame.iloc[tr],frame.iloc[te]
            approved={"train_ids":train.index.tolist(),"test_ids":test.index.tolist(),
                      "stages":["standardize","knn_1","knn_9"]}
            variants={}
            for label,fit in [("train_only",train),("global_feature_fit",frame)]:
                scaler=TracedScaler().set_output(transform="pandas").fit(fit)
                assert int(scaler.n_samples_seen_)==len(fit)
                tx,ex=scaler.transform(train),scaler.transform(test)
                assert tx.index.equals(train.index) and ex.index.equals(test.index)
                stages=[{"stage":"standardize","fit_ids":scaler.fit_ids_}]
                correct={}
                pred_digests={}
                for k in (1,9):
                    model=TracedKNN(n_neighbors=k,n_jobs=1).fit(tx,y[tr])
                    pred=model.predict(ex)
                    stages.append({"stage":f"knn_{k}","fit_ids":model.fit_ids_})
                    correct[str(k)]=int((pred==y[te]).sum())
                    pred_digests[str(k)]=hashlib.sha256(np.asarray(pred,dtype="<i8").tobytes()).hexdigest()
                observed={"stages":stages}
                receipt=review(approved,observed)
                assert receipt["matched"]==(label=="train_only")
                assert receipt["stages"][-1]["stage"]=="standardize"
                assert receipt["stages"][-1]["heldout_fit_rows"]==(0 if label=="train_only" else len(test))
                variants[label]={"correct":correct,"prediction_sha256":pred_digests,
                                 "fit_receipt":receipt,"winner":"1" if correct["1"]>correct["9"] else "9" if correct["1"]<correct["9"] else "tie"}
                if export is not None and dataset=="digits" and seed==11:
                    if label=="train_only":(export/"approved.json").write_text(json.dumps(approved),encoding="utf8")
                    (export/(label+".json")).write_text(json.dumps(observed),encoding="utf8")
            cases.append({"dataset":dataset,"seed":seed,"test_rows":len(test),
                          "test_ids_sha256":hashlib.sha256(json.dumps(approved["test_ids"]).encode()).hexdigest(),
                          "variants":variants})
    return {"sklearn":sklearn.__version__,"numpy":np.__version__,"pandas":pd.__version__,"cases":cases}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--export",type=Path,help="new directory for a captured trace of public Digits row IDs")
    a=p.parse_args()
    if a.export and a.export.exists():p.error("choose a new export directory")
    print(json.dumps(replay(a.export),indent=2,sort_keys=True))
