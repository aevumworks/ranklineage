"""Audit whether a claimed live evaluation stop has enough graded evidence."""
import argparse
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
from suite_declaration_receipt import sha,bounded,decode as decode_contract
from roster_audit import unique_object

LIMIT=4*1024*1024
MAX_ROWS=10000
UNGRADED={"no_recording","build_failed","crashed","parse_error","compare_failed"}


def decimal(raw):
    if len(raw)>160:raise ValueError("numeric budget")
    x=Decimal(raw)
    if not x.is_finite() or abs(x.adjusted())>1000 or abs(x.as_tuple().exponent)>1000:
        raise ValueError("numeric budget")
    return x


def integer(raw):
    if len(raw)>80:raise ValueError("integer budget")
    return int(raw)


def invalid(_):raise ValueError("nonfinite JSON")


def decode(raw):
    if len(raw)>LIMIT:raise ValueError("trace budget")
    obj=json.loads(raw.decode("utf8"),object_pairs_hook=unique_object,parse_float=decimal,
                   parse_int=integer,parse_constant=invalid)
    stack=[(obj,0)];count=0
    while stack:
        value,depth=stack.pop();count+=1
        if depth>24 or count>200000:raise ValueError("trace structure budget")
        if isinstance(value,dict):
            for k,v in value.items():
                k.encode("utf8");stack.append((v,depth+1))
        elif isinstance(value,list):stack.extend((v,depth+1) for v in value)
        elif isinstance(value,str):value.encode("utf8")
    return obj


def valid_round(x):return type(x) is int and 0<=x<=10**9


def review(contract_raw, evidence_raw, pin):
    if not isinstance(pin,str) or sha(contract_raw)!=pin:raise ValueError("policy pin mismatch")
    p=decode_contract(contract_raw);e=decode(evidence_raw)
    if (not isinstance(p,dict) or set(p)!={"k","ungraded_policy"}
            or type(p["k"]) is not int or not 1<=p["k"]<=MAX_ROWS
            or p["ungraded_policy"] not in ("reset","pause")):
        raise ValueError("explicit stopping policy required")
    if (not isinstance(e,dict) or set(e)!={"trace","claimed_stop"}
            or not isinstance(e["trace"],list) or not 1<=len(e["trace"])<=MAX_ROWS):
        raise ValueError("bounded evidence required")
    claim=e["claimed_stop"]
    if claim is not None and (not isinstance(claim,dict) or set(claim)!={"round","champion"}
                             or not all(valid_round(v) for v in claim.values())):
        raise ValueError("invalid claimed stop")
    k=p["k"];streak=0;previous=-1;champion=None;expected=None;graded=0;ungraded=0
    for row in e["trace"]:
        if not isinstance(row,dict) or not valid_round(row.get("round")) or row["round"]<=previous:
            raise ValueError("strictly increasing rounds required")
        current=row["round"];event=row.get("event");held=row.get("champion")
        if "champion" not in row or (held is not None and not valid_round(held)):raise ValueError("invalid champion")
        if event=="first":
            if champion is not None or held!=current:raise ValueError("invalid first champion")
            streak=0;champion=held
        elif event=="replaced":
            if champion is None or held!=current or type(row.get("vs")) is not int or row["vs"]!=champion:
                raise ValueError("replacement identity mismatch")
            streak=0;champion=held
        elif event=="kept":
            if champion is None or held!=champion or type(row.get("vs")) is not int or row["vs"]!=champion:
                raise ValueError("comparison identity mismatch")
            delta=row.get("delta")
            if "delta" not in row or (delta is not None and type(delta) not in (int,Decimal)):
                raise ValueError("unsupported comparison delta")
            if delta is not None:
                streak+=1;graded+=1
            else:
                ungraded+=1
                if p["ungraded_policy"]=="reset":streak=0
        elif isinstance(event,str) and event in UNGRADED:
            if held!=champion:raise ValueError("ungraded checkpoint changed champion")
            ungraded+=1
            if p["ungraded_policy"]=="reset":streak=0
        else:raise ValueError("unknown checkpoint event")
        previous=current
        if expected is None and streak>=k:
            expected={"round":current,"champion":champion}
    return {"matched":claim==expected,"claimed_stop":claim,"expected_stop":expected,
            "graded_keeps":graded,"ungraded_checkpoints":ungraded,"trace_rows":len(e["trace"]),
            "policy_sha256":pin,"ungraded_policy":p["ungraded_policy"],
            "scope":"comparison evidence declaration; not judgment authenticity or paper-result verification"}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("policy",type=Path);p.add_argument("evidence",type=Path)
    p.add_argument("--require-policy-sha256",required=True);a=p.parse_args()
    try:r=review(bounded(a.policy),bounded(a.evidence),a.require_policy_sha256)
    except (ValueError,TypeError,OSError,UnicodeError,RecursionError,InvalidOperation):
        p.exit(2,"live stop evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])


if __name__=="__main__":raise SystemExit(main())
