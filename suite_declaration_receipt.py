"""Review a pinned evaluation suite's case declarations, not only its case IDs."""
import argparse
from pathlib import Path
import hashlib
import json

from roster_audit import unique_object

LIMIT = 4 * 1024 * 1024
MAX_CASES = 10000


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def reject_number(_):
    raise ValueError("non-integer metadata unsupported")


def decode(raw):
    if len(raw) > LIMIT:
        raise ValueError("suite byte budget")
    value = json.loads(raw.decode("utf8"), object_pairs_hook=unique_object,
                       parse_float=reject_number, parse_constant=reject_number)
    stack=[(value,0)]
    count=0
    while stack:
        item,depth=stack.pop();count+=1
        if count>200000 or depth>24:raise ValueError("suite tree budget")
        if isinstance(item,dict):
            for k,v in item.items():
                k.encode("utf8");stack.append((v,depth+1))
        elif isinstance(item,list):stack.extend((v,depth+1) for v in item)
        elif isinstance(item,str):item.encode("utf8")
        elif type(item) is int and item.bit_length()>256:raise ValueError("integer budget")
    return value


def text(x):
    return isinstance(x,str) and bool(x.strip()) and len(x)<=256


def roster(suite):
    if (not isinstance(suite,dict) or not text(suite.get("suite_id"))
            or not isinstance(suite.get("cases"),list) or not 1<=len(suite["cases"])<=MAX_CASES):
        raise ValueError("bounded suite required")
    cases={}
    for row in suite["cases"]:
        if (not isinstance(row,dict) or not all(text(row.get(k)) for k in ("id","game","task"))
                or row.get("split") not in ("standard","holdout")
                or any(type(row.get(k)) is not int or row[k]<=0 for k in
                       ("reference_actions","action_budget","time_budget_ms"))
                or row["reference_actions"]>row["action_budget"] or row["id"] in cases):
            raise ValueError("invalid or duplicate case declaration")
        cases[row["id"]]=row
    return cases


def same(a,b):
    if type(a) is not type(b):return False
    if isinstance(a,dict):
        return a.keys()==b.keys() and all(same(a[k],b[k]) for k in a)
    if isinstance(a,list):return len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
    return a==b


def review(approved_raw, observed_raw, pin):
    if not isinstance(pin,str) or sha(approved_raw)!=pin:
        raise ValueError("approved suite pin mismatch")
    approved,received=decode(approved_raw),decode(observed_raw)
    a,b=roster(approved),roster(received)
    shared=a.keys()&b.keys()
    changed=sum(not same(a[k],b[k]) for k in shared)
    fields={f:sum(not same(a[k][f],b[k][f]) for k in shared)
            for f in ("game","task","split","reference_actions","action_budget","time_budget_ms")}
    context_a={k:v for k,v in approved.items() if k!="cases"}
    context_b={k:v for k,v in received.items() if k!="cases"}
    missing,extra=len(a.keys()-b.keys()),len(b.keys()-a.keys())
    context=same(context_a,context_b)
    return {"matched":not(missing or extra or changed) and context,
            "approved_sha256":pin,"observed_sha256":sha(observed_raw),
            "same_suite_id":approved["suite_id"]==received["suite_id"],
            "approved_cases":len(a),"observed_cases":len(b),"missing_cases":missing,
            "extra_cases":extra,"changed_shared_cases":changed,"changed_selected_fields":fields,
            "top_level_declarations_match":context,
            "scope":"unordered whole case declarations; not result authenticity, run order, or game execution"}


def bounded(path):
    with path.open("rb") as f:return f.read(LIMIT+1)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("approved",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--require-approved-sha256",required=True);a=p.parse_args()
    try:r=review(bounded(a.approved),bounded(a.observed),a.require_approved_sha256)
    except (ValueError,TypeError,OSError,UnicodeError,RecursionError):p.exit(2,"suite declaration evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])


if __name__=="__main__":raise SystemExit(main())
