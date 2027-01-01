"""Independent standard-library verifier of every recorded prediction/MAE."""
import csv
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent/"temporal-sunspots"
PLAN_PIN="0954e1dcf3a3dcc312aabd2002075c6a1777e81b266c245d232799bf1cc9c20b"
DATA_PIN="f67889b1d9002cd5227f0e0ef54e35b419cdd85a31279adef6f73fb41e5c0a9b"
TOL=Decimal("0.000002")


def sha(raw):return hashlib.sha256(raw).hexdigest()
def require(ok,message):
    if not ok:raise ValueError(message)


def verify(path):
    p=(ROOT/"plan.json").read_bytes();require(sha(p)==PLAN_PIN,"plan pin")
    plan=json.loads(p);data=(ROOT/"sunspots.csv").read_bytes()
    require(sha(data)==plan["dataset_sha256"]==DATA_PIN,"dataset pin")
    values={int(row["YEAR"]):Decimal(row["SUNACTIVITY"]) for row in csv.DictReader(data.decode().splitlines())}
    result=json.loads(Path(path).read_text(),parse_float=Decimal)
    require(result["plan_sha256"]==PLAN_PIN and result["dataset_sha256"]==sha(data),"result identity")
    years=list(range(plan["origin_year_start"],plan["origin_year_end"]+1))
    first=len(years)-plan["test_size"]*plan["n_splits"]
    expected={(h,f,m["name"]) for h in plan["horizons"] for f in range(plan["n_splits"]) for m in plan["models"]}
    expected_audits={(h,f) for h in plan["horizons"] for f in range(plan["n_splits"])}
    seen=set();audits=set();deltas=[]
    for row in result["fold_audits"]:
        h,f=row["horizon"],row["fold"];k=(h,f);require(k in expected_audits and k not in audits,"fold audit roster");audits.add(k)
        start=first+f*plan["test_size"];test=years[start:start+plan["test_size"]]
        encoded=json.dumps([str(t) for t in test],sort_keys=True,separators=(",",":")).encode()
        require(row["first_test_year"]==test[0] and row["test_roster_sha256"]==sha(encoded) and row["test_rows"]==len(test),"test roster")
        want=[{"mode":"native_row_gap","train_rows":start,"status":"mismatch","late_label_rows":h},
              {"mode":"availability_filtered","train_rows":start-h,"status":"match","late_label_rows":0}]
        require(row["audit"]==want,"availability audit")
    for row in result["paired_results"]:
        k=(row["horizon"],row["fold"],row["model"]);require(k in expected and k not in seen,"paired result roster");seen.add(k)
        h,f,_=k;start=first+f*plan["test_size"];truth=[values[t+h] for t in years[start:start+plan["test_size"]]]
        recalculated=[]
        for label in ("native","filtered"):
            pred=row[label+"_predictions"]
            require(type(pred) is list and len(pred)==len(truth),"prediction roster")
            require(all(type(x) in (int,Decimal) and Decimal(x).is_finite() for x in pred),"finite scalar predictions")
            score=sum(abs(Decimal(x)-t) for x,t in zip(pred,truth))/len(truth)
            reported=Decimal(row[label+"_mae"]);require(reported.is_finite() and abs(score-reported)<=TOL,"MAE differs")
            recalculated.append(score)
        delta=Decimal(row["filtered_minus_native"]);require(delta.is_finite() and abs((recalculated[1]-recalculated[0])-delta)<=TOL,"delta differs")
        deltas.append(delta)
    require(seen==expected and audits==expected_audits and result["fit_count"]==2*len(expected),"incomplete roster")
    return {"matched":True,"checked_predictions":2*len(expected)*plan["test_size"],"checked_scores":2*len(expected),
            "checked_paired_deltas":len(expected),"filtered_mae_larger":sum(x>0 for x in deltas),
            "filtered_mae_smaller":sum(x<0 for x in deltas),"equal":sum(x==0 for x in deltas),"tolerance":str(TOL)}


if __name__=="__main__":
    try:r=verify(sys.argv[1])
    except (OSError,ValueError,TypeError,KeyError,ArithmeticError,IndexError):
        print(json.dumps({"matched":False}));raise SystemExit(1)
    print(json.dumps(r,sort_keys=True))
