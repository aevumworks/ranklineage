"""Audit within-group label multiset preservation in recorded permutations."""
import argparse
from collections import Counter,defaultdict
from fractions import Fraction
import hashlib,json
from pathlib import Path


def audit(groups,labels,permutations):
    if not isinstance(groups,list) or not isinstance(labels,list) or not 1<=len(groups)==len(labels)<=4096:
        raise ValueError("bounded aligned group and label roster required")
    if any(type(x) is not int for x in groups+labels):
        raise ValueError("integer group IDs and labels required")
    if not isinstance(permutations,list) or not 1<=len(permutations)<=1024:
        raise ValueError("bounded recorded permutation list required")
    by=defaultdict(list)
    for i,g in enumerate(groups):by[g].append(i)
    expected={g:Counter(labels[i] for i in ids) for g,ids in by.items()}
    expected_global=Counter(labels)
    rows=[]
    for number,record in enumerate(permutations):
        if not isinstance(record,list) or len(record)!=len(labels) or any(type(x) is not int for x in record):
            raise ValueError("aligned integer label permutation required")
        bad=[g for g,ids in by.items() if Counter(record[i] for i in ids)!=expected[g]]
        rows.append({"index":number,"global_match":Counter(record)==expected_global,"different_groups":bad})
    return {"match":all(not x["different_groups"] and x["global_match"] for x in rows),
            "permutations":len(rows),"invalid_permutations":sum(bool(x["different_groups"]) or not x["global_match"] for x in rows),"rows":rows}


def p_value(observed, null_scores):
    """Upper-tail plus-one Monte Carlo p-value from recorded scores."""
    scores=list(map(Fraction,null_scores))
    return Fraction(1+sum(s>=Fraction(observed) for s in scores),1+len(scores))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("record",type=Path)
    p.add_argument("--require-plan-sha256",required=True);a=p.parse_args()
    try:
        with a.plan.open("rb") as f: raw=f.read(1024*1024+1)
        if len(raw)>1024*1024 or hashlib.sha256(raw).hexdigest()!=a.require_plan_sha256:raise ValueError("plan pin")
        plan=json.loads(raw)
        if set(plan)!={"groups","labels"}:raise ValueError("approved roster fields")
        with a.record.open("rb") as f: data=f.read(32*1024*1024+1)
        if len(data)>32*1024*1024:raise ValueError("record budget")
        result=audit(plan["groups"],plan["labels"],json.loads(data))
    except (OSError,ValueError,TypeError,KeyError):
        p.exit(2,"group permutation evidence unavailable\n")
    print(json.dumps(result,sort_keys=True));return int(not result["match"])


if __name__=="__main__":raise SystemExit(main())
