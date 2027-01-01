"""Fixed public-domain retrospective forecasting experiment; no tuning."""
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
import sklearn
from sklearn.dummy import DummyRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import TimeSeriesSplit
from sklearn.neighbors import KNeighborsRegressor
from threadpoolctl import threadpool_limits

from temporal_split_receipt import assess

ROOT=Path(__file__).resolve().parent/"temporal-sunspots"
PLAN_PIN="0954e1dcf3a3dcc312aabd2002075c6a1777e81b266c245d232799bf1cc9c20b"


def encoded(data):return json.dumps(data,sort_keys=True,separators=(",",":")).encode()


def digest(raw):return hashlib.sha256(raw).hexdigest()


def model(spec):
    if spec=={"name":"dummy_mean"}:return DummyRegressor(strategy="mean")
    if spec["name"]=="ridge":return Ridge(alpha=spec["alpha"],solver=spec["solver"])
    if spec["name"]=="knn":return KNeighborsRegressor(n_neighbors=spec["n_neighbors"],weights=spec["weights"],algorithm=spec["algorithm"],n_jobs=1)
    raise ValueError("unapproved model")


def replay():
    p=(ROOT/"plan.json").read_bytes()
    assert digest(p)==PLAN_PIN
    plan=json.loads(p)
    data=(ROOT/"sunspots.csv").read_bytes()
    assert digest(data)==plan["dataset_sha256"]
    values={int(row["YEAR"]):float(row["SUNACTIVITY"]) for row in csv.DictReader(data.decode().splitlines())}
    assert list(values)==list(range(1700,2009))
    years=np.arange(plan["origin_year_start"],plan["origin_year_end"]+1)
    x=np.array([[values[int(t)-lag] for lag in range(plan["lag_count"])] for t in years],dtype=np.float64)
    splitter=TimeSeriesSplit(n_splits=plan["n_splits"],test_size=plan["test_size"],gap=plan["native_row_gap"])
    folds=list(splitter.split(x))
    output=[];audit=[]
    with threadpool_limits(limits=1):
        for h in plan["horizons"]:
            y=np.array([values[int(t)+h] for t in years],dtype=np.float64)
            approval=encoded({"schema":"temporal-split-v1","minimum_gap_ticks":plan["minimum_gap_ticks"],"rows":[
                {"id":str(t),"prediction_tick":int(t),"label_available_tick":int(t)+h} for t in years]})
            for index,(train,test) in enumerate(folds):
                first=int(years[test[0]])
                safe=np.array([i for i in train if int(years[i])+h<first],dtype=np.int64)
                assert len(train)-len(safe)==h
                test_ids=[str(years[i]) for i in test]
                statuses=[]
                for mode,idx in (("native_row_gap",train),("availability_filtered",safe)):
                    membership=encoded({"schema":"temporal-folds-v1","folds":[{"id":str(index),"train":[str(years[i]) for i in idx],"test":test_ids}]})
                    receipt=assess(approval,membership,digest(approval))
                    assert receipt["matches"]==(mode=="availability_filtered")
                    assert receipt["folds"][0]["late_label_rows"]==(h if mode=="native_row_gap" else 0)
                    statuses.append({"mode":mode,"train_rows":len(idx),"status":receipt["status"],"late_label_rows":receipt["folds"][0]["late_label_rows"]})
                audit.append({"horizon":h,"fold":index,"first_test_year":first,"test_roster_sha256":digest(encoded(test_ids)),"test_rows":len(test),"audit":statuses})
                for spec in plan["models"]:
                    scores=[];predictions=[]
                    for idx in (train,safe):
                        est=model(spec);est.fit(x[idx],y[idx]);pred=est.predict(x[test])
                        assert len(pred)==len(test)
                        scores.append(float(mean_absolute_error(y[test],pred)))
                        predictions.append([round(float(v),8) for v in pred])
                    output.append({"horizon":h,"fold":index,"model":spec["name"],"native_mae":round(scores[0],6),
                        "filtered_mae":round(scores[1],6),"filtered_minus_native":round(scores[1]-scores[0],6),
                        "native_predictions":predictions[0],"filtered_predictions":predictions[1]})
    assert len(output)==60 and len(audit)==20
    return {"plan_sha256":PLAN_PIN,"dataset_sha256":plan["dataset_sha256"],"sklearn":sklearn.__version__,"numpy":np.__version__,
            "fit_count":120,"paired_results":output,"fold_audits":audit,
            "scope":"retrospective public annual observations and hypothetical availability proxy; no historical publication vintages or model selection"}


if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,separators=(",",":")))
