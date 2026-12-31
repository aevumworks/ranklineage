"""Review strict score-threshold sweeps against an approved immutable source."""
import argparse
from fractions import Fraction
import hashlib
import json
import re
from pathlib import Path
from nullable_topk_receipt import _read


def hex_probability(token):
    if type(token) is not str or len(token)>32:
        raise ValueError("canonical binary64 score required")
    f=float.fromhex(token)
    if not 0<=f<=1 or f.hex()!=token:
        raise ValueError("bounded finite probability")
    return Fraction.from_float(f)


def identifier(value):
    if type(value) is not str or not 1<=len(value)<=256:
        raise ValueError("literal identity required")
    return value


def digest(value):
    if type(value) is not str or not re.fullmatch(r"[0-9a-f]{64}",value):
        raise ValueError("source digest")
    return value


def plan_data(plan):
    if type(plan) is not dict or set(plan)!={"source_sha256","labels","rows","thresholds_hex"}:
        raise ValueError("explicit sweep contract")
    source=digest(plan["source_sha256"]); labels=plan["labels"];rows=plan["rows"];thresholds=plan["thresholds_hex"]
    if (type(labels) is not list or not 1<=len(labels)<=64 or type(rows) is not list or not 1<=len(rows)<=10000
            or type(thresholds) is not list or not 1<=len(thresholds)<=64
            or len(labels)*len(rows)*len(thresholds)>500000):
        raise ValueError("bounded threshold roster")
    labels=[identifier(x) for x in labels]
    if len(set(labels))!=len(labels):
        raise ValueError("unique labels")
    t={x:hex_probability(x) for x in thresholds}
    if len(t)!=len(thresholds) or len(set(t.values()))!=len(t) or any(v<=0 for v in t.values()):
        raise ValueError("distinct positive thresholds")
    truth={};scores={}
    for row in rows:
        if type(row) is not dict or set(row)!={"id","truth","scores_hex"}:
            raise ValueError("row shape")
        ident=identifier(row["id"])
        if ident in scores or type(row["truth"]) is not list or len(row["truth"])!=len(labels) or any(type(x) is not bool for x in row["truth"]):
            raise ValueError("unique row IDs and exact boolean truth")
        if type(row["scores_hex"]) is not list or len(row["scores_hex"])!=len(labels):
            raise ValueError("score shape")
        truth[ident]=tuple(row["truth"]);scores[ident]=tuple(hex_probability(x) for x in row["scores_hex"])
    return source,labels,truth,scores,t


def micro_f1(pred,truth):
    tp=fp=fn=0
    for ident,values in truth.items():
        for got,want in zip(pred[ident],values):
            tp+=got and want;fp+=got and not want;fn+=not got and want
    return Fraction(2*tp,2*tp+fp+fn) if 2*tp+fp+fn else Fraction(0)


def review(plan,observed):
    source,labels,truth,scores,thresholds=plan_data(plan)
    if type(observed) is not list or len(observed)>64:
        raise ValueError("observed threshold roster")
    expected={t:{i:tuple(v>threshold for v in row) for i,row in scores.items()} for t,threshold in thresholds.items()}
    expected_f1={t:micro_f1(p,truth) for t,p in expected.items()}
    actual_f1={};wrong_rows={};missing_rows={};extra_rows={};changed_source=[];seen=set();unexpected=[]
    for stage in observed:
        if type(stage) is not dict or set(stage)!={"threshold_hex","source_before_sha256","source_after_sha256","rows"}:
            raise ValueError("observation shape")
        t=stage["threshold_hex"];hex_probability(t)
        before,after=digest(stage["source_before_sha256"]),digest(stage["source_after_sha256"])
        if t in seen:
            raise ValueError("duplicate threshold")
        seen.add(t)
        if before!=source or after!=source:
            changed_source.append(t)
        rows=stage["rows"]
        if type(rows) is not list or len(rows)>10000:
            raise ValueError("observed rows")
        got={}
        for row in rows:
            if type(row) is not dict or set(row)!={"id","prediction"}:
                raise ValueError("observed row")
            ident=identifier(row["id"]);value=row["prediction"]
            if ident in got or type(value) is not list or len(value)!=len(labels) or any(type(x) is not bool for x in value):
                raise ValueError("unique rows and exact booleans")
            got[ident]=tuple(value)
        if t not in expected:
            unexpected.append(t);continue
        missing_rows[t]=sorted(truth.keys()-got.keys());extra_rows[t]=sorted(got.keys()-truth.keys())
        wrong_rows[t]=sorted(i for i in truth.keys()&got.keys() if got[i]!=expected[t][i])
        if not missing_rows[t] and not extra_rows[t]:
            actual_f1[t]=micro_f1(got,truth)
    missing=sorted(thresholds.keys()-seen)
    best=lambda m: sorted(t for t,s in m.items() if s==max(m.values())) if m else []
    complete=not missing and not unexpected and len(actual_f1)==len(thresholds)
    expected_best=best(expected_f1);actual_best=best(actual_f1) if complete else None
    return {"matched":not(missing or unexpected or changed_source or any(wrong_rows.values()) or any(missing_rows.values()) or any(extra_rows.values())),
            "missing_thresholds":missing,"unexpected_thresholds":sorted(unexpected),
            "source_changed_thresholds":sorted(changed_source),"wrong_prediction_rows":wrong_rows,
            "missing_prediction_rows":missing_rows,"extra_prediction_rows":extra_rows,
            "expected_f1":{t:str(v) for t,v in expected_f1.items()},"observed_f1":{t:str(v) for t,v in actual_f1.items()},
            "expected_best":expected_best,"observed_best":actual_best}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    try:
        raw,plan=_read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:
            raise ValueError("approved plan pin")
        _,observed=_read(a.observed);r=review(plan,observed)
    except (ValueError,TypeError,OSError,RecursionError,OverflowError):
        p.exit(2,"threshold sweep evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
