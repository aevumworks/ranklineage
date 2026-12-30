"""Evaluate already-weighted unreduced losses using an independently approved target roster."""
import argparse
from collections import Counter
from fractions import Fraction
import hashlib
import json
from pathlib import Path

from empty_batch_loss_receipt import MAX_BATCHES, MAX_ELEMENTS, rational, shape_count, valid_id, unique_object, read


def review(plan,observations):
    if type(plan) is not dict or set(plan)!={"class_weights","ignore_index","batches"}:
        raise ValueError("explicit weighted target plan")
    raw_weights=plan["class_weights"]
    if type(raw_weights) is not list or not 1<=len(raw_weights)<=65536:
        raise ValueError("class weight roster")
    weights=[rational(v) for v in raw_weights]
    if any(v<0 for v in weights):
        raise ValueError("nonnegative weights required")
    ignore=plan["ignore_index"]
    if type(ignore) is not int or not -(1<<63)<=ignore<(1<<63):
        raise ValueError("ignore_index")
    batches=plan["batches"]
    if type(batches) is not list or not 1<=len(batches)<=MAX_BATCHES:
        raise ValueError("bounded batch roster")
    expected={}
    total=ignored=zero_weight=positive=0
    target_counts=Counter()
    for batch in batches:
        key=valid_id(batch)
        if set(batch)!={"id","shape","targets"} or key in expected:raise ValueError("duplicate or malformed batch")
        n=shape_count(batch["shape"])
        targets=batch["targets"]
        if type(targets) is not list or len(targets)!=n:raise ValueError("target extent")
        total+=n
        if total>MAX_ELEMENTS:raise ValueError("element budget")
        for t in targets:
            if type(t) is not int:raise ValueError("integer target required")
            if t==ignore:
                ignored+=1
            else:
                if not 0<=t<len(weights):raise ValueError("target outside class roster")
                target_counts[t]+=1
        expected[key]=(batch["shape"],targets)
    denominator=sum((weights[t]*count for t,count in target_counts.items()),Fraction(0))
    zero_weight=sum(count for t,count in target_counts.items() if weights[t]==0)
    positive=sum(target_counts.values())-zero_weight
    if type(observations) is not list or len(observations)>MAX_BATCHES:
        raise ValueError("observation roster")
    got={}
    for item in observations:
        key=valid_id(item)
        if key in got:raise ValueError("duplicate observation")
        if item.get("state")=="unavailable":
            if set(item)!={"id","state"}:raise ValueError("malformed unavailable")
        elif item.get("state")=="returned":
            if set(item)!={"id","state","shape","dtype","values"} or type(item["values"]) is not list or len(item["values"])>MAX_ELEMENTS:
                raise ValueError("returned observation")
            shape_count(item["shape"])
        else:raise ValueError("observation state")
        got[key]=item
    errors=[]
    numerator=Fraction(0)
    for key,(shape,targets) in expected.items():
        item=got.get(key)
        if item is None or item["state"]=="unavailable":
            errors.append({"id":key,"reason":"missing" if item is None else "unavailable"})
            continue
        if item["shape"]!=shape or item["dtype"]!="float32" or len(item["values"])!=len(targets):
            errors.append({"id":key,"reason":"shape_dtype_or_count"})
            continue
        # Validate every returned scalar, even after a zero-weight
        # mismatch, without materializing a Fraction per element. Group
        # repeated literal values in a small bounded cache; uncommon
        # values use the original exact rational addition.
        cache={}
        counts=Counter()
        subtotal=Fraction(0)
        invalid_zero=False
        for t,raw in zip(targets,item["values"]):
            if type(raw) is str and raw in cache:
                v=cache[raw]
                counts[raw]+=1
            else:
                v=rational(raw)
                if len(cache)<256:
                    cache[raw]=v
                    counts[raw]=1
                elif v:
                    subtotal+=v
            if v and (t==ignore or weights[t]==0):
                invalid_zero=True
        if invalid_zero:
            errors.append({"id":key,"reason":"nonzero_loss_at_zero_effective_weight"})
            continue
        # Values are already weighted. Multiplying a second time is incorrect.
        numerator+=subtotal+sum((v*counts[k] for k,v in cache.items()),Fraction(0))
    errors.extend({"id":key,"reason":"unexpected"} for key in got.keys()-expected.keys())
    errors.sort(key=lambda v:(v["id"],v["reason"]))
    ok=not errors
    return {"matched":ok,"expected_elements":total,"ignored_elements":ignored,
            "nonignored_zero_weight_elements":zero_weight,"positive_weight_elements":positive,
            "effective_weight":str(denominator),"loss_sum":str(numerator) if ok else None,
            "weighted_mean":str(numerator/denominator) if ok and denominator else None,
            "metric_state":"unavailable" if not ok else "defined" if denominator else "undefined_zero_weight",
            "difference_count":len(errors),"differences":errors[:32]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--require-plan-sha256",required=True)
    a=p.parse_args()
    try:
        raw=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.require_plan_sha256:raise ValueError("unapproved plan")
        actual=read(a.observed)
        result=review(json.loads(raw,object_pairs_hook=unique_object),json.loads(actual,object_pairs_hook=unique_object))
        result["plan_sha256"]=a.require_plan_sha256
        result["observed_sha256"]=hashlib.sha256(actual).hexdigest()
    except (ValueError,TypeError,OSError,UnicodeError,RecursionError):
        p.exit(2,"weighted loss evidence unavailable\n")
    print(json.dumps(result,sort_keys=True))
    return int(not result["matched"])


if __name__=="__main__":
    raise SystemExit(main())
