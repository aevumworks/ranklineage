"""Exact forecast percentage-error policy on one independently pinned row roster."""
import argparse,json,re
from fractions import Fraction
from pathlib import Path
from jaccard_roster_receipt import load,names

METRICS=("mape_nonzero","mape_floor","wape_all")

def number(x):
    if not isinstance(x,str) or not re.fullmatch(r"-?[0-9]{1,12}(?:\.[0-9]{1,8})?",x):
        raise ValueError("bounded literal decimal required")
    return Fraction(x)

def rows(values):
    if not isinstance(values,list) or not 1<=len(values)<=512:raise ValueError("bounded forecast row roster")
    out={}
    for row in values:
        if not isinstance(row,dict) or set(row)!={"id","value"}:raise ValueError("explicit ID and decimal value")
        k=row["id"];names([k],1)
        if k in out:raise ValueError("duplicate forecast ID")
        out[k]=number(row["value"])
    return out

def evaluate(plan,observations):
    if not isinstance(plan,dict) or set(plan)!={"truth","models","metric","floor"}:
        raise ValueError("explicit truth and metric policy required")
    truth=rows(plan["truth"]);expected=names(plan["models"],32)
    metric=plan["metric"];floor=number(plan["floor"])
    if metric not in METRICS or floor<=0:raise ValueError("supported metric and positive floor required")
    if not isinstance(observations,list) or len(observations)>32:raise ValueError("bounded model roster")
    models={}
    for v in observations:
        if not isinstance(v,dict) or set(v)!={"model","rows"}:raise ValueError("explicit model observations")
        k=v["model"];names([k],1)
        if k in models:raise ValueError("duplicate model")
        models[k]=rows(v["rows"])
    if set(models)!=expected:raise ValueError("model roster mismatch")
    n=len(truth);nonzero=sum(v!=0 for v in truth.values());volume=sum(abs(v) for v in truth.values())
    scores={}
    for m in sorted(models):
        pred=models[m]
        if pred.keys()!=truth.keys():raise ValueError("forecast row roster mismatch")
        error=sum(abs(pred[k]-y) for k,y in truth.items())
        nonzero_sum=sum((abs(pred[k]-y)/abs(y) for k,y in truth.items() if y),Fraction(0))
        floor_sum=sum((abs(pred[k]-y)/max(abs(y),floor) for k,y in truth.items()),Fraction(0))
        scores[m]={"mape_nonzero":nonzero_sum/nonzero if nonzero else None,
                   "mape_floor":floor_sum/n,"wape_all":error/volume if volume else None}
    winners={}
    for kind in METRICS:
        defined={m:v[kind] for m,v in scores.items() if v[kind] is not None}
        winners[kind]=sorted(m for m,v in defined.items() if v==min(defined.values())) if defined else []
    return {"selected_metric":metric,"selected_available":bool(winners[metric]),
            "rows":n,"nonzero_rows":nonzero,"zero_rows":n-nonzero,"floor":str(floor),
            "scores":{m:{k:str(v) if v is not None else None for k,v in vals.items()} for m,vals in scores.items()},
            "winners":winners,"scope":"exact_unweighted_literal_forecast_values"}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan",type=Path);p.add_argument("observations",type=Path);p.add_argument("--require-plan-sha256",required=True);a=p.parse_args()
    try:r=evaluate(load(a.plan,a.require_plan_sha256),load(a.observations))
    except (OSError,ValueError,TypeError,KeyError,ZeroDivisionError,RecursionError):p.exit(2,"percentage error evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return 0 if r["selected_available"] else 2
if __name__=="__main__":raise SystemExit(main())
